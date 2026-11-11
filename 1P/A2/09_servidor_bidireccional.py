# socket permite comunicar los programas mediante una conexión de red.
import socket
# threading permite recibir mensajes mientras el usuario escribe otros.
import threading

# Dirección y puerto donde escucha el servidor.
# 127.0.0.1 se refiere a esta misma computadora.
HOST = '127.0.0.1'
# Ambos programas deben usar el mismo puerto para conectarse.
PORT = 5000


def recibir_mensajes(conexion, terminado):
    # Este hilo escucha mientras el hilo principal permite escribir.
    # Guarda bytes recibidos hasta reunir mensajes completos.
    pendientes = b''
    try:
        # El evento compartido indica cuándo deben terminar los dos hilos.
        while not terminado.is_set():
            try:
                # Recibe hasta 1024 bytes; espera si todavía no llegan datos.
                datos = conexion.recv(1024)
            # Si vence la espera, vuelve al ciclo para comprobar el evento.
            except socket.timeout:
                continue
            # Recibir bytes vacíos significa que el cliente cerró la conexión.
            if not datos:
                break
            # TCP puede entregar un mensaje en partes o varios juntos.
            pendientes += datos
            # Procesa solamente mensajes completos, separados por un salto de línea.
            while b'\n' in pendientes:
                # Extrae un mensaje y conserva el resto para la siguiente lectura.
                mensaje, pendientes = pendientes.split(b'\n', 1)
                # Convierte los bytes a texto y lo muestra de inmediato con flush=True.
                print('\nCliente: ' + mensaje.decode('utf-8').rstrip('\r'), flush=True)
    # Controla errores de red o datos que no se puedan interpretar como UTF-8.
    except (OSError, UnicodeError) as error:
        if not terminado.is_set():
            print('\nError al recibir: ' + str(error), flush=True)
    finally:
        if not terminado.is_set():
            print('\nCliente desconectado. Pulsa Enter para cerrar.', flush=True)
        # Activa la señal para que los ciclos de ambos hilos terminen.
        terminado.set()


def main():
    # Crea un socket IPv4 y TCP. El bloque with lo cierra al terminar.
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as servidor:
        # Configura la opción de reutilización de la dirección del socket.
        servidor.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        # Asocia el servidor con la dirección IP y el puerto indicados.
        servidor.bind((HOST, PORT))
        # Empieza a escuchar; admite una conexión pendiente en la cola.
        servidor.listen(1)

        print('=== SERVIDOR DE CHAT BIDIRECCIONAL ===')
        print('Esperando cliente...', flush=True)
        # Espera un cliente y devuelve su socket de comunicación y su dirección.
        conexion, direccion = servidor.accept()

        # Este socket permite hablar con el cliente; servidor sigue siendo el de escucha.
        with conexion:
            # Limita la espera de las operaciones del socket a medio segundo.
            conexion.settimeout(0.5)
            print('Cliente conectado:', direccion)
            print('Escribe /salir para terminar.')

            # Crea una señal compartida: inicialmente el chat sigue activo.
            terminado = threading.Event()
            # Prepara el hilo que ejecutará recibir_mensajes con el socket y el evento.
            receptor = threading.Thread(
                # daemon=True evita que este hilo mantenga el programa abierto por sí solo.
                target=recibir_mensajes, args=(conexion, terminado), daemon=True
            )
            # Arranca el receptor en paralelo; el hilo principal continúa con input().
            receptor.start()

            try:
                # El evento compartido indica cuándo deben terminar los dos hilos.
                while not terminado.is_set():
                    # El hilo principal espera el teclado; el receptor continúa escuchando.
                    mensaje = input('Servidor: ')
                    # Termina si el otro lado se desconectó o si se escribe /salir.
                    if terminado.is_set() or mensaje.strip().lower() == '/salir':
                        break
                    # El salto de línea separa los mensajes dentro de la conexión TCP.
                    # UTF-8 admite tildes y ñ; sendall envía todos los bytes o genera un error.
                    conexion.sendall((mensaje + '\n').encode('utf-8'))
            # Permite cerrar al terminar la entrada o al pulsar Ctrl+C.
            except (EOFError, KeyboardInterrupt):
                print('\nCerrando chat...')
            finally:
                # Activa la señal para que los ciclos de ambos hilos terminen.
                terminado.set()
                try:
                    # Avisa al otro lado que la conexión terminó.
                    conexion.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
                # Espera a que el receptor termine antes de salir del bloque with.
                receptor.join()


# Ejecuta main() solo al abrir este archivo como programa.
if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('\nServidor cerrado.')
    except OSError as error:
        print('Error de conexión: ' + str(error))
