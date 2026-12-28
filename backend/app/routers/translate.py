import json
import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from .. import llm, metrics, models, prompts
from ..database import get_db
from ..schemas import FeedbackRequest, TranslateRequest

router = APIRouter(prefix="/api", tags=["translate"])
log = logging.getLogger("officespeak")


def _apply_deterministic_scores(parsed: dict, input_text: str, output_text: str) -> None:
    """Replace the model's guesses for readability and buzzword density with
    computed values. Professionalism is left as the model's judgment — it has
    no closed-form definition. Mutates `parsed` in place.

    Skipped when nothing was translated (untranslatable inputs), since scoring
    an explanatory notice against the user's original message is meaningless.
    """
    if parsed.get("untranslatable"):
        parsed.pop("scores_before", None)
        parsed.pop("scores_after", None)
        return

    before = parsed.get("scores_before") or {}
    after = parsed.get("scores_after") or {}
    before.update(metrics.score_text(input_text))
    if output_text:
        after.update(metrics.score_text(output_text))
    # Preserve the model's professionalism call; default if it omitted one.
    before.setdefault("professionalism", 0)
    after.setdefault("professionalism", before["professionalism"])
    parsed["scores_before"] = before
    parsed["scores_after"] = after
    parsed["score_methods"] = {
        "readability": "flesch_reading_ease",
        "buzzword_density": "lexicon",
        "professionalism": "llm",
    }


@router.post("/translate")
async def translate(req: TranslateRequest, db: Session = Depends(get_db)):
    prompt = prompts.build(req)
    try:
        parsed, meta = await llm.complete(prompt)
    except llm.LLMError as exc:
        raise HTTPException(status_code=502, detail=str(exc))

    if req.compare:
        output_text = json.dumps(parsed.get("variants", []))
        tone = "compare"
    else:
        output_text = parsed.get("translation", "")
        tone = "decode" if req.mode == "reverse" else req.tone
        # Reverse mode grades the pasted message, so no "after" scores.
        _apply_deterministic_scores(
            parsed, req.text, "" if req.mode == "reverse" else output_text
        )

    row = models.Translation(
        mode=req.mode,
        tone=tone,
        context=req.context,
        modifiers=json.dumps(req.modifiers),
        input_text=req.text,
        output_text=output_text,
        changes=json.dumps(parsed.get("changes", [])),
        scores_before=json.dumps(parsed.get("scores_before", {})),
        scores_after=json.dumps(parsed.get("scores_after", {})),
        input_tokens=meta["input_tokens"],
        output_tokens=meta["output_tokens"],
        cost_usd=meta["cost_usd"],
        latency_ms=meta["latency_ms"],
    )
    # The user already waited for the rewrite, so a database problem must not cost
    # them the answer. They lose the feedback buttons and we lose one analytics row.
    try:
        db.add(row)
        db.commit()
        db.refresh(row)
        row_id = row.id
    except SQLAlchemyError:
        db.rollback()
        log.exception("could not save translation")
        row_id = None

    return {**parsed, "meta": meta, "id": row_id}


@router.post("/feedback")
def feedback(req: FeedbackRequest, db: Session = Depends(get_db)):
    row = db.get(models.Translation, req.translation_id)
    if not row:
        raise HTTPException(status_code=404, detail="Translation not found")
    row.feedback = req.rating
    db.commit()
    return {"ok": True}
