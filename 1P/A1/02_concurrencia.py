import asyncio
import time

async def atender_cliente(nombre):
    print(f"Atendiendo al cliente {nombre}")
    await asyncio.sleep(2)  # Simula el tiempo de atención al cliente
    print(f"Cliente {nombre} atendido")

async def main():
    inicio = time.perf_counter()
    await asyncio.gather(
        atender_cliente("Juan"),
        atender_cliente("María"),
        atender_cliente("Pedro")
    )
    fin = time.perf_counter()
    print(f"\nTiempo total de atención: {fin - inicio:.2f} segundos")

asyncio.run(main())
