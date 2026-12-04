import socket
import threading
import unittest

import bot


class RemoteV7ClientProtocolTest(unittest.TestCase):
    def test_tcp_mode_uses_plain_v7_lines(self):
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind(("127.0.0.1", 0))
        server.listen(1)

        received = []

        def accept_once():
            conn, _ = server.accept()
            try:
                data = b""
                while b"\n" not in data:
                    chunk = conn.recv(4096)
                    if not chunk:
                        break
                    data += chunk
                received.append(data.decode("utf-8"))
            finally:
                conn.close()

        thread = threading.Thread(target=accept_once, daemon=True)
        thread.start()

        port = server.getsockname()[1]
        client = bot.RemoteV7Client("127.0.0.1", port, "/", "general", "tester", "secret", protocol="tcp")
        self.assertTrue(client.connect())
        client.disconnect()
        thread.join(2)
        server.close()

        self.assertEqual(len(received), 1)
        self.assertIn("login|tester|secret|\n", received[0])


if __name__ == "__main__":
    unittest.main()
