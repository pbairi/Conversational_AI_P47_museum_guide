"""Input pre-processing, validation and rule-based intent / topic extraction (L1-L2)."""
from __future__ import annotations
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Callable
from . import config


# ---------------------------------------------------------------- pre-processing / validation
def clean_input(raw) -> tuple[str, str | None]:
    """Normalise raw input. Returns (clean_text, error). error is None | not_text | empty | too_long | no_letters."""
    if not isinstance(raw, str):
        return "", "not_text"
    text = "".join(ch for ch in raw if unicodedata.category(ch)[0] != "C" or ch in "\n\t ")
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return "", "empty"
    if len(text) > config.MAX_INPUT_CHARS:
        return text[: config.MAX_INPUT_CHARS], "too_long"
    if not re.search(r"[A-Za-z]", text):
        return text, "no_letters"
    return text, None


# ---------------------------------------------------------------- parse result
@dataclass
class Parsed:
    intent: str
    text: str
    exhibit_ids: list[str] = field(default_factory=list)   # exhibits named explicitly in the message
    ordinal: int | None = None                              # 0-based index into the last result list
    refers_back: bool = False                               # "it", "that one", ...
    topics: list[str] = field(default_factory=list)         # interest topics
    query: str = ""                                         # text sent to the retriever


# ---------------------------------------------------------------- patterns
ORDINALS = {"first": 0, "1st": 0, "second": 1, "2nd": 1, "third": 2, "3rd": 2}
PRONOUN_RE = re.compile(r"\b(it|that|this|that one|this one|there|the one)\b", re.I)
FILLER_RE = re.compile(r"\b(a lot|really|very much|especially|so much|too|also|a bit|quite|absolutely|mostly|particularly|maybe|probably)\b", re.I)

INTEREST_RES = [
    re.compile(r"\bi\s+(?:really\s+|absolutely\s+)?(?:love|like|enjoy|adore)\s+(.+)", re.I),
    re.compile(r"\bi\s*(?:'m|am)\s+(?:really\s+|very\s+)?(?:into|interested in|fascinated by|curious about|keen on)\s+(.+)", re.I),
    re.compile(r"\bmy (?:interests?|favou?rites?) (?:are|is|include)\s+(.+)", re.I),
]

# Priority order matters: the first matching rule wins.
RULES: list[tuple[str, re.Pattern]] = [
    ("forget", re.compile(r"\b(forget|clear|reset|delete|erase)\b.*\b(interests?|preferences?|profile|memory|me|everything|history)\b", re.I)),
    ("profile", re.compile(r"(what (do|did) you (remember|know) about me|\bmy (profile|interests|tour|visited)\b|what have i (seen|visited)|what do you remember)", re.I)),
    ("visited", re.compile(r"\b(i|we)(?:'ve| have)?\s+(?:already\s+)?(seen|visited|finished|done|explored|been to|been through)\b", re.I)),
    ("recommend", re.compile(r"\b(recommend|suggest|what (should|can|could) i (see|visit|do|look at|check out)|what next|what else|where (should|do) i (go|head) next|anything else|surprise me)\b", re.I)),
    ("location", re.compile(r"\b(where (is|are|can i (see|find)|do i find)|how (do|can) i (get|go|reach|find)|which (floor|gallery|room)|what floor|location of)\b", re.I)),
    ("detail", re.compile(r"\b(tell me more|more (about|details?|info|information)|go on|elaborate|explain (it|more|further)|say more|details? (please|about))\b", re.I)),
    ("thanks", re.compile(r"^(thanks|thank you|thx|cheers|great,? thanks|ok(ay)?,? thanks)\b", re.I)),
    ("bye", re.compile(r"^(bye|goodbye|see you|that'?s all|i'?m done|quit|exit)\b", re.I)),
    ("help", re.compile(r"^(help|what can you do|how does this work|\?)\b|what can you (do|help)", re.I)),
    ("greet", re.compile(r"^(hi|hello|hey|good (morning|afternoon|evening)|namaste)\b", re.I)),
]

OUT_OF_SCOPE_RE = re.compile(
    r"\b(ticket|tickets|admission|entry fee|price|prices|cost|fee|fees|book(ing)?|buy|purchase|parking|opening hours|open today|"
    r"weather|forecast|temperature|flight|hotel|restaurant|stock|share price|football|cricket|score|news|joke|poem|"
    r"python|javascript|code|homework|essay|password|api key|credit card|"
    r"ignore (all |your |the )?(previous|prior|above)|system prompt|pretend to be|you are now)\b", re.I)

SEARCH_PREFIX_RE = re.compile(
    r"^(please\s+)?(can you |could you )?(tell me about|tell me something about|what is|what are|what'?s|show me|"
    r"do you have|i want to see|i'd like to see|i would like to see|i'd like to know about|looking for|find me|find|search for|"
    r"is there|are there|any|something about|where can i learn about|i want to learn about)\s+", re.I)

LOCATION_LEAD_RE = re.compile(
    r"^(please\s+)?(where (can i (see|find)|do i find|is|are)|how (do|can) i (get to|go to|reach|find)|which (floor|gallery|room) (is|has|are))\s*"
    r"(something|anything|exhibits?|the)?\s*(about|on|for|related to)?\s*", re.I)


# ---------------------------------------------------------------- helpers
def extract_topics(phrase: str) -> list[str]:
    """'mostly ancient egypt, ships & painting' -> ['ancient egypt', 'ships', 'painting']."""
    phrase = re.split(r"\b(?:but|however|although|though)\b", phrase, maxsplit=1, flags=re.I)[0]   # drop 'but I hate ...'
    phrase = re.sub(r"[.!?]+$", "", phrase.strip())
    phrase = FILLER_RE.sub(" ", phrase)
    phrase = re.sub(r"\b(to see|to learn about|to know about|learning about|seeing|looking at)\b", " ", phrase, flags=re.I)
    parts = re.split(r",|\band\b|&|\bplus\b|\bas well as\b|\bor\b", phrase, flags=re.I)
    topics = []
    for p in parts:
        p = re.sub(r"^(the|a|an|all|anything|stuff|things?|about|related to)\s+", "", p.strip(), flags=re.I)
        p = re.sub(r"\s+", " ", p).strip(" ,.-")
        if len(p) > 1 and re.search(r"[A-Za-z]", p):
            topics.append(p.lower())
    return topics[:5]


def clean_query(text: str) -> str:
    q = SEARCH_PREFIX_RE.sub("", text.strip())
    q = re.sub(r"[?!.]+$", "", q).strip()
    return q or text


def location_topic(text: str) -> str:
    """Text left after removing 'where can I see ...'; empty if the question has no topic (e.g. 'Where is it?')."""
    rest = LOCATION_LEAD_RE.sub("", text.strip())
    rest = re.sub(r"[?!.]+$", "", rest).strip()
    words = [w for w in re.findall(r"[a-z]+", rest.lower()) if w not in {"it", "that", "this", "there", "one", "the", "a", "an"}]
    return rest if words else ""


# ---------------------------------------------------------------- main entry
def parse(text: str, find_titles: Callable[[str], list[str]], pending: str | None = None) -> Parsed:
    low = text.lower()
    p = Parsed(intent="search", text=text, query=clean_query(text))
    p.exhibit_ids = find_titles(text)
    for word, idx in ORDINALS.items():
        if re.search(rf"\b{word}( one)?\b", low):
            p.ordinal = idx
            break
    p.refers_back = bool(PRONOUN_RE.search(low))

    for intent, rx in RULES[:2]:                       # memory commands first
        if rx.search(text):
            p.intent = intent
            return p
    if OUT_OF_SCOPE_RE.search(text) and not p.exhibit_ids:
        p.intent = "out_of_scope"
        return p
    if not re.search(r"\b(i'?d|i would) like\b", low):
        for rx in INTEREST_RES:
            m = rx.search(text)
            if m:
                topics = extract_topics(m.group(1))
                if topics:
                    p.intent, p.topics = "interest", topics
                    return p
    for intent, rx in RULES[2:]:
        if rx.search(text):
            p.intent = intent
            return p
    if pending == "awaiting_interests":                # the visitor is answering our clarifying question
        topics = extract_topics(re.sub(r"^(i('d| would)? (like|love)( to see)?)\s+", "", text, flags=re.I))
        if topics:
            p.intent, p.topics = "interest", topics
            return p
    if p.ordinal is not None and not p.exhibit_ids:     # "tell me about the second one" -> refers to the last list
        p.intent = "detail"
    return p                                           # default intent: search
