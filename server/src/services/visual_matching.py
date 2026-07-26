from typing import Any, Literal

import numpy as np

RecognitionStatus = Literal[
    "confident", "ambiguous", "low_confidence", "visual_index_unavailable"
]

ART_WEIGHT = 0.8
FULL_CARD_WEIGHT = 0.2
CONFIDENCE_THRESHOLD = 0.72
MARGIN_THRESHOLD = 0.035
REFERENCE_TIE_THRESHOLD = 0.995


def embedding_to_bytes(embedding: np.ndarray) -> bytes:
    normalized = embedding.astype(np.float32)
    norm = np.linalg.norm(normalized)
    if norm:
        normalized = normalized / norm
    return normalized.tobytes()


def embedding_from_bytes(value: bytes) -> np.ndarray:
    return np.frombuffer(value, dtype=np.float32)


def cosine_similarity(left: np.ndarray, right: np.ndarray) -> float:
    if left.shape != right.shape or not left.size:
        return 0.0
    return float(np.clip(np.dot(left, right), -1.0, 1.0))


def rank_visual_candidates(
    candidates: list[dict[str, Any]],
    index_entries: list[dict[str, Any]],
    query_art: np.ndarray,
    query_full_card: np.ndarray,
) -> tuple[list[dict[str, Any]], RecognitionStatus, Any | None]:
    entries_by_card: dict[Any, list[dict[str, Any]]] = {}
    for entry in index_entries:
        entries_by_card.setdefault(entry["card_id"], []).append(entry)

    ranked: list[dict[str, Any]] = []
    reference_art: dict[Any, np.ndarray] = {}
    for candidate in candidates:
        best: tuple[float, float, float, np.ndarray] | None = None
        for entry in entries_by_card.get(candidate["id"], []):
            art = embedding_from_bytes(entry["art_embedding"])
            full_card = embedding_from_bytes(entry["full_card_embedding"])
            art_score = cosine_similarity(query_art, art)
            full_score = cosine_similarity(query_full_card, full_card)
            visual_score = ART_WEIGHT * art_score + FULL_CARD_WEIGHT * full_score
            if best is None or visual_score > best[2]:
                best = (art_score, full_score, visual_score, art)

        enriched = dict(candidate)
        enriched["name_score"] = float(candidate["score"])
        if best is None:
            enriched.update(art_score=None, full_card_score=None, visual_score=None)
        else:
            art_score, full_score, visual_score, art = best
            enriched.update(
                art_score=art_score,
                full_card_score=full_score,
                visual_score=visual_score,
            )
            reference_art[candidate["id"]] = art
        ranked.append(enriched)

    ranked.sort(
        key=lambda item: (
            item["visual_score"] is not None,
            item["visual_score"] or -1.0,
            item["score"],
        ),
        reverse=True,
    )
    scored = [item for item in ranked if item["visual_score"] is not None]
    if not scored:
        return ranked, "visual_index_unavailable", None

    top = scored[0]
    if top["visual_score"] < CONFIDENCE_THRESHOLD:
        return ranked, "low_confidence", None
    if len(scored) > 1:
        runner_up = scored[1]
        margin = top["visual_score"] - runner_up["visual_score"]
        top_reference = reference_art[top["id"]]
        runner_up_reference = reference_art[runner_up["id"]]
        references_tied = (
            cosine_similarity(top_reference, runner_up_reference)
            >= REFERENCE_TIE_THRESHOLD
        )
        if margin < MARGIN_THRESHOLD or references_tied:
            return ranked, "ambiguous", None

    return ranked, "confident", top["id"]
