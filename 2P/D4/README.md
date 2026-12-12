# D4 · Autenticación y roles en un portal de pedidos

El portal retoma el caso de pedidos de [D2](../D2). Los datos son de demostración. Keycloak autentica al usuario y asigna sus roles. La aplicación Python, hecha con Flask, verifica la identidad con Authlib y aplica los permisos en el servidor. Gunicorn sirve el portal y Docker Compose levanta el portal y Keycloak.

```mermaid
flowchart LR
    N[Navegador] -->|Portal localhost:8094| P[Flask]
    N -->|Inicio y cierre localhost:8184| K[Keycloak]
    P -->|Canje del código y claves públicas| K
```

## Configurar y levantar con Docker

1. Instala Docker con contenedores Linux y Docker Compose v2. En Windows o macOS, abre Docker Desktop. La primera ejecución necesita Internet para descargar las imágenes y dependencias.
2. Clona el repositorio o entra en `2P/D4` si ya tienes una copia.

   ```bash
   git clone https://github.com/SrJCBM/ESPE-AD-36880.git
   cd ESPE-AD-36880/2P/D4
   ```

3. Construye la imagen y espera a que el portal pueda comunicarse con Keycloak.

   ```bash
   docker compose up -d --build --wait --wait-timeout 240
   docker compose ps
   ```

4. Abre [el portal](http://localhost:8094) y selecciona **Iniciar sesión con Keycloak**. Usa `localhost` en el navegador. Los puertos 8094 y 8184 deben estar libres, ya que las URL de retorno registradas en Keycloak utilizan esos puertos.

Compose importa automáticamente [la configuración del dominio de identidad](keycloak/pedidos-realm.json). El archivo crea el `realm` **pedidos**, el cliente OIDC **portal-pedidos**, sus roles y las dos cuentas de prueba. Todo se ejecuta en local. El entorno usa HTTP en loopback, la base embebida de Keycloak en modo de desarrollo y credenciales públicas de demostración.

| Usuario | Contraseña de demostración | Permisos |
| --- | --- | --- |
| `lector` | `Lector-D4-Local!` | Consultar pedidos. |
| `supervisor` | `Supervisor-D4-Local!` | Consultar pedidos y abrir el reporte de supervisión. |

## Probar el inicio de sesión, los permisos y la salida

1. Abre [/pedidos](http://localhost:8094/pedidos) en una ventana privada. El navegador te lleva al formulario de Keycloak. Inicia sesión como `lector` y comprueba que aparece el listado de pedidos.
2. Con esa misma sesión, abre directamente [/supervision](http://localhost:8094/supervision). El servidor devuelve **HTTP 403**.
3. Selecciona **Cerrar sesión** en el portal y confirma en Keycloak. Debe aparecer **Sesión cerrada**. Si vuelves a abrir [/pedidos](http://localhost:8094/pedidos), Keycloak vuelve a pedir credenciales.
4. Inicia sesión como `supervisor`. Abre **Supervisión**. La página muestra cuántos pedidos existen y lista los pendientes.

El inicio usa el flujo de código de autorización de OpenID Connect con PKCE (S256). Authlib valida el estado de la solicitud y el ID token con la firma de Keycloak, el emisor, la audiencia y el nonce. Keycloak incluye los roles en `portal_roles`. Flask conserva el usuario y su rol en una cookie de sesión firmada con una vigencia de 15 minutos. El portal borra la sesión local al enviar el formulario de salida y solicita a Keycloak que cierre su sesión tras la confirmación del usuario.

## Capturas de la ejecución local

**Inicio de sesión.** Formulario del dominio de identidad de Keycloak.

![Formulario de inicio de sesión de Keycloak](docs/capturas/01-keycloak.png)

**Rol lector.** Listado disponible para la cuenta autenticada.

![Listado de pedidos con el rol lector](docs/capturas/02-pedidos-lector.png)

**Permiso insuficiente.** Respuesta HTTP 403 al intentar acceder al reporte con el rol lector.

![Acceso denegado para el rol lector](docs/capturas/03-acceso-denegado.png)

**Rol supervisor.** Reporte que muestra dos pedidos pendientes.

![Reporte de supervisión con el rol supervisor](docs/capturas/04-supervision.png)

**Cierre de sesión.** Pantalla de retorno después de confirmar el cierre en Keycloak.

![Pantalla de sesión cerrada](docs/capturas/05-sesion-cerrada.png)

## Detener y consultar registros

```bash
docker compose down
```

El entorno de demostración vuelve a importar las cuentas iniciales al recrear los contenedores. Si el arranque se detiene, revisa el estado y el registro de los dos servicios.

```bash
docker compose ps -a
docker compose logs --tail 80 portal keycloak
```

Documentación de referencia para la integración. [Keycloak y OpenID Connect](https://www.keycloak.org/securing-apps/oidc-layers) · [Cliente OAuth de Authlib para Flask](https://docs.authlib.org/en/latest/oauth2/client/web/flask.html).
