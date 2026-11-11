import socket

#Define la dirección IP del servidor
HOST = '127.0.0.1'
#Define el puerto donde escucha el servidor
PORT = 5000

cliente = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

cliente.connect((HOST, PORT))

print("===CLIENTE DE CHAT===")
print("Conectado al servidor.")

canal = cliente.makefile('rwb')

try:
    while True:
        mensaje = input("Cliente: ")
        canal.write((mensaje + "\n").encode('utf-8'))
        canal.flush()
        datos = canal.readline()
        if not datos:
            print("Servidor desconectado.")
            break
        
        respuesta=datos.decode('utf-8').rstrip("\r\n")
        
        print("Servidor: ", respuesta)

finally:
    canal.close()
    cliente.close()