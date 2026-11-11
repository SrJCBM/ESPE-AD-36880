import asyncio

from websockets.asyncio.server import serve

async def eco(websocket):
    async for mensaje in websocket:
        print("Recibido: {mensaje}")
        await websocket.send(f"Servidor recibio: {mensaje}")


async def main():
    async with serve(eco, "localhost", 8765) as server:
        print("Servidor iniciado en ws://localhost:8765")
        await server.serve_forever()
        
if __name__ == "__main__":
    asyncio.run(main())