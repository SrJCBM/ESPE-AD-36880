import json
import logging
import os

from opentelemetry import trace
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


SERVICE = os.environ["OTEL_SERVICE_NAME"]
FIELDS = ("event.name", "order.id", "product.sku", "demo.scenario",
          "request.id", "duration.ms", "http.response.status_code")


class JsonFormatter(logging.Formatter):
    def format(self, record):
        span = trace.get_current_span().get_span_context()
        document = {
            "time": self.formatTime(record),
            "severity": record.levelname,
            "service": SERVICE,
            "message": record.getMessage(),
            **{key: record.__dict__[key] for key in FIELDS if key in record.__dict__},
        }
        if span.is_valid:
            document["trace_id"] = f"{span.trace_id:032x}"
            document["span_id"] = f"{span.span_id:016x}"
        if record.exc_info:
            document["exception"] = self.formatException(record.exc_info)
        return json.dumps(document, ensure_ascii=False)


resource = Resource.create({"service.name": SERVICE, "deployment.environment.name": "d2-demo"})

traces = TracerProvider(resource=resource)
traces.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(), schedule_delay_millis=1000))
tracer = traces.get_tracer("d2.pedidos")

logs = LoggerProvider(resource=resource)
logs.add_log_record_processor(BatchLogRecordProcessor(OTLPLogExporter(), schedule_delay_millis=1000))
logger = logging.getLogger("d2.pedidos")
logger.setLevel(logging.INFO)
logger.propagate = False
console = logging.StreamHandler()
console.setFormatter(JsonFormatter())
logger.addHandler(console)
logger.addHandler(LoggingHandler(logger_provider=logs))

metrics = MeterProvider(resource=resource, metric_readers=[
    PeriodicExportingMetricReader(OTLPMetricExporter(), export_interval_millis=5000)
])
meter = metrics.get_meter("d2.pedidos")
operations = meter.create_counter("demo.requests", description="Operaciones HTTP de la demo")
duration = meter.create_histogram("demo.request.duration", unit="ms", explicit_bucket_boundaries_advisory=[10, 25, 50, 100, 250, 500, 1000, 1500, 2000, 4000])
