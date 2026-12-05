import json
import os
import re
import time
import uuid
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlsplit
from urllib.request import Request, urlopen

from opentelemetry.propagate import extract, inject
from opentelemetry.trace import SpanKind, Status, StatusCode

from telemetry import SERVICE, duration, logger, operations, tracer


SCENARIOS = {"exito", "latencia", "error"}
SKU = "CAFE-001"
ORDER_ID = re.compile(r"[A-Za-z0-9-]{1,48}")
DELAY = float(os.getenv("INVENTORY_DELAY_SECONDS", "1.5"))
INVENTORY_URL = os.getenv("INVENTORY_URL", "http://inventario:8000")


def reserve(scenario, fields):
    if scenario == "latencia":
        logger.warning("Se aplicó una demora simulada en inventario", extra={
            **fields, "event.name": "inventory.delay", "duration.ms": round(DELAY * 1000),
        })
        time.sleep(DELAY)
    if scenario == "error":
        raise RuntimeError("Fallo simulado al reservar existencias")
    return HTTPStatus.OK, {"result": "reservado", "sku": SKU}


def call_inventory(order_id, scenario, fields):
    url = f"{INVENTORY_URL}/reservas/{order_id}?escenario={scenario}"
    with tracer.start_as_current_span("GET inventario /reservas/{id}", kind=SpanKind.CLIENT,
                                      record_exception=False, set_status_on_exception=False,
                                      attributes={**fields, "http.request.method": "GET",
                                                  "server.address": "inventario"}) as span:
        headers = {"X-Request-ID": fields["request.id"]}
        inject(headers)
        try:
            with urlopen(Request(url, headers=headers), timeout=6) as response:
                span.set_attribute("http.response.status_code", response.status)
                result = json.load(response)
        except (HTTPError, URLError, TimeoutError, ValueError) as error:
            if isinstance(error, HTTPError):
                span.set_attribute("http.response.status_code", error.code)
                error.close()
            span.record_exception(error)
            span.set_status(Status(StatusCode.ERROR, "Inventario no completó la reserva"))
            raise
    return HTTPStatus.OK, result


class Handler(BaseHTTPRequestHandler):
    def log_message(self, _format, *_args):
        # La operación ya se registra mediante los eventos estructurados.
        return

    def respond(self, status, body):
        data = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        target = urlsplit(self.path)
        if target.path == "/health":
            self.respond(HTTPStatus.OK, {"service": SERVICE, "status": "ok"})
            return
        prefix = "/pedidos/" if SERVICE == "pedidos" else "/reservas/"
        order_id = target.path.removeprefix(prefix)
        if not target.path.startswith(prefix) or not ORDER_ID.fullmatch(order_id):
            self.respond(HTTPStatus.NOT_FOUND, {"error": "Ruta o identificador inválido"})
            return
        scenario = parse_qs(target.query).get("escenario", ["exito"])[0]
        if scenario not in SCENARIOS:
            self.respond(HTTPStatus.BAD_REQUEST, {"error": "Escenario inválido"})
            return
        request_id = self.headers.get("X-Request-ID", "") if SERVICE == "inventario" else ""
        fields = {
            "order.id": order_id,
            "product.sku": SKU,
            "demo.scenario": scenario,
            "request.id": request_id or uuid.uuid4().hex,
        }
        carrier = {key.lower(): value for key, value in self.headers.items()}
        route = prefix + "{id}"
        with tracer.start_as_current_span(f"GET {route}", context=extract(carrier),
                                          kind=SpanKind.SERVER, attributes={
                                              **fields, "http.request.method": "GET", "http.route": route,
                                          }) as span:
            start = time.perf_counter()
            logger.info("Operación recibida", extra={**fields, "event.name": "request.received"})
            try:
                if SERVICE == "pedidos":
                    status, result = call_inventory(order_id, scenario, fields)
                else:
                    status, result = reserve(scenario, fields)
                outcome = "ok"
            except Exception as error:
                status = HTTPStatus.BAD_GATEWAY if SERVICE == "pedidos" else HTTPStatus.INTERNAL_SERVER_ERROR
                outcome = "error"
                span.record_exception(error)
                span.set_status(Status(StatusCode.ERROR, str(status)))
                result = {"error": "No se pudo reservar el inventario"}
                logger.exception("No se pudo completar la operación", extra={
                    **fields, "event.name": "request.failed", "http.response.status_code": int(status),
                    "duration.ms": round((time.perf_counter() - start) * 1000, 2),
                })

            elapsed = (time.perf_counter() - start) * 1000
            span.set_attribute("http.response.status_code", int(status))
            dimensions = {"demo.scenario": scenario, "demo.outcome": outcome}
            operations.add(1, dimensions)
            duration.record(elapsed, dimensions)
            if outcome == "ok":
                logger.info("Operación completada", extra={
                    **fields, "event.name": "request.completed", "duration.ms": round(elapsed, 2),
                    "http.response.status_code": int(status),
                })
            trace_id = f"{span.get_span_context().trace_id:032x}"
        self.respond(status, {**result, "pedido_id": order_id, "escenario": scenario,
                              "trace_id": trace_id, "duracion_ms": round(elapsed, 2)})


if __name__ == "__main__":
    with ThreadingHTTPServer(("0.0.0.0", 8000), Handler) as server:
        server.serve_forever()
