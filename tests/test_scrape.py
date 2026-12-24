import functools
import os
import subprocess
import threading
import unittest
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

from izko_gold_price_api import app, load_config, scrape

FIXTURES = Path(__file__).parent / "fixtures"


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def descendants():
    """Return the PIDs of every process started, directly or not, by this one."""
    ps = subprocess.run(["ps", "-A", "-o", "pid=,ppid="], capture_output=True, text=True, check=True)
    children = {}
    for line in ps.stdout.splitlines():
        pid, ppid = map(int, line.split())
        children.setdefault(ppid, []).append(pid)
    found, queue = set(), [os.getpid()]
    while queue:
        for pid in children.get(queue.pop(), []):
            found.add(pid)
            queue.append(pid)
    return found


class ScrapeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        handler = functools.partial(QuietHandler, directory=str(FIXTURES))
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}/guncel-kur.html"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def test_reads_cash_prices_once_the_page_fills_them_in(self):
        payload, status = scrape(url=self.url, use_cache=False)
        self.assertEqual(status, 200, payload)
        prices = payload["priceList"]
        expected = {
            "22Ayar": 5890.0,
            "18Ayar": 5650.0,
            "14Ayar": 5400.0,
            "Cumhuriyet": 41600.0,
            "Ceyrek": 10250.0,
            "Yarim": 20500.0,
            "Ziynet": 41000.0,
            "PaketliHas": 6207.43,
            "Tarih": "3:03:37",
            # No longer published by IZKO; the keys stay for existing clients.
            "GramAltin": None,
            "Dolar": None,
            "Euro": None,
        }
        self.assertEqual(prices, expected)

    def test_times_out_when_prices_never_arrive(self):
        payload, status = scrape(url=self.url + "?never", timeout=1000, use_cache=False)
        self.assertEqual((status, payload["code"]), (504, "UPSTREAM_TIMEOUT"))

    def test_requests_on_separate_threads_leave_no_browser_running(self):
        cfg = load_config()
        cfg["url"].update(izko=self.url, cache_ttl=0)
        statuses = []

        def request():
            statuses.append(app.test_client().get("/izko/bundle").status_code)

        with mock.patch("izko_gold_price_api.app.load_config", return_value=cfg):
            for _ in range(3):
                thread = threading.Thread(target=request)
                thread.start()
                thread.join()

        self.assertEqual(statuses, [200, 200, 200])
        # The only child left may be the ps call that takes this listing.
        self.assertLessEqual(len(descendants()), 1)


if __name__ == "__main__":
    unittest.main()
