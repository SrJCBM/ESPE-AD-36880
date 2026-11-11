import threading
import time

saldo = 100

lock = threading.Lock()

def retirar(nombre):
    global saldo
    print(f"{nombre} consulta el saldo")
    with lock:
        print(f"{nombre} está accediendo al saldo")
        saldo_actual = saldo
        if saldo_actual >= 80:
            saldo = saldo_actual - 80
            print(f"{nombre} ha retirado 80. Nuevo saldo: {saldo}")
        else:
            print(f"{nombre} no tiene suficiente saldo")
        time.sleep(1)  # Simula el tiempo de procesamiento
    print(f"{nombre} ha terminado de retirar. Saldo: {saldo}")

hilo1 = threading.Thread(target=retirar, args=("Tufino",))
hilo2 = threading.Thread(target=retirar, args=("Joffre",))

hilo1.start()
hilo2.start()

hilo1.join()
hilo2.join()

print(f"\nSaldo final: {saldo}")

