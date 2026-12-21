import argparse
import queue
import socket
import threading

from network import PORT, TIMEOUT, read_messages, send_message


class Server:
    """Passes every player's position and speed on to all the other players."""

    def __init__(self, host="0.0.0.0", port=PORT):
        self.listener = socket.create_server((host, port))
        self.outboxes = {}              # player id -> queue of messages to send
        self.lock = threading.Lock()    # only one thread may touch outboxes at a time
        self.next_id = 1

    def run(self):
        while True:
            sock, address = self.listener.accept()
            player_id = self.next_id
            self.next_id += 1
            threading.Thread(
                target=self.handle_client, args=(sock, address, player_id), daemon=True
            ).start()

    def handle_client(self, sock, address, player_id):
        """Runs in its own thread, so a problem with one player stays with that player."""
        outbox = queue.Queue(maxsize=200)
        sock.settimeout(TIMEOUT)
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        outbox.put({"type": "welcome", "id": player_id})
        with self.lock:
            self.outboxes[player_id] = outbox
        print(f"Player {player_id} joined from {address[0]}", flush=True)
        threading.Thread(target=self.send_loop, args=(sock, outbox), daemon=True).start()

        reason = "left"
        try:
            for message in read_messages(sock):
                self.handle_message(player_id, outbox, message)
        except TimeoutError:
            reason = "timed out"
        except OSError:
            reason = "lost connection"
        finally:
            with self.lock:
                del self.outboxes[player_id]
            self.put(outbox, None)      # tells the send loop to stop
            sock.close()
            self.broadcast(player_id, {"type": "left", "id": player_id})
            print(f"Player {player_id} {reason}", flush=True)

    def handle_message(self, player_id, outbox, message):
        if message.get("type") == "ping":
            self.put(outbox, {"type": "pong", "time": message.get("time")})
        elif message.get("type") == "state":
            try:
                state = {key: float(message[key]) for key in ("x", "z", "heading", "speed")}
            except (KeyError, TypeError, ValueError):
                return                  # incomplete or wrong values, ignore it
            self.broadcast(player_id, {"type": "state", "id": player_id, **state})

    def broadcast(self, sender_id, message):
        """Queue a message for everyone except the player it came from."""
        with self.lock:
            others = [box for player_id, box in self.outboxes.items() if player_id != sender_id]
        for outbox in others:
            self.put(outbox, message)

    def put(self, outbox, message):
        try:
            outbox.put_nowait(message)
        except queue.Full:
            pass                        # that player is too slow, skip this update

    def send_loop(self, sock, outbox):
        """One per player, so a slow connection cannot hold up the others."""
        try:
            while (message := outbox.get()) is not None:
                send_message(sock, message)
        except OSError:
            pass                        # handle_client does the cleaning up


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=PORT)
    args = parser.parse_args()

    server = Server(port=args.port)
    print(f"Server running on port {args.port}, Ctrl+C to stop", flush=True)
    threading.Thread(target=server.run, daemon=True).start()
    try:
        while True:
            threading.Event().wait(1)
    except KeyboardInterrupt:
        print("Server stopped")


if __name__ == "__main__":
    main()
