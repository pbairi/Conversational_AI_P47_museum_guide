"""Rule-based response composer and output validator (L3: controlled outputs).

There is no free-form generation: every factual sentence is copied from the exhibit catalogue and every exhibit
mentioned carries a citation such as [E09]. validate_reply() enforces that each citation was retrieved this turn.
"""
from __future__ import annotations
import re

CITE_RE = re.compile(r"\[(E\d{2})\]")
FOOTER = 'You can ask "where is it?", "tell me more", or refer to "the second one".'


def place(ex: dict) -> str:
    return f"{ex['gallery']}, {ex['floor']}, {ex['room']}"


def exhibit_block(ex: dict) -> str:
    return f"{ex['title']} - {place(ex)} ({ex['period']})\n  {ex['description']} [{ex['id']}]"


def search_reply(raw_query: str, hits) -> str:
    best = hits[0].exhibit
    lines = [f'Best match for "{raw_query}":', exhibit_block(best)]
    if len(hits) > 1:
        lines.append("Also relevant:")
        for i, h in enumerate(hits[1:], start=2):
            e = h.exhibit
            lines.append(f"  {i}. {e['title']} ({place(e)}) [{e['id']}]")
    lines.append(FOOTER)
    return "\n".join(lines)


def join_topics(topics: list[str]) -> str:
    return topics[0] if len(topics) == 1 else ", ".join(topics[:-1]) + " and " + topics[-1]


def recommendation_lines(recs) -> list[str]:
    """recs = [(Hit, reason)], reason is e.g. 'you like astronomy'."""
    return [f"  {i}. {h.exhibit['title']} ({place(h.exhibit)}) - because: {reason} [{h.exhibit['id']}]"
            for i, (h, reason) in enumerate(recs, start=1)]


def detail_reply(ex: dict, same_room: list[dict], related) -> str:
    lines = [f"More about {ex['title']}:", f"  {ex['description']} [{ex['id']}]",
             f"  Period: {ex['period']}. Themes: {', '.join(ex['tags'])}."]
    if same_room:
        lines.append("  In the same room: " + "; ".join(f"{e['title']} [{e['id']}]" for e in same_room))
    if related:
        lines.append("  Visitors who like this also enjoy: " +
                     "; ".join(f"{h.exhibit['title']} [{h.exhibit['id']}]" for h in related))
    return "\n".join(lines)


TEXT = {
    "greet_new": "Hello! I'm the guide for the Meridian Museum. Ask me about a topic or exhibit, tell me what you like and I'll "
                 "recommend where to go, or type 'help'.",
    "greet_back": "Welcome back! Last time you told me you like {interests}. Ask me for a recommendation, or about any exhibit.",
    "help": "I can: search exhibits by topic (\"tell me about ancient Egypt\"); remember your interests (\"I love astronomy\"); "
            "recommend exhibits you haven't seen (\"what should I see next?\"); answer \"where is it?\" / \"tell me more\" about the "
            "exhibit we are discussing; note what you've seen (\"I have seen the Brass Orrery\"); show or erase what I remember "
            "(\"what do you remember about me?\", \"forget my interests\"). I can't help with tickets or anything outside the museum.",
    "thanks": "You're welcome! Ask me anything else about the exhibits.",
    "bye": "Enjoy your visit! Your interests are saved for next time.",
    "out_of_scope": "Sorry, I can only help with the museum's exhibits: finding them, where they are, and suggesting what to see. "
                    "I can't help with tickets, bookings, or topics outside the museum. Try asking about a topic like "
                    "\"ancient Egypt\" or \"stars\".",
    "no_result": "I couldn't find an exhibit that matches that. I can help with: {galleries}. Try rephrasing, or ask about a "
                 "topic like \"fossils\", \"stars\" or \"ships\".",
    "ask_interests": "I'd love to suggest something - what topics do you enjoy? For example: space, ancient history, art, ocean life.",
    "ask_which": "Which exhibit do you mean? Name one (e.g. \"the Brass Orrery\") or ask about a topic first.",
    "forgot": "Done - I've erased your saved interests and visited list. We can start fresh.",
    "all_seen": "You've already seen everything that matches your interests - tell me about a new topic you like!",
    "error": "Sorry, something went wrong while looking that up. Please try again or rephrase.",
    "empty": "I didn't catch anything - please type a question about the exhibits.",
    "too_long": "That message is too long for me (limit {limit} characters). Could you shorten it?",
    "no_letters": "I couldn't read that as a question - please use a few words about what you'd like to see.",
    "not_text": "I can only read text messages.",
}


def validate_reply(text: str, allowed_ids: set[str], known_ids: set[str], max_chars: int) -> tuple[str, dict]:
    """Output guardrail. Removes citations that were not retrieved this turn and caps the length.

    Returns (safe_text, report) where report = {"ok": bool, "problems": [str, ...]}.
    """
    problems = []
    if not text or not text.strip():
        return TEXT["error"], {"ok": False, "problems": ["empty_reply"]}
    cited = set(CITE_RE.findall(text))
    bad = sorted(cited - allowed_ids)
    if bad:
        problems.append("ungrounded_ids: " + ",".join(bad) +
                        (" (unknown id)" if any(b not in known_ids for b in bad) else " (not retrieved this turn)"))
        for b in bad:
            text = text.replace(f"[{b}]", "")
    if len(text) > max_chars:
        problems.append(f"truncated_from_{len(text)}_chars")
        text = text[: max_chars - 3].rstrip() + "..."
    return text, {"ok": not problems, "problems": problems}
