from typing import Optional
from app.models.audit_log import AuditLog
from app.repositories.base import BaseRepository


class AuditRepository(BaseRepository):
    def __init__(self):
        super().__init__(AuditLog)

    def log(self, user_id: Optional[int], action: str, entity_type: str,
            entity_id: Optional[int] = None, details: Optional[dict] = None,
            ip_address: Optional[str] = None, user_agent: Optional[str] = None) -> AuditLog:
        return self.create(
            user_id=user_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            details_json=details,
            ip_address=ip_address,
            user_agent=user_agent,
        )
