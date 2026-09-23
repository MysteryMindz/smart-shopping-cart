from __future__ import annotations

from dataclasses import dataclass
from math import ceil


class RecognitionError(ValueError):
    """Raised when frame predictions are not reliable enough for a transaction."""


@dataclass(frozen=True)
class VoteResult:
    product_id: str
    confidence: float
    winning_frames: int
    total_frames: int


def choose_product(
    predictions: list[dict],
    *,
    minimum_frame_confidence: float = 0.40,
    minimum_average_confidence: float = 0.65,
    minimum_vote_share: float = 0.60,
) -> VoteResult:
    if not predictions:
        raise RecognitionError("No image predictions were received.")

    grouped: dict[str, list[float]] = {}
    for prediction in predictions:
        product_id = str(prediction.get("product_id", "")).strip().lower()
        confidence = float(prediction.get("confidence", 0.0))
        if product_id and minimum_frame_confidence <= confidence <= 1.0:
            grouped.setdefault(product_id, []).append(confidence)

    if not grouped:
        raise RecognitionError("Every frame was below the confidence threshold.")

    winner, scores = max(
        grouped.items(),
        key=lambda item: (len(item[1]), sum(item[1]), item[0]),
    )
    winning_frames = len(scores)
    required_frames = max(2, ceil(len(predictions) * minimum_vote_share))
    average_confidence = sum(scores) / winning_frames

    if winning_frames < required_frames:
        raise RecognitionError("The image frames did not agree on one product.")
    if average_confidence < minimum_average_confidence:
        raise RecognitionError("The winning product confidence was too low.")

    return VoteResult(
        product_id=winner,
        confidence=round(average_confidence, 4),
        winning_frames=winning_frames,
        total_frames=len(predictions),
    )
