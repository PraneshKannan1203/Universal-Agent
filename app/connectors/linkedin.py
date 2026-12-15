from typing import Any

from app.config import settings
from app.connectors.base import BaseConnector


class LinkedinConnector(BaseConnector):
    name = "linkedin"

    def search(self, entity: str, interpretation: dict[str, Any]) -> dict[str, Any]:
        if not settings.linkedin_access_token:
            return {
                "items": [],
                "status": "not_configured",
                "reason": "Set LINKEDIN_ACCESS_TOKEN; public search requires an approved LinkedIn API partner integration",
            }
        return {
            "items": [],
            "status": "restricted",
            "reason": "LinkedIn collection is available only through an approved authorized integration",
        }
