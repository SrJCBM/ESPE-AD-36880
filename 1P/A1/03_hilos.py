import threading
import time
def atender_cliente(nombre):
    print(f"Atendiendo al cliente {nombre}")
    time.sleep(2)  # Simula el tiempo de atención al cliente
    print(f"Cliente {nombre} atendido")

    print(f"Cliente {nombre} atendido")

inicio = time.perf_counter()

hilo1 = threading.Thread(target=atender_cliente, args=("Kenned",))
hilo2 = threading.Thread(target=atender_cliente, args=("LauraManBlacio",))
hilo3 = threading.Thread(target=atender_cliente, args=("Ricardo",))

hilo1.start()
hilo2.start()
hilo3.start()

hilo1.join()
hilo2.join()
hilo3.join()

fin = time.perf_counter()
print(f"\nTiempo total de atención: {fin - inicio:.2f} segundos")

