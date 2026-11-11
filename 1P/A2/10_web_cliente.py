import asyncio

from websockets.asyncio.client import connect

async def test():
    async with connect("ws://localhost:8765") as websocket:
        
        await websocket.send("Hola desde Python!")
        
        respuesta = await websocket.recv()
        print("Respuesta del servidor:", respuesta)
        
if __name__ == "__main__":
    asyncio.run(test())
