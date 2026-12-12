"""
Semantic Similarity Engine (v0.2.0)
Uses sentence-transformers when available for high-quality embedding-based similarity.
Falls back to lightweight method if not installed.
"""

from typing import Optional, List, Tuple
import warnings

try:
    from sentence_transformers import SentenceTransformer
    import numpy as np
    HAS_SEMANTIC = True
except ImportError:
    HAS_SEMANTIC = False
    SentenceTransformer = None
    np = None

# Lazy-loaded model
_model = None
_MODEL_NAME = "all-MiniLM-L6-v2"  # Fast and effective default


def _get_model():
    global _model
    if _model is None and HAS_SEMANTIC:
        try:
            _model = SentenceTransformer(_MODEL_NAME)
        except Exception as e:
            warnings.warn(f"Failed to load semantic model: {e}. Falling back to string similarity.")
            return None
    return _model


def calculate_semantic_similarity(text1: str, text2: str) -> float:
    """
    Calculate semantic similarity using embeddings.
    Returns score between 0.0 and 1.0.
    """
    if not HAS_SEMANTIC:
        # Fallback to previous hybrid method
        from .similarity import calculate_similarity
        return calculate_similarity(text1, text2)
    
    model = _get_model()
    if model is None:
        from .similarity import calculate_similarity
        return calculate_similarity(text1, text2)
    
    try:
        embeddings = model.encode([text1, text2], convert_to_numpy=True)
        # Cosine similarity
        similarity = np.dot(embeddings[0], embeddings[1]) / (
            np.linalg.norm(embeddings[0]) * np.linalg.norm(embeddings[1])
        )
        return float(max(0.0, min(1.0, similarity)))
    except Exception as exc:
        warnings.warn(
            f"Semantic similarity failed ({exc}); falling back to string similarity.",
            RuntimeWarning,
            stacklevel=2,
        )
        from .similarity import calculate_similarity
        return calculate_similarity(text1, text2)


def get_semantic_best_match(
    query: str, 
    candidates: List[str], 
    threshold: float = 0.75
) -> Optional[Tuple[str, float]]:
    """Find best semantic match above threshold."""
    best_score = 0.0
    best_match = None
    
    for candidate in candidates:
        score = calculate_semantic_similarity(query, candidate)
        if score > best_score and score >= threshold:
            best_score = score
            best_match = candidate
    
    if best_match:
        return best_match, best_score
    return None


def is_semantic_available() -> bool:
    return HAS_SEMANTIC