"""Dialogue manager: the goal/action loop that ties every component together (L1-L3).

One call to Orchestrator.handle() performs (numbers match Figures 1 and 2 in the report):
  1. clean + validate the input                       (nlu.clean_input)
  2. READ session state from memory                   (focus exhibit, last results, pending question)
  3. parse the message into an intent                 (nlu.parse, rule based)
  4. choose ONE action and run it                     (exact lookup | FAISS retrieval | memory operation | clarifying question)
     and compose a templated reply                    (responder)
  5. validate the reply                               (every citation must have been retrieved this turn)
  6. WRITE session state, profile updates and the turn log back to memory
  7. return the validated reply to the visitor
Any exception inside steps 3-5 is caught and turned into a safe recovery message (error handling).
"""
from __future__ import annotations
import time
import uuid
from dataclasses import dataclass, field

from . import config, nlu, responder
from .memory import MemoryStore
from .retriever import ExhibitRetriever, Hit


@dataclass
class Reply:
    text: str
    trace: dict = field(default_factory=dict)


class Orchestrator:
    def __init__(self, visitor_id: str, retriever: ExhibitRetriever, memory: MemoryStore, session_id: str | None = None):
        self.visitor_id = visitor_id
        self.retriever = retriever
        self.memory = memory
        self.session_id = session_id or uuid.uuid4().hex[:8]
        self.known_ids = set(retriever.by_id)
        self.turn_no = 0
        memory.ensure_visitor(visitor_id)

    # ================================================================== public API
    def handle(self, raw_input) -> Reply:
        t0 = time.perf_counter()
        self.turn_no += 1
        trace: dict = {"retrieval": []}

        text_in, err = nlu.clean_input(raw_input)                                   # step 1
        if err:
            reply = responder.TEXT[err].format(limit=config.MAX_INPUT_CHARS)
            trace.update(intent="invalid_input", action="reject_input", error=err)
            return self._finish(reply, trace, t0, text_in)

        state = self.memory.get_state(self.session_id, self.visitor_id)             # step 2: READ
        trace["state_read"] = dict(state)
        writes: list[str] = []
        try:
            parsed = nlu.parse(text_in, self.retriever.find_by_title, state["pending"])   # step 3
            trace["intent"] = parsed.intent
            state["pending"] = None                                                  # a pending question lasts one turn
            handler = getattr(self, f"_do_{parsed.intent}")
            text, allowed = handler(parsed, state, trace, writes)                    # steps 4-5
            text, report = responder.validate_reply(text, allowed, self.known_ids, config.MAX_REPLY_CHARS)   # step 6
            trace["validation"] = report
            self.memory.set_state(self.session_id, self.visitor_id, state)           # step 7: WRITE
            trace["state_write"] = {**state, "memory_writes": writes}
        except Exception as exc:                                                     # error recovery
            text = responder.TEXT["error"]
            trace.update(action="error_recovery", error=f"{type(exc).__name__}: {exc}", retrieval=[],
                         validation={"ok": False, "problems": ["exception"]})
            trace.setdefault("intent", "unknown")
        return self._finish(text, trace, t0, text_in)

    # ================================================================== helpers
    def _finish(self, text, trace, t0, text_in) -> Reply:
        trace["latency_ms"] = round((time.perf_counter() - t0) * 1000, 1)
        self.memory.log_turn(self.session_id, self.turn_no, "user", text_in, trace.get("intent"))
        self.memory.log_turn(self.session_id, self.turn_no, "bot", text)
        return Reply(text, trace)

    def _visited(self) -> set[str]:
        return set(self.memory.get_visited(self.visitor_id))

    def _infer(self, ex: dict, writes: list[str]) -> None:
        """Remember the first two themes of an exhibit the visitor asked about (weak, 'inferred' interest)."""
        tags = ex["tags"][:2]
        for t in tags:
            self.memory.add_interest(self.visitor_id, t, config.INFERRED_WEIGHT, "inferred")
        writes.append("inferred_interest:" + ",".join(tags))

    def _target(self, p: nlu.Parsed, state: dict) -> tuple[str | None, str | None]:
        """Which exhibit does the visitor mean? named title > ordinal ('the second one') > focus ('it')."""
        if p.exhibit_ids:
            return p.exhibit_ids[0], "title"
        if p.ordinal is not None:
            res = state["last_results"]
            return (res[p.ordinal], "ordinal") if p.ordinal < len(res) else (None, None)
        if state["focus_id"]:
            return state["focus_id"], "focus"
        return None, None

    def _per_interest_hits(self, topics_with_weight, visited) -> list[dict]:
        out = []
        for topic, weight, label in topics_with_weight:
            hits = self.retriever.search(topic, k=config.PER_INTEREST_K, exclude=visited)
            if hits:
                out.append({"topic": topic, "label": label, "hits": hits, "rank": hits[0].score * weight})
        out.sort(key=lambda d: -d["rank"])          # strongest interest first
        return out

    @staticmethod
    def _blend(groups: list[dict], k: int, already: set[str] | None = None) -> list[tuple[Hit, str]]:
        """Round-robin merge: best hit of each interest, then second-best of each, ... (no duplicates)."""
        picked, seen = [], set(already or ())
        for rank in range(config.PER_INTEREST_K):
            for g in groups:
                if len(picked) < k and rank < len(g["hits"]) and g["hits"][rank].exhibit["id"] not in seen:
                    picked.append((g["hits"][rank], g["label"]))
                    seen.add(g["hits"][rank].exhibit["id"])
        return picked

    @staticmethod
    def _trace_hits(groups: list[dict]) -> list[dict]:
        return [{"interest": g["topic"], "id": h.exhibit["id"], "score": round(h.score, 3)} for g in groups for h in g["hits"]]

    # ================================================================== actions (one per intent)
    def _do_greet(self, p, state, trace, writes):
        trace["action"] = "greet"
        told = [i["topic"] for i in self.memory.get_interests(self.visitor_id) if i["source"] == "explicit"]
        if told:
            return responder.TEXT["greet_back"].format(interests=", ".join(told)), set()
        return responder.TEXT["greet_new"], set()

    def _do_help(self, p, state, trace, writes):
        trace["action"] = "help"
        return responder.TEXT["help"], set()

    def _do_thanks(self, p, state, trace, writes):
        trace["action"] = "thanks"
        return responder.TEXT["thanks"], set()

    def _do_bye(self, p, state, trace, writes):
        trace["action"] = "bye"
        return responder.TEXT["bye"], set()

    def _do_out_of_scope(self, p, state, trace, writes):
        trace["action"] = "static_reply"
        return responder.TEXT["out_of_scope"], set()

    def _do_forget(self, p, state, trace, writes):
        trace["action"] = "forget"
        self.memory.forget_visitor(self.visitor_id)
        writes.append("forget_visitor")
        return responder.TEXT["forgot"], set()

    def _do_profile(self, p, state, trace, writes):
        trace["action"] = "profile"
        interests = self.memory.get_interests(self.visitor_id)
        told = [i["topic"] for i in interests if i["source"] == "explicit"]
        inferred = [i["topic"] for i in interests if i["source"] == "inferred"]
        seen = [self.retriever.by_id[v] for v in self.memory.get_visited(self.visitor_id)]
        text = ("Here is what I remember about you:\n"
                f"  Interests you told me: {', '.join(told) or 'none yet'}\n"
                f"  Topics I inferred from your questions: {', '.join(inferred) or 'none yet'}\n"
                f"  Exhibits you've seen: {'; '.join(f'{e['title']} [{e['id']}]' for e in seen) or 'none yet'}")
        return text, {e["id"] for e in seen}

    def _do_interest(self, p, state, trace, writes):
        trace["action"] = "interest"
        for t in p.topics:
            self.memory.add_interest(self.visitor_id, t, config.EXPLICIT_WEIGHT, "explicit")
        writes.append("explicit_interest:" + ",".join(p.topics))
        visited = self._visited()
        groups = self._per_interest_hits([(t, config.EXPLICIT_WEIGHT, f"you like {t}") for t in p.topics], visited)
        trace["retrieval"] = self._trace_hits(groups)
        recs = self._blend(groups, config.TOP_K)
        head = f"Noted - I'll remember that you like {responder.join_topics(p.topics)}."
        if not recs:
            return head + " I couldn't find a close match among our exhibits yet - try asking about a specific topic.", set()
        state["last_results"] = [h.exhibit["id"] for h, _ in recs]
        text = "\n".join([head, "Based on what you just told me, you might enjoy:",
                          *responder.recommendation_lines(recs), responder.FOOTER])
        return text, set(state["last_results"])

    def _do_recommend(self, p, state, trace, writes):
        trace["action"] = "recommend"
        interests = self.memory.get_interests(self.visitor_id)
        if not interests:                                          # nothing known -> ask, and remember we asked
            state["pending"] = "awaiting_interests"
            return responder.TEXT["ask_interests"], set()
        visited = self._visited()
        told = [i for i in interests if i["source"] == "explicit"]
        inferred = [i for i in interests if i["source"] == "inferred"]
        g_told = self._per_interest_hits([(i["topic"], i["weight"], f"you like {i['topic']}") for i in told], visited)
        g_inf = self._per_interest_hits([(i["topic"], i["weight"], f"you asked about {i['topic']}") for i in inferred], visited)
        recs = self._blend(g_told, config.TOP_K)
        recs += self._blend(g_inf, config.TOP_K - len(recs), {h.exhibit["id"] for h, _ in recs})   # inferred topics only fill gaps
        trace["retrieval"] = self._trace_hits(g_told + g_inf)
        if not recs:
            return responder.TEXT["all_seen"], set()
        state["last_results"] = [h.exhibit["id"] for h, _ in recs]
        basis = f"your interests ({', '.join(i['topic'] for i in told)})" if told else \
            f"what you've been exploring ({', '.join(i['topic'] for i in inferred[:3])})"
        text = "\n".join([f"Based on {basis}, you might enjoy:", *responder.recommendation_lines(recs), responder.FOOTER])
        return text, set(state["last_results"])

    def _do_search(self, p, state, trace, writes):
        trace["action"] = "search"
        if p.exhibit_ids:                                          # tool 1: exact title lookup
            ex = self.retriever.by_id[p.exhibit_ids[0]]
            state["focus_id"], state["last_results"] = ex["id"], [ex["id"]]
            self._infer(ex, writes)
            return responder.exhibit_block(ex), {ex["id"]}
        hits = self.retriever.search(p.query, k=config.TOP_K)      # tool 2: semantic retrieval (FAISS)
        trace["retrieval"] = [{"id": h.exhibit["id"], "score": round(h.score, 3)} for h in hits]
        if not hits:
            return responder.TEXT["no_result"].format(galleries="; ".join(self.retriever.galleries)), set()
        ids = [h.exhibit["id"] for h in hits]
        state["focus_id"], state["last_results"] = ids[0], ids
        self._infer(hits[0].exhibit, writes)
        return responder.search_reply(p.text, hits), set(ids)

    def _do_detail(self, p, state, trace, writes):
        trace["action"] = "detail"
        target, how = self._target(p, state)
        if not target:
            return responder.TEXT["ask_which"], set()
        ex = self.retriever.by_id[target]
        trace["retrieval"] = [{"resolved_by": how, "id": target}]
        room = self.retriever.same_room(ex)
        related = self.retriever.related(target, k=2)
        state["focus_id"] = target
        self._infer(ex, writes)
        allowed = {target} | {e["id"] for e in room} | {h.exhibit["id"] for h in related}
        return responder.detail_reply(ex, room, related), allowed

    def _do_location(self, p, state, trace, writes):
        trace["action"] = "location"
        if not p.exhibit_ids and p.ordinal is None and not p.refers_back:
            topic = nlu.location_topic(p.text)                     # "Where can I see something about ancient Egypt?"
            if topic:
                hits = self.retriever.search(nlu.clean_query(topic), k=config.TOP_K)
                trace["retrieval"] = [{"id": h.exhibit["id"], "score": round(h.score, 3)} for h in hits]
                if not hits:
                    return responder.TEXT["no_result"].format(galleries="; ".join(self.retriever.galleries)), set()
                ids = [h.exhibit["id"] for h in hits]
                state["focus_id"], state["last_results"] = ids[0], ids
                self._infer(hits[0].exhibit, writes)
                lines = [f"  {i}. {h.exhibit['title']} ({responder.place(h.exhibit)}) [{h.exhibit['id']}]"
                         for i, h in enumerate(hits, 1)]
                return "Here is where you can see matching exhibits:\n" + "\n".join(lines), set(ids)
            return responder.TEXT["ask_which"], set()
        target, how = self._target(p, state)
        if not target:
            return responder.TEXT["ask_which"], set()
        ex = self.retriever.by_id[target]
        trace["retrieval"] = [{"resolved_by": how, "id": target}]
        state["focus_id"] = target
        return f"\"{ex['title']}\" is in {responder.place(ex)}. [{target}]", {target}

    def _do_visited(self, p, state, trace, writes):
        trace["action"] = "visited"
        target, how = self._target(p, state)
        if not target:
            return responder.TEXT["ask_which"], set()
        ex = self.retriever.by_id[target]
        trace["retrieval"] = [{"resolved_by": how, "id": target}]
        self.memory.mark_visited(self.visitor_id, target)
        writes.append(f"visited:{target}")
        n = len(self.memory.get_visited(self.visitor_id))
        return (f"Marked \"{ex['title']}\" as seen [{target}]. That's {n} of {len(self.retriever.exhibits)} exhibits - "
                f"I'll skip it in future recommendations."), {target}
