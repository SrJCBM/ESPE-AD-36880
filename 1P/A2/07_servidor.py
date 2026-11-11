import socket 

#Define la dirección IP del servidor
HOST = '127.0.0.1'
#Define el puerto donde escucha el servidor
PORT = 5000

servidor = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

servidor.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

servidor.bind((HOST, PORT))

servidor.listen(1)

print("===SERVIDOR DE CHAT===")
print("Esperando cliente...\n")

conexion, direccion = servidor.accept()

print("Cliente conectado: ", direccion)

canal = conexion.makefile('rwb')

try:
    while True:
        datos = canal.readline()
        if not datos:
            print("Cliente desconectado.")
            break
        
        mensaje = datos.decode('utf-8').rstrip("\r\n")
        
        print("Cliente: ", mensaje)
        
        respuesta = input("Servidor: ")
        
        canal.write(respuesta.encode('utf-8') + b"\n")
        canal.flush()
        
finally:
    canal.close()
    conexion.close()
    servidor.close()