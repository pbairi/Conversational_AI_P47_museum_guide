"""Text embedding back-ends used by the semantic retriever (L6).

Two interchangeable back-ends share one interface:
  * SBertEmbedder - sentence-transformers all-MiniLM-L6-v2 (preferred, true neural embeddings)
  * LSAEmbedder   - TF-IDF + truncated SVD (latent semantic analysis); fully offline fallback
Both return L2-normalised float32 vectors so that inner product == cosine similarity.
"""
from __future__ import annotations
import numpy as np
from . import config


def _normalise(m: np.ndarray) -> np.ndarray:
    m = np.asarray(m, dtype="float32")
    norms = np.linalg.norm(m, axis=1, keepdims=True)
    norms[norms == 0] = 1.0           # zero vectors stay zero -> similarity 0 (no match)
    return m / norms


class SBertEmbedder:
    name = "sbert"

    def __init__(self, model_name: str = config.SBERT_MODEL):
        from sentence_transformers import SentenceTransformer   # imported lazily
        self.model = SentenceTransformer(model_name)

    def fit(self, corpus: list[str]) -> "SBertEmbedder":
        return self                                              # pre-trained: nothing to fit

    def encode(self, texts: list[str]) -> np.ndarray:
        return _normalise(self.model.encode(texts, show_progress_bar=False))


_STOP = set("a an the of and or to in on at for with from by is are was were be been it its this that these those i you we me my "
            "tell about show what which who how where when do does did can could would should please any some there their".split())


def _stem(tok: str) -> str:
    """Tiny suffix stripper so plurals match: dinosaurs->dinosaur, telescopes->telescope, ships->ship, galleries->gallery."""
    if tok.endswith("ies") and len(tok) > 5:
        return tok[:-3] + "y"
    if tok.endswith(("shes", "ches", "xes", "zes", "sses")) and len(tok) > 5:
        return tok[:-2]
    if tok.endswith("s") and not tok.endswith(("ss", "us", "is")) and len(tok) > 4:
        return tok[:-1]
    if tok.endswith("ing") and len(tok) > 6:
        return tok[:-3]
    return tok


def _analyzer(text: str) -> list[str]:
    import re
    toks = [_stem(t) for t in re.findall(r"[a-z][a-z\-]+", text.lower()) if t not in _STOP]
    return toks + [a + " " + b for a, b in zip(toks, toks[1:])]


class LSAEmbedder:
    name = "lsa"

    def __init__(self, dims: int = 24):
        self.dims = dims
        self.tfidf = None
        self.svd = None

    def fit(self, corpus: list[str]) -> "LSAEmbedder":
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.decomposition import TruncatedSVD
        self.tfidf = TfidfVectorizer(analyzer=_analyzer, sublinear_tf=True)
        X = self.tfidf.fit_transform(corpus)
        k = max(2, min(self.dims, X.shape[0] - 1, X.shape[1] - 1))
        self.svd = TruncatedSVD(n_components=k, random_state=42).fit(X)
        return self

    def encode(self, texts: list[str]) -> np.ndarray:
        X = self.tfidf.transform(texts)
        return _normalise(self.svd.transform(X))


def get_embedder(kind: str = config.EMBEDDER):
    """Return an embedder. 'auto' tries sentence-transformers first, then LSA."""
    kind = kind.lower()
    if kind in ("sbert", "auto"):
        try:
            return SBertEmbedder()
        except Exception as exc:                                  # not installed / model not downloadable
            if kind == "sbert":
                raise
            print(f"[embedder] sentence-transformers unavailable ({type(exc).__name__}); "
                  f"falling back to offline LSA embeddings.")
    return LSAEmbedder()
