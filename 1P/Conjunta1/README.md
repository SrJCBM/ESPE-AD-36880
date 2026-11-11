# Chat en tiempo real con Python, hilos y Docker

Aplicación de consola para que un servidor y dos clientes intercambien mensajes sin esperar turnos. El servidor se ejecuta en Docker y los clientes en dos terminales independientes de Visual Studio Code.

El servidor distribuye cada mensaje a todos los clientes, incluido quien lo envió. Cada mensaje muestra la hora y el participante que escribió.

```text
[11:25:04] [SERVIDOR]: Hola, ¿cómo están?
[11:25:12] [CLIENTE 1]: Muy bien
[11:25:38] [CLIENTE 2]: De maravilla
```

## Archivos

| Archivo | Función |
| --- | --- |
| `servidorconjunta.py` | Acepta conexiones, asigna los números de cliente y distribuye mensajes. |
| `clientebidireccional.py` | Envía mensajes y recibe los de todos los participantes. Se ejecuta dos veces. |
| `docker-compose.yml` | Define la imagen, la carpeta montada, el puerto y el arranque del servidor. |
| `requirements.txt` | Declara la dependencia `prompt_toolkit`. |

## Requisitos

- Docker Desktop iniciado y configurado para contenedores Linux.
- Python 3.11 o posterior instalado en Windows para ejecutar los clientes.
- Visual Studio Code con dos terminales disponibles para los clientes.
- Conexión a Internet para descargar la imagen y las dependencias al arrancar el contenedor.

## Preparación

Abre una terminal de PowerShell en esta carpeta, `1P/Conjunta1`. Los comandos siguientes se ejecutan desde ella.

Instala la dependencia para los clientes de Windows.

```powershell
python -m pip install -r requirements.txt
```

Comprueba que Python, Docker y Compose estén disponibles.

```powershell
python --version
docker version
docker compose version
```

El servidor usa `HOST = '0.0.0.0'` para escuchar en las interfaces del contenedor. Los clientes usan `HOST = '127.0.0.1'` para conectarse al puerto publicado en esta computadora. Ambos programas usan el puerto `5000`.

## Ejecución

### 1. Iniciar el servidor en Docker

En una terminal del equipo, como la terminal integrada de Docker Desktop, ubicada en `1P/Conjunta1`, ejecuta los siguientes comandos en orden.

```powershell
docker compose up -d
docker attach chat-servidor
```

El primer comando crea e inicia el contenedor en segundo plano. El segundo conecta el teclado y la salida con el proceso del servidor para poder escribir en el chat.

Espera a que terminen las instalaciones de arranque. Aparecerá una salida similar a esta.

```text
Servidor listo. Esperando clientes...
Escribe mensajes o /salir para terminar.
Servidor >
```

Mantén esta terminal abierta para participar como servidor.

### 2. Conectar el Cliente 1

Abre una terminal de VS Code en `1P/Conjunta1` y ejecuta el cliente.

```powershell
python clientebidireccional.py
```

El servidor envía la bienvenida y la entrada cambia a `Cliente 1 >`.

### 3. Conectar el Cliente 2

Abre otra terminal de VS Code en la misma carpeta y ejecuta el mismo archivo.

```powershell
python clientebidireccional.py
```

La entrada cambia a `Cliente 2 >`. El servidor asigna los números por orden de conexión. Si alguien vuelve a conectarse durante la misma ejecución, recibe el siguiente número. Al reiniciar el servidor, la numeración comienza de nuevo.

## Prueba de funcionamiento

1. Envía un mensaje desde el servidor y comprueba que aparece en las dos terminales de clientes.
2. Envía un mensaje desde el Cliente 1 y comprueba que aparece en el servidor y en ambos clientes.
3. Repite la prueba desde el Cliente 2.
4. Escribe parte de un mensaje en el Cliente 1 y déjalo sin enviar. Envía otro desde el Cliente 2. El mensaje recibido debe aparecer arriba y el texto en escritura debe conservarse.
5. Pulsa Enter para enviar el texto pendiente. La entrada se borra y queda el mensaje con su hora y emisor.

Puedes comprobar el contenedor y su puerto desde una terminal adicional.

```powershell
docker ps
```

Debe aparecer `chat-servidor` con el puerto `5000` publicado.

## Cierre

Escribe `/salir` en cada cliente y después en el servidor. Luego ejecuta este comando desde `1P/Conjunta1` para retirar el contenedor y la red del proyecto.

```powershell
docker compose down
```

Si cierras primero el servidor, los clientes avisan de la desconexión y debes pulsar Enter para finalizar su entrada.

## Decisiones de implementación

- **TCP y mensajes completos.** Los sockets transportan los mensajes como bytes UTF-8. Se añade un salto de línea a cada envío y se acumulan los datos recibidos hasta reunir una línea completa, porque TCP puede dividir un mensaje o agrupar varios.
- **Hilos.** En el servidor, un hilo acepta conexiones y cada cliente tiene un receptor propio. El hilo principal lee el teclado. En cada cliente, el receptor trabaja mientras el hilo principal permite escribir.
- **Bloqueo y cierre.** Un `Lock` protege las conexiones compartidas y serializa los envíos para evitar que distintos hilos mezclen los mensajes. Un `Event` comunica la orden de cierre a los hilos.
- **Identificación.** El servidor envía el número asignado en la primera línea. El cliente lo reconoce para actualizar su entrada. Los mensajes posteriores conservan la identidad del autor asignada por el servidor.
- **`prompt_toolkit`.** `PromptSession` gestiona la edición del texto. `patch_stdout` coloca los mensajes recibidos encima de la entrada y la redibuja conservando el texto. `erase_when_done=True` borra la entrada al enviarla para que quede el mensaje con hora y emisor.
- **Hora y `TZ`.** El servidor genera una única hora por mensaje con `datetime.now()` y el formato `%H:%M:%S`. Compose selecciona `America/Guayaquil`, correspondiente a Ecuador continental. El paquete `tzdata` instala los datos de zonas horarias que utiliza esa configuración. Así los clientes reciben la misma hora del servidor.
- **Imagen y carpeta montada.** Compose utiliza la imagen existente `python:3.11-alpine` y monta esta carpeta en `/app`. Este esquema permite ejecutar el código con el archivo Compose y prescindir de un Dockerfile propio.
- **Arranque del contenedor.** `apk` instala `tzdata` y `pip` instala las dependencias. `&&` exige que cada paso termine correctamente para continuar. `exec` reemplaza el shell por Python y `-u` evita acumular su salida. Estas instalaciones se ejecutan al arrancar el contenedor.
- **Terminal y puerto.** `stdin_open` mantiene abierta la entrada y `tty` proporciona una terminal para `prompt_toolkit`. El mapeo `5000:5000` conecta el puerto de Windows con el del contenedor.

