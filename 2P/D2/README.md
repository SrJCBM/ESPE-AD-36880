# D2 · Observabilidad de pedidos con SigNoz

Dos servicios Python simulan una reserva de inventario. `pedidos` recibe la solicitud HTTP y llama a `inventario`. Ambos exportan logs, métricas y trazas por OTLP/HTTP al colector de SigNoz. El entorno completo corre en Docker Compose.

```mermaid
flowchart LR
    Cliente -->|HTTP :8092| P[pedidos]
    P -->|HTTP + traceparent| I[inventario]
    P -->|OTLP| C[Colector SigNoz]
    I -->|OTLP| C
    C --> DB[(ClickHouse)]
    S[SigNoz :8080] --> DB
```

## Instalación y configuración

- Docker con contenedores Linux y Docker Compose **2.20.0 o superior**. Deja al menos 4 GB de memoria disponibles para Docker.
- Conexión a Internet para la primera compilación, las imágenes y la descarga de la función de cuantiles de SigNoz. El arranque inicial puede tardar varios minutos.
- Ejecuta los comandos desde `2P/D2`. Python se ejecuta dentro de los contenedores.

```bash
git clone https://github.com/SrJCBM/ESPE-AD-36880.git
cd ESPE-AD-36880/2P/D2
docker compose up -d --build --wait --wait-timeout 300
docker compose ps -a
```

Entra en [SigNoz local](http://localhost:8080), crea el usuario administrador de tu instalación y abre la interfaz. Los servicios internos y ClickHouse se comunican dentro de la red de Compose. Los únicos puertos publicados son el de SigNoz y el de pedidos, ambos en loopback. Las tareas `init-clickhouse` y `migrator` deben finalizar con código 0.

Si necesitas otros puertos o una demora distinta, crea un archivo `.env` en esta carpeta antes de levantar el entorno. Estos son los valores predeterminados.

```dotenv
ORDERS_PORT=8092
SIGNOZ_PORT=8080
INVENTORY_DELAY_SECONDS=1.5
```

Mantén la demora por debajo de seis segundos para que el escenario lento llegue a completar la reserva. Los datos son sintéticos y la reserva se simula en memoria. No se requieren cuentas de nube ni claves de ingestión.

## Ejecutar los tres escenarios

```bash
docker compose exec -T pedidos python demo.py
docker compose logs --no-log-prefix pedidos inventario
```

El script crea un ID de pedido distinto para cada operación, valida el estado HTTP e imprime la duración y el `trace_id` para buscar la solicitud. También puedes enviar una operación individual en [pedidos](http://localhost:8092/pedidos/d2-manual?escenario=latencia).

| Escenario | HTTP en pedidos | Qué observar |
| --- | --- | --- |
| `exito` | 200 | Eventos INFO de recepción y finalización en ambos servicios. |
| `latencia` | 200 | Evento WARN/WARNING en inventario y un retraso de aproximadamente 1,5 s propagado a pedidos. |
| `error` | 502 | Excepción simulada en inventario, HTTP 500 interno y ERROR en los dos servicios. |

Los logs de consola están en JSON y los registros OTLP conservan los atributos. `order.id`, `request.id`, `product.sku` y `demo.scenario` identifican la operación. El contexto W3C `traceparent` conecta los spans de ambos servicios y los registros de la misma solicitud comparten el `trace_id`. Los identificadores individuales quedan fuera de las etiquetas de las métricas para que cada pedido no cree una serie temporal nueva.

## Visualizar la telemetría en SigNoz

Después de generar tráfico, espera entre 10 y 20 segundos y selecciona un rango reciente, por ejemplo, **Last 30 minutes**. Las capturas muestran una ejecución local del 4 de diciembre de 2026. Los identificadores y tiempos cambian al repetirla.

### 1. Logs

Abre **Logs** y filtra por el `trace_id` devuelto para `latencia`. El evento `inventory.delay` muestra el servicio, el nivel de advertencia y la demora simulada. Para ver la excepción, usa el identificador de `error` y abre un registro ERROR. También puedes consultar ambos escenarios con `demo.scenario` en los atributos del registro. El explorador usa `WARN` para el nivel `WARNING` del log JSON.

![Explorador de logs de SigNoz con INFO, WARN y ERROR](docs/capturas/01-logs.png)

![Detalle de la advertencia de inventario, con trace_id y duración de 1500 ms](docs/capturas/02-log-contexto.png)

### 2. Trazas distribuidas

Abre **Traces** y busca la traza de `latencia` con su identificador. La cascada contiene el span servidor de `pedidos`, la llamada HTTP saliente y el span servidor de `inventario`. El último span explica la mayor parte del tiempo. En la ejecución registrada, el span de `inventario` duró **1.501,11 ms** frente a **1.504,90 ms** del span raíz. Eso ubica la demora en el servicio de inventario. En la traza de `error`, el span de inventario registró HTTP 500 y un evento `RuntimeError`. El span raíz registró el HTTP 502 que recibió el cliente.

![Cascada de la traza lenta con pedidos e inventario](docs/capturas/03-traza-latencia.png)

![Cascada de error con HTTP 500 en inventario y HTTP 502 en pedidos](docs/capturas/04-traza-error.png)

### 3. Métricas

Abre **Metrics → Explorer**. Busca `demo.request.duration.max`, agrega `demo.scenario` en **Aggregate across time series → by** y ejecuta **Run Query**. SigNoz guarda el histograma `demo.request.duration` (ms) en series derivadas, entre ellas `.max` y `.count`. La gráfica compara el máximo registrado por escenario. `latencia` se mantiene alrededor de **1,5 s**, mientras que `exito` y `error` aparecen cerca de cero en esa escala. Para contar operaciones, usa `demo.requests` y agrupa por `service.name`, `demo.scenario` o `demo.outcome`.

![Métrica de duración en SigNoz agrupada por escenario](docs/capturas/05-metricas.png)

## Detener

```bash
docker compose down
```

Compose conserva el historial y el usuario de SigNoz en volúmenes nombrados.

Para repetir la prueba, vuelve a ejecutar `docker compose up -d --wait` y `docker compose exec -T pedidos python demo.py`. Si un servicio queda pendiente durante el primer arranque, revisa `docker compose ps -a` y `docker compose logs --tail 50 migrator otel-collector`.

## Configuración de SigNoz

La demo fija SigNoz `v0.128.0`, su colector `v0.144.5` y las versiones de ClickHouse y ZooKeeper. Los archivos en `observability/` se basan en [la distribución oficial de SigNoz v0.128.0](https://github.com/SigNoz/signoz/tree/v0.128.0/deploy). La licencia original se conserva en [LICENSE-upstream](observability/LICENSE-upstream). Para instalaciones actuales de uso general, consulta la [guía oficial de Foundry](https://signoz.io/docs/install/docker/).
