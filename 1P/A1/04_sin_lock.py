import threading
import time

saldo = 100

def retirar_dinero(nombre):
    global saldo
    print(f"{nombre} consulta el saldo")
    saldo_actual = saldo
    time.sleep(1)  # Simula el tiempo de procesamiento
    nuevo_saldo = saldo_actual - 80
    saldo = nuevo_saldo
    print(f"{nombre} ha retirado 80. Nuevo saldo: {saldo}")

hilo1 = threading.Thread(target=retirar_dinero, args=("Tufino",))
hilo2 = threading.Thread(target=retirar_dinero, args=("Joffre",))

hilo1.start()
hilo2.start()

hilo1.join()
hilo2.join()

print(f"\nSaldo final: {saldo}")
