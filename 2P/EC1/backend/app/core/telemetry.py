from collections import deque
import json
import logging
from threading import Lock
from typing import Any

from opentelemetry import metrics, trace
from opentelemetry.exporter.otlp.proto.http._log_exporter import OTLPLogExporter
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk._logs import LoggerProvider, LoggingHandler
from opentelemetry.sdk._logs.export import BatchLogRecordProcessor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

from app.core.config import settings

# Buffer circular en memoria para inspeccionar logs recientes desde la UI de demostración
RECENT_LOGS: deque[dict[str, Any]] = deque(maxlen=100)

_metrics_lock = Lock()
METRICS_STATE: dict[str, Any] = {
    "total_purchases": 0,
    "successful_purchases": 0,
    "failed_purchases": 0,
    "total_duration_ms": 0.0,
}


def record_purchase_metric(duration_ms: float, success: bool) -> None:
    with _metrics_lock:
        METRICS_STATE["total_purchases"] += 1
        if success:
            METRICS_STATE["successful_purchases"] += 1
        else:
            METRICS_STATE["failed_purchases"] += 1
        METRICS_STATE["total_duration_ms"] += duration_ms


def get_metrics_summary() -> dict[str, Any]:
    with _metrics_lock:
        total = METRICS_STATE["total_purchases"]
        ok = METRICS_STATE["successful_purchases"]
        failed = METRICS_STATE["failed_purchases"]
        avg_ms = round(METRICS_STATE["total_duration_ms"] / total, 2) if total > 0 else 0.0
        success_rate = round((ok / total) * 100, 1) if total > 0 else 100.0
        return {
            "total_purchases": total,
            "successful_purchases": ok,
            "failed_purchases": failed,
            "success_rate_pct": success_rate,
            "avg_duration_ms": avg_ms,
        }

EXTRA_FIELDS = (
    "event.name",
    "event.id",
    "order.id",
    "user.username",
    "ticket.tier",
    "ticket.quantity",
    "demo.scenario",
    "http.status_code",
    "error.code",
)


class JsonLogFormatter(logging.Formatter):
    """Formateador JSON estructurado que correlaciona cada log con trace_id y span_id."""

    def format(self, record: logging.LogRecord) -> str:
        span_ctx = trace.get_current_span().get_span_context()
        payload: dict[str, Any] = {
            "time": self.formatTime(record, "%Y-%m-%d %H:%M:%S"),
            "severity": record.levelname,
            "service": settings.OTEL_SERVICE_NAME,
            "message": record.getMessage(),
        }
        for key in EXTRA_FIELDS:
            if key in record.__dict__:
                payload[key] = record.__dict__[key]

        if span_ctx and span_ctx.is_valid:
            payload["trace_id"] = f"{span_ctx.trace_id:032x}"
            payload["span_id"] = f"{span_ctx.span_id:016x}"

        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)

        RECENT_LOGS.appendleft(payload)
        return json.dumps(payload, ensure_ascii=False)


def get_current_trace_id() -> str | None:
    span_ctx = trace.get_current_span().get_span_context()
    if span_ctx and span_ctx.is_valid:
        return f"{span_ctx.trace_id:032x}"
    return None


def _setup_telemetry():
    resource = Resource.create(
        {
            "service.name": settings.OTEL_SERVICE_NAME,
            "deployment.environment.name": "ec1-ticketvault",
        }
    )

    tracer_provider = TracerProvider(resource=resource)
    meter_provider = MeterProvider(resource=resource)
    logger_provider = LoggerProvider(resource=resource)

    if settings.OTEL_ENABLED:
        base_url = settings.OTEL_EXPORTER_OTLP_ENDPOINT.rstrip("/")
        tracer_provider.add_span_processor(
            BatchSpanProcessor(
                OTLPSpanExporter(endpoint=f"{base_url}/v1/traces"),
                schedule_delay_millis=1000,
            )
        )
        metric_reader = PeriodicExportingMetricReader(
            OTLPMetricExporter(endpoint=f"{base_url}/v1/metrics"),
            export_interval_millis=5000,
        )
        meter_provider = MeterProvider(resource=resource, metric_readers=[metric_reader])
        logger_provider.add_log_record_processor(
            BatchLogRecordProcessor(
                OTLPLogExporter(endpoint=f"{base_url}/v1/logs"),
                schedule_delay_millis=1000,
            )
        )

    trace.set_tracer_provider(tracer_provider)
    metrics.set_meter_provider(meter_provider)

    app_logger = logging.getLogger("ticketvault")
    app_logger.setLevel(logging.INFO)
    app_logger.propagate = False
    app_logger.handlers.clear()

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(JsonLogFormatter())
    app_logger.addHandler(console_handler)

    if settings.OTEL_ENABLED:
        app_logger.addHandler(LoggingHandler(logger_provider=logger_provider))

    app_tracer = trace.get_tracer("ticketvault.tracer")
    app_meter = metrics.get_meter("ticketvault.meter")

    purchases_counter = app_meter.create_counter(
        "ticketvault.purchases.total",
        description="Total de intentos de compra de entradas",
    )
    purchase_errors_counter = app_meter.create_counter(
        "ticketvault.purchases.errors",
        description="Total de errores en compras de entradas",
    )
    purchase_duration_hist = app_meter.create_histogram(
        "ticketvault.purchases.duration_ms",
        unit="ms",
        description="Duración de operaciones de compra en milisegundos",
    )

    return (
        app_logger,
        app_tracer,
        purchases_counter,
        purchase_errors_counter,
        purchase_duration_hist,
    )


logger, tracer, purchases_counter, purchase_errors_counter, purchase_duration_hist = (
    _setup_telemetry()
)
