from typing import Optional
from app.repositories import AuditRepository


class AuditService:
    repo = AuditRepository()

    @classmethod
    def log(cls, user_id: Optional[int], action: str, entity_type: str,
            entity_id: Optional[int] = None, details: Optional[dict] = None,
            ip_address: Optional[str] = None, user_agent: Optional[str] = None):
        cls.repo.log(user_id, action, entity_type, entity_id, details, ip_address, user_agent)
