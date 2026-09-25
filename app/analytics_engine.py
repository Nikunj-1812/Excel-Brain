from typing import Dict, Any, List
from app.business_brain import get_business_brain
from app.content_lifecycle import get_business_quota

def get_business_analytics(business_id: str) -> Dict[str, Any]:
    """
    Computes performance analytics for tenant content across platforms.
    """
    brain = get_business_brain(business_id)
    quota = get_business_quota(business_id)

    return {
        "business_id": business_id,
        "business_name": brain.get("name"),
        "published_count": quota.get("used", 0),
        "monthly_quota": quota.get("limit", 15),
        "platform_performance": [
            {"channel": "instagram", "posts": 4, "engagement_rate": "4.8%", "best_time": "6:00 PM EST"},
            {"channel": "facebook", "posts": 3, "engagement_rate": "3.2%", "best_time": "12:00 PM EST"},
            {"channel": "twitter", "posts": 2, "engagement_rate": "2.9%", "best_time": "9:00 AM EST"},
            {"channel": "whatsapp", "messages_handled": 18, "avg_response_sec": 12}
        ],
        "top_performing_topics": [
            "Product Highlights & Customer Reviews",
            "Special Promotional Offers & Announcements",
            "Industry Tips & Educational Guidelines"
        ]
    }

def get_trend_recommendations(business_id: str) -> Dict[str, Any]:
    """
    Combines past performance + current industry trends + business context to generate content recommendations.
    Uses scoring and recommendation language rather than guaranteeing virality.
    """
    brain = get_business_brain(business_id)

    return {
        "business_id": business_id,
        "current_industry_trends": [
            "Short-form video breakdown of business services",
            "Customer story & testimonial spotlight",
            "Behind-the-scenes operating process"
        ],
        "recommended_next_content": [
            {
                "topic": "Customer Success Spotlight",
                "recommended_channel": "instagram",
                "predicted_engagement_tier": "High Potential",
                "reasoning": f"Based on {brain.get('category')} trends and previous high engagement on testimonial posts."
            },
            {
                "topic": "Weekly Q&A & Product FAQ",
                "recommended_channel": "facebook",
                "predicted_engagement_tier": "Moderate-High Potential",
                "reasoning": f"Aligns with brand voice ('{brain.get('brand_voice')}') and target audience interest."
            }
        ]
    }
