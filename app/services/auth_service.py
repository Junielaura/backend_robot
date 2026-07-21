from typing import Optional, Tuple
from flask_jwt_extended import create_access_token, create_refresh_token
from werkzeug.security import generate_password_hash
from app.repositories import UserRepository
from app.models.user import User, UserRole
from app.services.audit_service import AuditService


class AuthService:
    def __init__(self):
        self.user_repo = UserRepository()

    def login(self, email: str, password: str, ip_address: Optional[str] = None,
              user_agent: Optional[str] = None) -> Tuple[Optional[dict], Optional[str]]:
        user = self.user_repo.get_by_email(email.strip().lower())
        if not user or not user.check_password(password):
            return None, 'Email ou mot de passe incorrect'

        if not user.is_active:
            return None, 'Compte désactivé. Contactez un administrateur.'

        tokens = self._generate_tokens(user)
        self.user_repo.update_last_login(user)

        AuditService.log(user.id, 'LOGIN', 'User', user.id,
                         {'email': email}, ip_address, user_agent)

        return {
            'user': user.to_dict(),
            'access_token': tokens['access_token'],
            'refresh_token': tokens['refresh_token'],
        }, None

    def refresh_token(self, user: User) -> dict:
        return self._generate_tokens(user)

    def _generate_tokens(self, user: User) -> dict:
        identity = str(user.id)
        additional_claims = {
            'role': user.role,
            'email': user.email,
            'full_name': user.full_name,
        }
        return {
            'access_token': create_access_token(identity=identity, additional_claims=additional_claims),
            'refresh_token': create_refresh_token(identity=identity, additional_claims=additional_claims),
        }

    def get_profile(self, user_id: int) -> Optional[User]:
        return self.user_repo.get_by_id(user_id)

    def forgot_password(self, email: str) -> Tuple[bool, str]:
        user = self.user_repo.get_by_email(email.strip().lower())
        if not user:
            return True, 'Si cet email existe, un lien de réinitialisation sera envoyé.'
        reset_token = create_access_token(identity=str(user.id), additional_claims={'type': 'reset'})
        AuditService.log(user.id, 'FORGOT_PASSWORD', 'User', user.id, {'email': email})
        return True, reset_token

    def reset_password(self, user_id: int, new_password: str) -> Tuple[bool, str]:
        user = self.user_repo.get_by_id(user_id)
        if not user:
            return False, 'Utilisateur introuvable'
        user.set_password(new_password)
        self.user_repo.update(user)
        AuditService.log(user.id, 'RESET_PASSWORD', 'User', user.id)
        return True, 'Mot de passe réinitialisé avec succès'

    def create_user(self, data: dict) -> Tuple[Optional[User], Optional[str]]:
        email = data.get('email', '').strip().lower()
        if self.user_repo.email_exists(email):
            return None, 'Un utilisateur avec cet email existe déjà'
        if data.get('role') not in [r.value for r in UserRole]:
            return None, f"Rôle invalide. Choisir parmi: {', '.join([r.value for r in UserRole])}"
        password = data.get('password', 'Default@123')
        user = self.user_repo.create(
            email=email,
            password_hash=generate_password_hash(password),
            full_name=data['full_name'],
            role=data['role'],
            phone=data.get('phone'),
        )
        return user, None
