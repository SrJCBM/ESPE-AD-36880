"""Ejecuta y valida los tres escenarios desde el contenedor pedidos."""
import json
import time
from urllib.error import HTTPError
from urllib.request import urlopen


run_id = str(time.time_ns())
trace_ids = set()
for scenario, expected_status in (("exito", 200), ("latencia", 200), ("error", 502)):
    order_id = f"d2-{run_id}-{scenario}"
    url = f"http://127.0.0.1:8000/pedidos/{order_id}?escenario={scenario}"
    try:
        response = urlopen(url, timeout=10)
    except HTTPError as error:
        response = error
    with response:
        payload = json.load(response)
        status = response.code
    if status != expected_status or payload["pedido_id"] != order_id:
        raise RuntimeError(f"Respuesta inesperada: {status} {payload}")
    trace_id = payload["trace_id"]
    if len(trace_id) != 32 or int(trace_id, 16) == 0 or trace_id in trace_ids:
        raise RuntimeError(f"Identificador de traza inválido o repetido: {trace_id}")
    trace_ids.add(trace_id)
    print(json.dumps({"http": status, **payload}, ensure_ascii=False), flush=True)
