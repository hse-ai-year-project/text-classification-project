from collections.abc import Sequence

from pydantic import ConfigDict, validate_call
from sqlalchemy import delete, func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db.models import Prediction
from app.schemas.common import Label
from app.schemas.history import DeletePeriod, HistoryParams
from app.schemas.prediction import Headline


@validate_call(config=ConfigDict(arbitrary_types_allowed=True))
def create_prediction(
    db: Session,
    *,
    text: Headline,
    label: Label,
    model_version: str,
    user_id: int | None,
) -> Prediction:
    prediction = Prediction(
        user_id=user_id, text=text, label=label.value, model_version=model_version
    )
    try:
        db.add(prediction)
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise
    return prediction


def list_predictions(
    db: Session, user_id: int, params: HistoryParams
) -> tuple[Sequence[Prediction], int]:
    filters = [Prediction.user_id == user_id]
    if params.label is not None:
        filters.append(Prediction.label == params.label.value)
    if params.date_from is not None:
        filters.append(Prediction.created_at >= params.date_from)
    if params.date_to is not None:
        filters.append(Prediction.created_at < params.date_to)

    count = select(func.count()).select_from(Prediction).where(*filters)
    total = db.execute(count).scalar_one()
    offset = (params.page - 1) * params.page_size
    if offset >= total:
        return [], total

    query = (
        select(Prediction)
        .where(*filters)
        .order_by(Prediction.created_at.desc(), Prediction.id.desc())
        .offset(offset)
        .limit(params.page_size)
    )
    return db.scalars(query).all(), total


def delete_predictions(db: Session, user_id: int, period: DeletePeriod) -> int:
    query = delete(Prediction).where(
        Prediction.user_id == user_id,
        Prediction.created_at >= period.date_from,
        Prediction.created_at < period.date_to,
    )
    try:
        result = db.execute(query)
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise
    return result.rowcount
