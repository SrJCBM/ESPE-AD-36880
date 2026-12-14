# TicketVault

Proyecto final del segundo parcial de Arquitectura de Software (ESPE). TicketVault vende entradas para eventos con cupos limitados. Si dos solicitudes compiten por la última entrada, solo una puede confirmar la compra. Si el pago simulado falla, la entrada vuelve a estar disponible al revertir la transacción.

## Funcionalidades

- Registrar usuarios, iniciar sesión con JWT y consultar el historial propio.
- Consultar la cartelera, publicar eventos y comprar entradas de tarifa general, VIP o estudiante.
- Consultar el importe, la referencia de pago simulada y el identificador de traza de cada compra.
- Ejecutar escenarios reproducibles de atomicidad, consistencia, aislamiento y autenticación desde el laboratorio.

## Ejecutar con Docker

Usa Docker Desktop con el motor Linux y Docker Compose v2 con soporte para `include`. Desde la raíz del repositorio:

```powershell
cd 2P/EC1
docker compose up -d --build --wait
docker compose ps -a
```

En el primer arranque se descargan las imágenes y se inicializa SigNoz. Los servicios principales quedan activos y `init-clickhouse` y `migrator` terminan con código `0`.

| Componente | Dirección |
| --- | --- |
| Frontend | [http://localhost:3000](http://localhost:3000) |
| API y Swagger | [http://localhost:8000/docs](http://localhost:8000/docs) |
| Salud de la API | [http://localhost:8000/health](http://localhost:8000/health) |
| SigNoz | [http://localhost:8080](http://localhost:8080) |

Puedes iniciar sesión en TicketVault con `estudiante` / `espe2026` o `admin` / `admin123`. Son cuentas del entorno local y ambas tienen las mismas acciones. Si SigNoz abre el registro inicial, crea una cuenta local de SigNoz para poder consultar las señales.

El frontend está servido por Nginx, que reenvía `/api/` a FastAPI. FastAPI usa PostgreSQL para las compras y envía trazas, logs y métricas por OTLP al Collector, que alimenta el almacenamiento consultado por SigNoz. El Collector carga la configuración incluida en el repositorio desde el arranque. La cuenta de SigNoz se usa para consultar las señales en su interfaz.

## Demostrar el sistema

1. Inicia sesión. En **Cartelera y Compra**, publica un evento con precio de $20 y compra dos entradas VIP. **Mis Entradas** debe mostrar $60, la referencia de pago y el `trace_id`.
2. En **Demo Técnica**, ejecuta los escenarios de la tabla. Cada prueba ACID prepara un evento independiente con una entrada fuera de la cartelera. El resultado compara lecturas hechas desde sesiones separadas de la compra.

| Escenario | Resultado esperado | Estado en PostgreSQL |
| --- | --- | --- |
| Atomicidad | `402 PAYMENT_FAILED` | Stock `1 → 1`, órdenes `0 → 0` |
| Consistencia y excepción | `409 INSUFFICIENT_STOCK` al pedir dos entradas | Stock `1 → 1`, órdenes `0 → 0` |
| Aislamiento | Un hilo compra y el otro recibe `INSUFFICIENT_STOCK` | Stock `1 → 0`, órdenes `0 → 1`. El JSON incluye el ID ganador |
| Solicitud sin token | `401 UNAUTHORIZED` al consultar el historial | La petición se detiene al verificar la autenticación |

3. Para probar **durabilidad**, anota el ID de la orden confirmada y reinicia PostgreSQL. Cuando vuelva a estar saludable, actualiza **Mis Entradas** y busca ese mismo ID.

```powershell
docker compose restart postgres
docker compose up -d --wait postgres
```

4. En **SigNoz**, busca el servicio `ticketvault-backend` en el intervalo reciente. Abre la traza de la compra por su `trace_id` y localiza el registro de confirmación con el mismo identificador. En métricas, busca `ticketvault.purchases.total`, `ticketvault.purchases.errors` y las series del histograma, como `ticketvault.purchases.duration_ms.count` y `ticketvault.purchases.duration_ms.bucket`. El panel del laboratorio muestra además un resumen en memoria del proceso local.

## Decisiones en el código

| Concepto | Dónde verlo | Qué explicar |
| --- | --- | --- |
| SRP | [Repositorios](backend/app/repositories/sqlalchemy_repos.py), [servicios](backend/app/services/) y [excepciones](backend/app/core/exceptions.py) | Los repositorios acceden a datos, el servicio coordina la compra y el manejador traduce errores a respuestas HTTP uniformes. |
| OCP y LSP | [Estrategias](backend/app/domain/strategies.py) | El servicio recibe una estrategia de precios intercambiable. Exponer una tarifa nueva también requiere registrarla y admitirla en la entrada pública. Ambas pasarelas simuladas respetan el contrato de retornar una referencia o lanzar `PaymentFailedException`. |
| ISP | [Interfaces](backend/app/domain/interfaces.py) | El contrato para bloquear y descontar stock es independiente de los contratos de lectura y creación de eventos. |
| DIP | [Servicio de compras](backend/app/services/purchase_service.py) y [dependencias](backend/app/api/dependencies.py) | El servicio recibe los contratos de repositorio, transacción, tarifa y pago. La API aporta las implementaciones y los tests las sustituyen por dobles. |
| ACID | [Compra](backend/app/services/purchase_service.py), [repositorio](backend/app/repositories/sqlalchemy_repos.py) y [modelos](backend/app/db/models.py) | `FOR UPDATE` serializa las compras sobre la misma fila. Las restricciones `CHECK` protegen los datos. El descuento y la orden se confirman juntos, y el volumen `postgres_data` conserva lo confirmado. |
| JWT y observabilidad | [Dependencias](backend/app/api/dependencies.py) y [telemetría](backend/app/core/telemetry.py) | Las rutas protegidas validan el JWT. Los spans de compra, los logs y la orden comparten un `trace_id`. |

La transacción ACID cubre los cambios en PostgreSQL. La pasarela genera una referencia simulada o rechaza el pago. Un cobro externo real requeriría su propio mecanismo de coordinación y reintentos.

## Pruebas

```powershell
docker compose exec -T -e OTEL_ENABLED=false backend python -m pytest -q tests/test_solid_and_purchase.py
docker compose exec -T -e TICKETVAULT_TEST_API=http://frontend/api/v1 backend python -m pytest -q tests/test_lab_integration.py
```

Las pruebas unitarias verifican las estrategias y la coordinación de la transacción con dobles. Las pruebas de integración hacen solicitudes HTTP al sistema levantado y comprueban JWT, rollback, stock insuficiente y la compra concurrente contra PostgreSQL.
