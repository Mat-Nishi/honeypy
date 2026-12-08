import asyncio
import contextlib

HOST = "127.0.0.1"
PORT = 2222

SSH_BANNER = b"SSH-2.0-OpenSSH_9.6p1 Ubuntu-3ubuntu13.5\r\n"

HANDSHAKE_TIMEOUT = 10.0

async def main():
    server = await asyncio.start_server(handle_client, HOST, PORT, reuse_address=True, limit=255)
    addrs = ', '.join(str(sock.getsockname()) for sock in server.sockets)
    print(f'Serving on {addrs}')

    async with server:
        await server.serve_forever()

async def handle_client(reader, writer):
    addr = writer.get_extra_info('peername')
    print(f"Connected by: {addr}")
    try:
        try:
            writer.write(SSH_BANNER)
            await writer.drain()
        except ConnectionError:
            print("Failed to write to client")
            return

        try:
            async with asyncio.timeout(HANDSHAKE_TIMEOUT):
                data = await reader.readuntil(b"\n")
                print(repr(data.decode(errors='backslashreplace').rstrip('\r\n')))
        # TODO: fix exception messages to be more informative
        except asyncio.IncompleteReadError:
            print("Client disconnected before finishing message")
        except asyncio.LimitOverrunError:
            print("Message too long or missing line break")
        except TimeoutError:
            print("Client idle for too long")
        except ConnectionResetError:
            print("Connection with client lost")
    finally:
        writer.close()
        with contextlib.suppress(OSError):
            await writer.wait_closed()

try:
    asyncio.run(main())
except KeyboardInterrupt:
    print("\nServer shutdown manually")
    
# TODO: move server logic out of __main__.py
