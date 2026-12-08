"""Central configuration. Values can be overridden through environment variables (see .env.example)."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _load_dotenv(path: Path) -> None:
    """Minimal .env reader (no extra dependency). Existing environment variables win."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())


_load_dotenv(ROOT / ".env")
DATA_PATH = Path(os.getenv("EXHIBIT_DATA", ROOT / "data" / "exhibits.json"))
DB_PATH = Path(os.getenv("MEMORY_DB", ROOT / "data" / "memory.sqlite"))
INDEX_DIR = Path(os.getenv("INDEX_DIR", ROOT / "data" / "index"))

# "auto" = use sentence-transformers if the model can be loaded, otherwise fall back to offline LSA embeddings.
EMBEDDER = os.getenv("EMBEDDER", "auto")          # auto | sbert | lsa
SBERT_MODEL = os.getenv("SBERT_MODEL", "sentence-transformers/all-MiniLM-L6-v2")

TOP_K = int(os.getenv("TOP_K", "3"))
PER_INTEREST_K = int(os.getenv("PER_INTEREST_K", "4"))
MAX_INPUT_CHARS = int(os.getenv("MAX_INPUT_CHARS", "300"))
MAX_REPLY_CHARS = int(os.getenv("MAX_REPLY_CHARS", "1400"))

# Minimum cosine similarity for a retrieved exhibit to count as relevant (per embedding back-end).
MIN_SCORE = {"sbert": float(os.getenv("MIN_SCORE_SBERT", "0.30")),
             "lsa": float(os.getenv("MIN_SCORE_LSA", "0.30"))}

INFERRED_WEIGHT = 0.25     # weight added to a topic each time it is inferred from the visitor's questions
EXPLICIT_WEIGHT = 1.0      # weight added when the visitor states an interest
