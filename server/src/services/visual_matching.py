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
GLOBAL_SEARCH_LIMIT = 30
VISUAL_RESULT_LIMIT = 30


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


class GlobalVisualSearchIndex:
    """In-memory artwork matrix used only when OCR cannot resolve a title."""

    def __init__(self) -> None:
        self.card_ids: list[Any] = []
        self.embeddings = np.empty((0, 0), dtype=np.float32)

    @property
    def is_loaded(self) -> bool:
        return bool(self.card_ids)

    def load(self, entries: list[dict[str, Any]]) -> None:
        card_ids = []
        embeddings = []
        for entry in entries:
            embedding = embedding_from_bytes(entry["art_embedding"])
            if not embedding.size:
                continue
            card_ids.append(entry["card_id"])
            embeddings.append(embedding)
        if not embeddings:
            self.card_ids = []
            self.embeddings = np.empty((0, 0), dtype=np.float32)
            return
        dimensions = embeddings[0].shape
        valid = [
            (card_id, embedding)
            for card_id, embedding in zip(card_ids, embeddings, strict=True)
            if embedding.shape == dimensions
        ]
        self.card_ids = [card_id for card_id, _ in valid]
        self.embeddings = np.ascontiguousarray(
            np.stack([embedding for _, embedding in valid])
        )

    def search(
        self, query_art: np.ndarray, limit: int = GLOBAL_SEARCH_LIMIT
    ) -> list[Any]:
        if (
            not self.is_loaded
            or query_art.ndim != 1
            or self.embeddings.shape[1] != query_art.shape[0]
        ):
            return []
        scores = self.embeddings @ query_art
        take = min(len(scores), max(limit * 4, limit))
        indexes = np.argpartition(scores, -take)[-take:]
        indexes = indexes[np.argsort(scores[indexes])[::-1]]
        unique_card_ids = []
        seen = set()
        for index in indexes:
            card_id = self.card_ids[int(index)]
            if card_id in seen:
                continue
            seen.add(card_id)
            unique_card_ids.append(card_id)
            if len(unique_card_ids) >= limit:
                break
        return unique_card_ids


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

    ranked = ranked[:VISUAL_RESULT_LIMIT]

    top = scored[0]
    if top["visual_score"] < CONFIDENCE_THRESHOLD:
        return ranked, "low_confidence", top["id"]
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
            return ranked, "ambiguous", top["id"]

    return ranked, "confident", top["id"]
