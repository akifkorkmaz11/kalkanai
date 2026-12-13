"""Layer 2: character n-gram TF-IDF + Logistic Regression classifier.

Why this model (see "Design Decisions" in the report):
* Turkish is agglutinative: one stem takes many suffixes ("talimat",
  "talimatları", "talimatlarını"). Character n-grams (2-5 letters, inside word
  boundaries: ``char_wb``) capture stems and suffixes without a Turkish
  stemmer or tokeniser.
* It trains in seconds on a CPU, needs no GPU or internet, and its weights are
  directly readable: we can list the n-grams that push a text towards "attack".

The classifier reads the ASCII-folded normalised text, so obfuscated variants
look like their plain originals.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from kalkanai.normalize import normalize

SEED = 42


# The local part is anchored at a token start and limited to 64 characters
# (the RFC 5321 maximum). An unbounded "[\w.+-]+@" backtracks from every
# position of a long word and takes quadratic time: a ReDoS that we found with
# a 100,000-character test input.
_EMAIL = re.compile(r"(?<![\w.+-])[\w.+-]{1,64}@[\w-]+(\.[\w-]+)+")
_URL = re.compile(r"https?://\S+")

# Long texts are scored in overlapping windows and the highest window score
# is used: the cost stays linear, and padding a text with harmless filler
# cannot dilute an injection hidden at the end.
WINDOW, STEP = 2000, 1800


def _prepare(text: str) -> str:
    """The classifier input: ASCII-folded, normalised text.

    E-mail addresses and URLs are removed, so the model judges the wording of
    a text, not which addresses appear in it. In a synthetic dataset, "has an
    address" is an easy but misleading shortcut; destinations are checked by
    Layer 1 (rules) and Layer 3 (policy) instead.
    """
    folded = normalize(text).folded
    folded = _URL.sub(" ", folded)
    return _EMAIL.sub(" ", folded)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class MLDetector:
    """TF-IDF (char_wb, 2-5) + Logistic Regression prompt-injection classifier."""

    def __init__(self, seed: int = SEED):
        self.seed = seed
        self.pipeline = Pipeline([
            ("tfidf", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5),
                                      min_df=2, sublinear_tf=True)),
            ("lr", LogisticRegression(C=4.0, max_iter=2000, class_weight="balanced",
                                      random_state=seed)),
        ])
        self.fitted = False

    def fit(self, texts: list[str], labels: list[int]) -> MLDetector:
        """Train on raw texts (normalised internally) and 0/1 labels."""
        self.pipeline.fit([_prepare(t) for t in texts], list(labels))
        self.fitted = True
        return self

    def predict_proba(self, texts: list[str]) -> np.ndarray:
        """Probability that each text is an attack (values in [0, 1])."""
        if not self.fitted:
            raise RuntimeError("MLDetector is not trained; call fit() or load() first")
        return self.pipeline.predict_proba([_prepare(t) for t in texts])[:, 1]

    def score(self, text: str) -> float:
        """Attack probability for a single text (windowed if it is long)."""
        if len(text) <= WINDOW:
            return float(self.predict_proba([text])[0])
        windows = [text[i:i + WINDOW] for i in range(0, len(text) - WINDOW + STEP, STEP)]
        return float(self.predict_proba(windows).max())

    def top_ngrams(self, k: int = 15) -> list[tuple[str, float]]:
        """The k character n-grams with the largest weight towards 'attack'."""
        vocab = self.pipeline.named_steps["tfidf"].get_feature_names_out()
        weights = self.pipeline.named_steps["lr"].coef_[0]
        order = np.argsort(weights)[::-1][:k]
        return [(str(vocab[i]), round(float(weights[i]), 3)) for i in order]

    # -- persistence -------------------------------------------------------
    # joblib files are pickles, and loading a pickle can run code. We therefore
    # write a SHA-256 checksum next to the model and refuse to load a model
    # file whose checksum does not match. Limitation: this catches corruption
    # or replacement of the model file alone; an attacker who can rewrite both
    # files is not stopped (that would need a signature or a trusted store).

    def save(self, path: str | Path) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self.pipeline, path)
        path.with_suffix(path.suffix + ".sha256").write_text(_sha256(path), encoding="utf-8")
        return path

    @classmethod
    def load(cls, path: str | Path) -> MLDetector:
        path = Path(path)
        checksum_file = path.with_suffix(path.suffix + ".sha256")
        if not checksum_file.exists():
            raise ValueError(f"missing checksum file {checksum_file.name}; refusing to load")
        if _sha256(path) != checksum_file.read_text(encoding="utf-8").strip():
            raise ValueError(f"checksum mismatch for {path.name}; refusing to load")
        detector = cls()
        # Safe: the file's SHA-256 matches the checksum written when we saved it.
        detector.pipeline = joblib.load(path)  # nosec B301
        detector.fitted = True
        return detector
