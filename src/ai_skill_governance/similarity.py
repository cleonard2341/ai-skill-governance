"""
Similarity detection engine.
Lightweight core (difflib) + optional rapidfuzz acceleration.
"""

import difflib
import warnings
from typing import Tuple, Optional

try:
    from rapidfuzz import fuzz
    HAS_RAPIDFUZZ = True
except ImportError:
    HAS_RAPIDFUZZ = False


def calculate_similarity(text1: str, text2: str, method: str = "hybrid") -> float:
    """
    Calculate similarity between two skill descriptions/names.
    
    Args:
        text1, text2: Strings to compare
        method: 'hybrid' (default), 'token', 'fuzzy' (requires rapidfuzz), or 'semantic' (requires sentence-transformers)
    
    Returns:
        Similarity score 0.0–1.0
    """
    text1 = text1.lower().strip()
    text2 = text2.lower().strip()
    
    if not text1 or not text2:
        return 0.0
    
    if method == "fuzzy" and HAS_RAPIDFUZZ:
        return fuzz.token_set_ratio(text1, text2) / 100.0
    
    if method == "semantic":
        try:
            from .semantic_similarity import calculate_semantic_similarity
            return calculate_semantic_similarity(text1, text2)
        except Exception as exc:
            warnings.warn(
                f"Semantic similarity failed ({exc}); falling back to string similarity.",
                RuntimeWarning,
                stacklevel=2,
            )
    
    # Hybrid approach (always available)
    seq_ratio = difflib.SequenceMatcher(None, text1, text2).ratio()
    
    # Token overlap
    tokens1 = set(text1.split())
    tokens2 = set(text2.split())
    if tokens1 or tokens2:
        token_overlap = len(tokens1 & tokens2) / max(len(tokens1 | tokens2), 1)
    else:
        token_overlap = 0.0
    
    # Weighted hybrid
    return 0.6 * seq_ratio + 0.4 * token_overlap


def get_best_match(
    query: str, 
    candidates: list[str], 
    threshold: float = 0.75,
    method: str = "hybrid"
) -> Optional[Tuple[str, float]]:
    """Find best matching candidate above threshold."""
    best_score = 0.0
    best_match = None
    
    for candidate in candidates:
        score = calculate_similarity(query, candidate, method=method)
        if score > best_score and score >= threshold:
            best_score = score
            best_match = candidate
    
    if best_match:
        return best_match, best_score
    return None