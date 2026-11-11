# socket proporciona la conexión TCP y threading permite atender tareas simultáneas.
import socket
import threading
from datetime import datetime

# PromptSession mantiene editable la entrada mientras llegan mensajes de otros hilos.
# patch_stdout coloca los print() encima de esa entrada y vuelve a dibujarla.
from prompt_toolkit import PromptSession
from prompt_toolkit.patch_stdout import patch_stdout

# Escucha en todas las interfaces del contenedor para recibir conexiones desde Windows.
HOST = '0.0.0.0'
# Docker publica este puerto y los clientes usan el mismo número para conectarse.
PORT = 5000

# Relaciona cada conexión con su número de cliente.
clientes = {}
# Protege la lista y evita mezclar mensajes enviados por distintos hilos.
bloqueo = threading.Lock()
# Esta señal compartida avisa a los hilos que deben finalizar.
terminado = threading.Event()


def distribuir_mensaje(emisor, texto):
    with bloqueo:
        # El servidor genera una sola hora para mostrarla igual a todos.
        # datetime.now() toma la hora local del proceso. En Docker la define TZ.
        # %H usa 24 horas, %M minutos y %S segundos, sin incluir la fecha.
        hora = datetime.now().strftime('%H:%M:%S')
        mensaje = f'[{hora}] [{emisor}]: {texto}'
        # UTF-8 conserva tildes y ñ. El salto de línea delimita cada mensaje en TCP.
        datos = (mensaje + '\n').encode('utf-8')
        print(mensaje, flush=True)
        # También enviamos al autor para que ambos clientes vean el mismo chat.
        for conexion in clientes:
            try:
                # sendall intenta enviar todos los bytes y genera un error si falla.
                conexion.sendall(datos)
            except OSError:
                # Despierta al receptor, que retirará esta conexión de la lista.
                try:
                    conexion.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass


def atender_cliente(conexion, numero):
    # Cada conexión tiene su propio acumulador y su propio hilo receptor.
    pendientes = b''
    try:
        while not terminado.is_set():
            try:
                datos = conexion.recv(1024)
            except socket.timeout:
                # Vuelve a comprobar la señal de cierre si no llegan datos.
                continue
            if not datos:
                # Un bloque vacío indica que el cliente cerró la conexión.
                break
            pendientes += datos
            # TCP puede entregar mensajes partidos o varios en una lectura.
            while b'\n' in pendientes:
                linea, pendientes = pendientes.split(b'\n', 1)
                texto = linea.decode('utf-8').rstrip('\r')
                distribuir_mensaje(f'CLIENTE {numero}', texto)
    except (OSError, UnicodeError) as error:
        if not terminado.is_set():
            print(f'\nError con Cliente {numero}: {error}', flush=True)
    finally:
        # Retira al cliente aunque la conexión termine por un error de red.
        with bloqueo:
            clientes.pop(conexion, None)
        conexion.close()
        print(f'Cliente {numero} desconectado.', flush=True)


def aceptar_clientes(servidor, receptores):
    # Los números se asignan por orden de conexión durante esta ejecución.
    numero = 0
    while not terminado.is_set():
        try:
            # accept devuelve un socket nuevo para comunicarse con ese cliente.
            conexion, direccion = servidor.accept()
        except socket.timeout:
            continue
        # Una espera limitada permite detectar el cierre y clientes sin respuesta.
        conexion.settimeout(0.5)
        numero += 1
        try:
            with bloqueo:
                hora = datetime.now().strftime('%H:%M:%S')
                # La bienvenida es la primera línea. El cliente extrae su número
                # de ella para mostrar la entrada Cliente 1 > o Cliente 2 >.
                conexion.sendall(
                    f'[{hora}] [SERVIDOR]: Eres CLIENTE {numero}.\n'.encode('utf-8')
                )
                clientes[conexion] = numero
        except OSError:
            conexion.close()
            continue
        print(f'Cliente {numero} conectado desde {direccion}.', flush=True)
        receptor = threading.Thread(
            # daemon evita que este hilo mantenga abierto el proceso por sí solo.
            target=atender_cliente, args=(conexion, numero), daemon=True
        )
        receptores.append(receptor)
        receptor.start()


def main():
    # Al enviar, borra la entrada y deja únicamente el mensaje con hora y emisor.
    sesion = PromptSession(erase_when_done=True)
    # Los mensajes de los hilos aparecen encima del texto que estamos escribiendo.
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as servidor, patch_stdout():
        # AF_INET selecciona IPv4 y SOCK_STREAM selecciona TCP.
        # bind asocia la dirección y el puerto, y listen habilita las conexiones.
        servidor.bind((HOST, PORT))
        servidor.listen()
        # accept espera como máximo medio segundo para poder revisar el cierre.
        servidor.settimeout(0.5)
        print('Servidor listo. Esperando clientes...', flush=True)
        print('Escribe mensajes o /salir para terminar.', flush=True)

        # Este hilo acepta conexiones mientras el principal lee el teclado.
        receptores = []
        aceptador = threading.Thread(
            target=aceptar_clientes, args=(servidor, receptores), daemon=True
        )
        aceptador.start()
        try:
            while not terminado.is_set():
                texto = sesion.prompt('Servidor > ')
                # /salir es un comando local y no se distribuye como mensaje.
                if texto.strip().lower() == '/salir':
                    break
                distribuir_mensaje('SERVIDOR', texto)
        except (EOFError, KeyboardInterrupt):
            # EOF corresponde al fin de entrada y KeyboardInterrupt a Ctrl+C.
            print('\nCerrando servidor...', flush=True)
        finally:
            terminado.set()
            # Espera al aceptador para que no registre clientes durante la limpieza.
            aceptador.join()
            # Cerrar la comunicación desbloquea los receptores de los clientes.
            with bloqueo:
                conexiones = list(clientes)
            for conexion in conexiones:
                try:
                    conexion.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
            for receptor in receptores:
                # Espera a que cada receptor cierre y retire su conexión.
                receptor.join()


# Ejecuta el servidor al abrir este archivo directamente con Python.
if __name__ == '__main__':
    try:
        main()
    except OSError as error:
        print('Error del servidor: ' + str(error))
