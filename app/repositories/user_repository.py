from typing import Optional
from app.models.user import User
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository):
    def __init__(self):
        super().__init__(User)

    def get_by_email(self, email: str) -> Optional[User]:
        return User.query.filter_by(email=email).first()

    def email_exists(self, email: str, exclude_id: Optional[int] = None) -> bool:
        query = User.query.filter_by(email=email)
        if exclude_id:
            query = query.filter(User.id != exclude_id)
        return query.first() is not None

    def update_last_login(self, user: User) -> None:
        from datetime import datetime
        user.last_login_at = datetime.utcnow()
        from app.extensions import db
        db.session.commit()
