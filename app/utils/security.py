import re
from typing import Tuple


def validate_password_strength(password: str) -> Tuple[bool, str]:
    if len(password) < 8:
        return False, 'Le mot de passe doit contenir au moins 8 caractères'
    if not re.search(r'[A-Z]', password):
        return False, 'Le mot de passe doit contenir au moins une majuscule'
    if not re.search(r'[a-z]', password):
        return False, 'Le mot de passe doit contenir au moins une minuscule'
    if not re.search(r'[0-9]', password):
        return False, 'Le mot de passe doit contenir au moins un chiffre'
    return True, 'Mot de passe valide'


def sanitize_input(value: str) -> str:
    import bleach
    return bleach.clean(value.strip(), tags=[], strip=True)
