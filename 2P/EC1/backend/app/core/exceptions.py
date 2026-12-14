from datetime import datetime, timezone
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from opentelemetry import trace
from opentelemetry.trace import Status, StatusCode

from app.core.telemetry import get_current_trace_id, logger


# ==============================================================================
# PRINCIPIO SOLID: S - Single Responsibility Principle (SRP)
# Este módulo tiene una única responsabilidad: definir las excepciones de dominio
# y centralizar su traducción a respuestas HTTP uniformes y observables.
# ==============================================================================
class AppException(Exception):
    """Excepción base de dominio para errores controlados del sistema."""

    def __init__(
        self,
        message: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        error_code: str = "BUSINESS_ERROR",
        details: dict | None = None,
    ):
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        self.details = details or {}
        super().__init__(message)


class ResourceNotFoundException(AppException):
    def __init__(self, message: str = "Recurso no encontrado", details: dict | None = None):
        super().__init__(
            message=message,
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="RESOURCE_NOT_FOUND",
            details=details,
        )


class InsufficientStockException(AppException):
    def __init__(self, message: str = "Stock insuficiente para completar la compra", details: dict | None = None):
        super().__init__(
            message=message,
            status_code=status.HTTP_409_CONFLICT,
            error_code="INSUFFICIENT_STOCK",
            details=details,
        )


class PaymentFailedException(AppException):
    def __init__(self, message: str = "El pago fue rechazado; transacción revertida (ROLLBACK)", details: dict | None = None):
        super().__init__(
            message=message,
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            error_code="PAYMENT_FAILED",
            details=details,
        )


class AuthenticationException(AppException):
    def __init__(self, message: str = "Credenciales inválidas o token no autorizado"):
        super().__init__(
            message=message,
            status_code=status.HTTP_401_UNAUTHORIZED,
            error_code="UNAUTHORIZED",
        )


class DuplicateResourceException(AppException):
    def __init__(self, message: str = "El recurso ya existe"):
        super().__init__(
            message=message,
            status_code=status.HTTP_409_CONFLICT,
            error_code="DUPLICATE_RESOURCE",
        )


class ValidationBusinessException(AppException):
    def __init__(self, message: str = "Regla de negocio inválida", details: dict | None = None):
        super().__init__(
            message=message,
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            error_code="BUSINESS_VALIDATION_ERROR",
            details=details,
        )


def _error_payload(error_code: str, message: str, details: dict | None = None) -> dict:
    return {
        "error": True,
        "error_code": error_code,
        "message": message,
        "details": details or {},
        "trace_id": get_current_trace_id(),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def register_exception_handlers(app: FastAPI) -> None:
    """Registra manejadores globales de excepciones para respuestas consistentes."""

    @app.exception_handler(AppException)
    async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
        # Un mismo contrato HTTP permite mostrar la causa y buscar su traza en SigNoz.
        span = trace.get_current_span()
        span.set_status(Status(StatusCode.ERROR, exc.message))
        span.record_exception(exc)

        logger.warning(
            f"Excepción de negocio [{exc.error_code}]: {exc.message}",
            extra={"error.code": exc.error_code, "http.status_code": exc.status_code},
        )
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_payload(exc.error_code, exc.message, exc.details),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        logger.warning(
            "Error de validación en los datos de entrada",
            extra={"error.code": "VALIDATION_ERROR", "http.status_code": 422},
        )
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content=_error_payload(
                "VALIDATION_ERROR",
                "Los datos enviados no cumplen con el formato requerido",
                {"errors": exc.errors()},
            ),
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        span = trace.get_current_span()
        span.set_status(Status(StatusCode.ERROR, str(exc)))
        span.record_exception(exc)

        logger.error(
            f"Error interno no controlado: {exc}",
            exc_info=exc,
            extra={"error.code": "INTERNAL_SERVER_ERROR", "http.status_code": 500},
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=_error_payload(
                "INTERNAL_SERVER_ERROR",
                "Ocurrió un error interno inesperado en el servidor",
            ),
        )
