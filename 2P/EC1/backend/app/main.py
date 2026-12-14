from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor

from app.api.routes import auth, demo, events, orders
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.telemetry import logger
from app.db.database import engine, init_db_and_seed


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db_and_seed()
    logger.info("TicketVault API iniciada y base de datos inicializada")
    yield


app = FastAPI(
    title=settings.APP_NAME,
    description="Sistema de Venta de Entradas con Stock Limitado (SOLID, ACID, JWT, OpenTelemetry + SigNoz)",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)

app.include_router(auth.router)
app.include_router(events.router)
app.include_router(orders.router)
app.include_router(demo.router)


@app.get("/health", tags=["Salud"])
def health():
    return {"status": "ok", "service": settings.OTEL_SERVICE_NAME}


FastAPIInstrumentor.instrument_app(app)
SQLAlchemyInstrumentor().instrument(engine=engine)
