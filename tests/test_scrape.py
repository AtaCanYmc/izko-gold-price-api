import functools
import threading
import unittest
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from izko_gold_price_api import scrape

FIXTURES = Path(__file__).parent / "fixtures"


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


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
        }
        self.assertEqual({name: prices[name] for name in expected}, expected)

    def test_times_out_when_prices_never_arrive(self):
        payload, status = scrape(url=self.url + "?never", timeout=1000, use_cache=False)
        self.assertEqual((status, payload["code"]), (504, "UPSTREAM_TIMEOUT"))


if __name__ == "__main__":
    unittest.main()
