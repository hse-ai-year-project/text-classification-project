from fastapi import APIRouter, HTTPException

# (Данила): вернуть сведения о модели

router = APIRouter(tags=["service"])


@router.get("/info")
def info() -> None:

    raise HTTPException(status_code=501, detail="Not implemented yet")
