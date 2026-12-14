from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.exceptions import AuthenticationException
from app.core.security import decode_access_token
from app.db.database import get_db
from app.db.models import User
from app.repositories.sqlalchemy_repos import (
    SqlAlchemyEventRepository,
    SqlAlchemyOrderRepository,
    SqlAlchemyUserRepository,
)
from app.services.auth_service import AuthService
from app.services.event_service import EventService
from app.services.purchase_service import PurchaseService

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token", auto_error=False)


# ==============================================================================
# PRINCIPIO SOLID: D - Dependency Inversion Principle (DIP)
# Aquí se ensamblan las dependencias concretas y se inyectan en los servicios.
# ==============================================================================
def get_auth_service(db: Session = Depends(get_db)) -> AuthService:
    return AuthService(user_repo=SqlAlchemyUserRepository(db))


def get_event_service(db: Session = Depends(get_db)) -> EventService:
    repo = SqlAlchemyEventRepository(db)
    return EventService(event_reader=repo, event_writer=repo)


def get_purchase_service(db: Session = Depends(get_db)) -> PurchaseService:
    return PurchaseService(
        db=db,
        event_writer=SqlAlchemyEventRepository(db),
        order_repo=SqlAlchemyOrderRepository(db),
    )


def get_current_user(
    token: str | None = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    # La firma y la expiración se validan antes de resolver al usuario del JWT.
    if not token:
        raise AuthenticationException("Token de autenticación no proporcionado")

    payload = decode_access_token(token)
    username: str | None = payload.get("sub")
    if not username:
        raise AuthenticationException("Token inválido: falta el sujeto (sub)")

    user = SqlAlchemyUserRepository(db).get_by_username(username)
    if not user:
        raise AuthenticationException("Usuario asociado al token no existe")
    return user
