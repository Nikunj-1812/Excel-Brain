from fastapi import APIRouter
from app.analytics_engine import get_business_analytics, get_trend_recommendations

router = APIRouter(prefix="/api/analytics", tags=["Analytics & Trends"])

@router.get("/{business_id}/overview")
def get_analytics_overview(business_id: str):
    return get_business_analytics(business_id)

@router.get("/{business_id}/trends")
def get_recommendations(business_id: str):
    return get_trend_recommendations(business_id)
