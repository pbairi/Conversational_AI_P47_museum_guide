"""Semantic retrieval over the exhibit catalogue with FAISS (L6), plus an exact title-lookup tool."""
from __future__ import annotations
import json
import re
from dataclasses import dataclass
import faiss
import numpy as np
from . import config
from .embedder import get_embedder


@dataclass
class Hit:
    exhibit: dict
    score: float


def doc_text(ex: dict) -> str:
    """Text that represents an exhibit in the vector index."""
    return " . ".join([ex["title"], " ".join(ex["tags"]), " ".join(ex["keywords"]), ex["description"]])


class ExhibitRetriever:
    def __init__(self, data_path=config.DATA_PATH, embedder=None, save_index: bool = False):
        data = json.loads(open(data_path, encoding="utf-8").read())
        self.museum = data["museum"]
        self.exhibits: list[dict] = data["exhibits"]
        self.by_id = {e["id"]: e for e in self.exhibits}
        self.galleries = sorted({e["gallery"] for e in self.exhibits})
        self.embedder = embedder or get_embedder()
        self.min_score = config.MIN_SCORE[self.embedder.name]
        texts = [doc_text(e) for e in self.exhibits]
        self.embedder.fit(texts)
        self.doc_vectors = self.embedder.encode(texts)
        self.index = faiss.IndexFlatIP(self.doc_vectors.shape[1])     # exact cosine search (vectors are normalised)
        self.index.add(self.doc_vectors)
        if save_index:                                                 # keep an inspectable copy of the index
            config.INDEX_DIR.mkdir(parents=True, exist_ok=True)
            faiss.write_index(self.index, str(config.INDEX_DIR / f"exhibits_{self.embedder.name}.faiss"))
            (config.INDEX_DIR / f"exhibits_{self.embedder.name}.ids.json").write_text(
                json.dumps([e["id"] for e in self.exhibits]), encoding="utf-8")

    # ------------------------------------------------ vector search
    def search_vector(self, vec, k: int = config.TOP_K, exclude: set[str] | None = None,
                      min_score: float | None = None) -> list[Hit]:
        exclude = exclude or set()
        min_score = self.min_score if min_score is None else min_score
        n = min(len(self.exhibits), k + len(exclude))
        scores, ids = self.index.search(np.asarray(vec, dtype="float32").reshape(1, -1), n)
        hits: list[Hit] = []
        for s, i in zip(scores[0], ids[0]):
            if i < 0:
                continue
            ex = self.exhibits[i]
            if ex["id"] in exclude or s < min_score:
                continue
            hits.append(Hit(ex, float(s)))
            if len(hits) == k:
                break
        return hits

    def search(self, query: str, k: int = config.TOP_K, exclude: set[str] | None = None,
               min_score: float | None = None) -> list[Hit]:
        return self.search_vector(self.embedder.encode([query])[0], k, exclude, min_score)

    def related(self, exhibit_id: str, k: int = 2) -> list[Hit]:
        """Nearest neighbours of an exhibit ('visitors who like this also enjoy')."""
        idx = [e["id"] for e in self.exhibits].index(exhibit_id)
        return self.search_vector(self.doc_vectors[idx], k=k, exclude={exhibit_id})

    # ------------------------------------------------ exact lookup tool
    def find_by_title(self, text: str) -> list[str]:
        """Ids of exhibits whose title is (fuzzily) named in the text: full/core title, or >=60% of its key words."""
        low = text.lower()
        words = set(re.findall(r"[a-z0-9\-]+", low))
        stop = {"the", "of", "and", "a", "an", "in", "from", "to", "for", "at"}
        found = []
        for ex in self.exhibits:
            title = ex["title"].lower()
            core = re.sub(r"^the\s+", "", title.split(":")[-1].strip())
            if title in low or core in low:
                found.append(ex["id"])
                continue
            toks = [t for t in re.findall(r"[a-z0-9\-]+", title) if t not in stop and len(t) > 2]
            hit = [t for t in toks if t in words]
            if len(hit) >= 2 and len(hit) / len(toks) >= 0.6:
                found.append(ex["id"])
        return found

    def same_room(self, ex: dict) -> list[dict]:
        return [e for e in self.exhibits if e["id"] != ex["id"] and e["room"] == ex["room"] and e["floor"] == ex["floor"]]
