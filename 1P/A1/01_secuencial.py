import time

def atender_cliente(nombre):
    print(f"Atendiendo al cliente {nombre}")
    time.sleep(2)  # Simula el tiempo de atención al cliente
    print(f"Cliente {nombre} atendido")

inicio = time.perf_counter()
atender_cliente("Juan")
atender_cliente("María")
atender_cliente("Pedro")

fin = time.perf_counter()
print(f"\nTiempo total de atención: {fin - inicio:.2f} segundos")
