from app.core.exceptions import AuthenticationException, DuplicateResourceException
from app.core.security import create_access_token, hash_password, verify_password
from app.core.telemetry import logger, tracer
from app.db.models import User
from app.domain.interfaces import UserRepositoryProtocol


# ==============================================================================
# PRINCIPIO SOLID: S - Single Responsibility Principle (SRP)
# AuthService gestiona exclusivamente el registro y autenticación de usuarios.
# ==============================================================================
class AuthService:
    def __init__(self, user_repo: UserRepositoryProtocol):
        self._user_repo = user_repo

    def register(self, username: str, email: str, full_name: str, password: str) -> User:
        with tracer.start_as_current_span("auth.register"):
            existing = self._user_repo.get_by_username(username)
            if existing:
                raise DuplicateResourceException(f"El usuario '{username}' ya existe")
            user = self._user_repo.create(
                username=username,
                email=email,
                full_name=full_name,
                hashed_password=hash_password(password),
            )
            logger.info(
                f"Usuario registrado: {username}",
                extra={"event.name": "user_registered", "user.username": username},
            )
            return user

    def authenticate(self, username: str, password: str) -> tuple[str, User]:
        with tracer.start_as_current_span("auth.login"):
            user = self._user_repo.get_by_username(username)
            if not user or not verify_password(password, user.hashed_password):
                logger.warning(
                    f"Intento de login fallido para '{username}'",
                    extra={"event.name": "login_failed", "user.username": username},
                )
                raise AuthenticationException("Usuario o contraseña incorrectos")

            token = create_access_token(data={"sub": user.username, "uid": user.id})
            logger.info(
                f"Autenticación JWT exitosa para '{username}'",
                extra={"event.name": "login_success", "user.username": username},
            )
            return token, user
