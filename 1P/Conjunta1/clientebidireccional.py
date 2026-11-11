# re reconoce el formato de la bienvenida y extrae el número del cliente.
import re
# socket permite comunicar los programas mediante una conexión de red.
import socket
# threading permite recibir mensajes mientras el usuario escribe otros.
import threading

# PromptSession permite editar la entrada mientras llegan mensajes de otros hilos.
# patch_stdout imprime esos mensajes encima y conserva el texto que se está escribiendo.
from prompt_toolkit import PromptSession
from prompt_toolkit.patch_stdout import patch_stdout

# Dirección y puerto del servidor.
# 127.0.0.1 se refiere a esta misma computadora, donde Docker publica el puerto.
HOST = '127.0.0.1'
# Ambos programas deben usar el mismo puerto para conectarse.
PORT = 5000


def recibir_mensajes(cliente, terminado, sesion):
    # Este hilo escucha mientras el hilo principal permite escribir.
    # Guarda bytes recibidos hasta reunir mensajes completos.
    pendientes = b''
    # La primera línea del servidor informa el número asignado a esta conexión.
    primera_linea = True
    try:
        # El evento compartido indica cuándo deben terminar los dos hilos.
        while not terminado.is_set():
            try:
                # Recibe hasta 1024 bytes; espera si todavía no llegan datos.
                datos = cliente.recv(1024)
            # Si vence la espera, vuelve al ciclo para comprobar el evento.
            except socket.timeout:
                continue
            # Recibir bytes vacíos significa que el servidor cerró la conexión.
            if not datos:
                break
            # TCP puede entregar un mensaje en partes o varios juntos.
            pendientes += datos
            # Procesa solamente mensajes completos, separados por un salto de línea.
            while b'\n' in pendientes:
                # Extrae un mensaje y conserva el resto para la siguiente lectura.
                mensaje, pendientes = pendientes.split(b'\n', 1)
                texto = mensaje.decode('utf-8').rstrip('\r')
                if primera_linea:
                    # fullmatch exige el formato completo de la bienvenida.
                    # (\d+) captura el número y group(1) lo recupera como texto.
                    asignacion = re.fullmatch(
                        r'\[\d{2}:\d{2}:\d{2}\] \[SERVIDOR\]: Eres CLIENTE (\d+)\.',
                        texto,
                    )
                    if asignacion:
                        sesion.message = f'Cliente {asignacion.group(1)} > '
                        # Redibuja la etiqueta sin perder lo que se está escribiendo.
                        sesion.app.invalidate()
                    # Solo la primera línea asigna la identidad de esta conexión.
                    primera_linea = False
                # Muestra el mensaje de inmediato con flush=True.
                # El servidor ya incluye la etiqueta del participante que escribió.
                print(texto, flush=True)
    # Controla errores de red o datos que no se puedan interpretar como UTF-8.
    except (OSError, UnicodeError) as error:
        if not terminado.is_set():
            print('\nError al recibir: ' + str(error), flush=True)
    finally:
        if not terminado.is_set():
            print('\nServidor desconectado. Pulsa Enter para cerrar.', flush=True)
        # Activa la señal para que los ciclos de ambos hilos terminen.
        terminado.set()


def main():
    # Al enviar, borra la entrada y deja únicamente el mensaje recibido del servidor.
    # Conectando es la etiqueta inicial, hasta que llegue el número asignado.
    sesion = PromptSession('Conectando > ', erase_when_done=True)
    # AF_INET selecciona IPv4 y SOCK_STREAM selecciona TCP.
    # El bloque with cierra el socket al terminar.
    # Conserva la entrada escrita cuando el hilo receptor muestra un mensaje.
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as cliente, patch_stdout():
        # Inicia la conexión con el servidor, que debe estar ejecutándose.
        cliente.connect((HOST, PORT))
        # Limita la espera de las operaciones del socket a medio segundo.
        cliente.settimeout(0.5)
        print('=== CLIENTE DE CHAT BIDIRECCIONAL ===')
        print('Conectado al servidor. Escribe /salir para terminar.')

        # Crea una señal compartida: inicialmente el chat sigue activo.
        terminado = threading.Event()
        # Prepara el hilo que ejecutará recibir_mensajes con el socket y el evento.
        receptor = threading.Thread(
            # daemon=True evita que este hilo mantenga el programa abierto por sí solo.
            target=recibir_mensajes, args=(cliente, terminado, sesion), daemon=True
        )
        # Arranca el receptor en paralelo; el hilo principal permite escribir.
        receptor.start()

        try:
            # El evento compartido indica cuándo deben terminar los dos hilos.
            while not terminado.is_set():
                # El hilo principal espera el teclado; el receptor continúa escuchando.
                mensaje = sesion.prompt()
                # Termina si el otro lado se desconectó o si se escribe /salir.
                if terminado.is_set() or mensaje.strip().lower() == '/salir':
                    break
                # El salto de línea separa los mensajes dentro de la conexión TCP.
                # UTF-8 admite tildes y ñ; sendall envía todos los bytes o genera un error.
                cliente.sendall((mensaje + '\n').encode('utf-8'))
        # Permite cerrar al terminar la entrada o al pulsar Ctrl+C.
        except (EOFError, KeyboardInterrupt):
            print('\nCerrando chat...')
        finally:
            # Activa la señal para que los ciclos de ambos hilos terminen.
            terminado.set()
            try:
                # Avisa al otro lado que la conexión terminó.
                cliente.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            # Espera a que el receptor termine antes de salir del bloque with.
            receptor.join()


# Ejecuta main() solo al abrir este archivo como programa.
if __name__ == '__main__':
    try:
        main()
    except OSError as error:
        print('Error de conexión: ' + str(error))
