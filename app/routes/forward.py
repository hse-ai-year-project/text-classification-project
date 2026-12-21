from fastapi import APIRouter, HTTPException

# (Данила): принять текст и вернуть метку

router = APIRouter(tags=["forward"])


@router.post("/forward")
def forward() -> None:

    raise HTTPException(status_code=501, detail="Not implemented yet")
