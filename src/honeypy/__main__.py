import asyncio
from .server import start

try:
    asyncio.run(start())
except KeyboardInterrupt:
    print("\nServer shutdown manually")
    
