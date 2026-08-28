import asyncio
import websockets

async def test():
    uri = "wss://grained-drizzly-zara.ngrok-free.dev/ws"
    try:
        print(f"Connecting to {uri}...")
        async with websockets.connect(uri, extra_headers={"ngrok-skip-browser-warning": "1"}) as websocket:
            print("Connected!")
    except Exception as e:
        print(f"Failed: {e}")

asyncio.run(test())
