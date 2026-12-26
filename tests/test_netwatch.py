import os
import socket
import tempfile
import unittest

from netwatch import checks
from netwatch.store import Store


class CheckTests(unittest.TestCase):
    def test_parse_ping(self):
        self.assertEqual(checks.parse_ping("Reply from 8.8.8.8: bytes=32 time=14ms TTL=117"), 14)
        self.assertEqual(checks.parse_ping("Reply from 10.0.0.1: bytes=32 time<1ms TTL=64"), 1)
        self.assertEqual(checks.parse_ping("64 bytes from x: icmp_seq=1 ttl=117 time=12.3 ms"), 12.3)
        self.assertIsNone(checks.parse_ping("Reply from 10.0.0.2: Destination host unreachable."))

    def test_tcp_open_and_closed(self):
        with socket.create_server(("127.0.0.1", 0)) as s:
            port = s.getsockname()[1]
            self.assertTrue(checks.tcp("127.0.0.1", port)[0])
        self.assertFalse(checks.tcp("127.0.0.1", port)[0])


class StoreTests(unittest.TestCase):
    def test_status_and_loss(self):
        with tempfile.TemporaryDirectory() as folder:
            store = Store(os.path.join(folder, "t.db"))
            store.add("a", True, 10, "", ts=1)
            self.assertEqual(store.summary("a")["status"], "UP")
            store.add("a", False, None, "x", ts=2)
            self.assertEqual(store.summary("a")["status"], "WARNING")
            store.add("a", False, None, "x", ts=3)
            store.add("a", False, None, "x", ts=4)
            summary = store.summary("a")
            self.assertEqual((summary["status"], summary["loss_pct"]), ("DOWN", 75.0))


if __name__ == "__main__":
    unittest.main()
