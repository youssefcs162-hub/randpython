from fastapi import APIRouter, Depends

from core.security import require_role
from monitoring.metrics import metrics

router = APIRouter(prefix="/api/v1/monitoring", tags=["Monitoring"])


@router.get("/stats")
def get_stats(_=Depends(require_role("admin"))):
    """Return API metrics. Admin only."""
    return metrics.get_stats()


@router.get("/health")
def health_check():
    """Public health-check endpoint."""
    return {"status": "ok"}
