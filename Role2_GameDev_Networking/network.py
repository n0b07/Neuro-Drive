import json
import queue
import socket
import threading
import time

PORT = 5555
TIMEOUT = 5.0           # seconds of silence before a connection counts as dead
PING_INTERVAL = 1.0     # seconds between round-trip time checks
MAX_BUFFER = 65536      # bytes without a newline before we give up on the sender


def send_message(sock, message):
    """Send one dictionary as a line of JSON."""
    sock.sendall((json.dumps(message) + "\n").encode())


def read_messages(sock):
    """Yield each message as it arrives, until the connection closes.

    TCP is a stream of bytes, so one recv() can return half a message or
    several at once. Bytes are kept in a buffer and cut at every newline.
    """
    buffer = b""
    while True:
        data = sock.recv(4096)
        if not data:            # empty means the other side closed the connection
            return
        buffer += data
        while b"\n" in buffer:
            line, buffer = buffer.split(b"\n", 1)
            try:
                message = json.loads(line)
            except ValueError:
                continue        # not valid JSON, skip this line
            if isinstance(message, dict):
                yield message
        if len(buffer) > MAX_BUFFER:
            return


class NetworkClient:
    """Talks to the server from background threads, so the game never waits.

    The game only touches two queues: send() puts a message in the outbox and
    get_messages() empties the inbox. Neither of them blocks.
    """

    def __init__(self, host, port=PORT):
        self.host = host
        self.port = port
        self.status = "connecting"
        self.rtts = []          # every measured round-trip time, in milliseconds
        self.inbox = queue.Queue()
        self.outbox = queue.Queue(maxsize=100)
        threading.Thread(target=self._receive_loop, daemon=True).start()

    def send(self, message):
        if self.status != "connected":
            return
        try:
            self.outbox.put_nowait(message)
        except queue.Full:
            pass                # drop it, a newer position follows shortly

    def get_messages(self):
        messages = []
        while True:
            try:
                messages.append(self.inbox.get_nowait())
            except queue.Empty:
                return messages

    def _receive_loop(self):
        """Thread 1: connect, then wait for messages from the server."""
        try:
            with socket.create_connection((self.host, self.port), TIMEOUT) as sock:
                # Send small messages at once instead of collecting them first.
                sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                self.status = "connected"
                threading.Thread(target=self._send_loop, args=(sock,), daemon=True).start()
                for message in read_messages(sock):
                    if message.get("type") == "pong":
                        self.rtts.append((time.perf_counter() - message["time"]) * 1000)
                    else:
                        self.inbox.put(message)
        except OSError:
            pass                # refused, reset or timed out
        self.status = "offline"

    def _send_loop(self, sock):
        """Thread 2: send whatever is in the outbox, plus a ping every second."""
        next_ping = 0.0
        try:
            while self.status == "connected":
                if time.perf_counter() >= next_ping:
                    send_message(sock, {"type": "ping", "time": time.perf_counter()})
                    next_ping = time.perf_counter() + PING_INTERVAL
                try:
                    send_message(sock, self.outbox.get(timeout=0.1))
                except queue.Empty:
                    pass
        except OSError:
            pass                # the receive loop notices the same problem
