from fastapi import APIRouter

router = APIRouter(prefix="/health", tags=["health"])


@router.get(
    "/",
    summary="Health Check",
)
def health_check():
    return {"status": "ok"}
