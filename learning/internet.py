import re
from html.parser import HTMLParser
from urllib.request import Request, urlopen
from urllib.parse import urlparse

ESP = "https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/"

SOURCES = {
    "ESP32-S3 Heap Memory": ESP + "api-reference/system/mem_alloc.html",
    "ESP32-S3 External PSRAM": ESP + "api-guides/external-ram.html",
    "ESP32-S3 I2C": ESP + "api-reference/peripherals/i2c.html",
    "ESP32-S3 SPI": ESP + "api-reference/peripherals/spi_master.html",
    "ESP32-S3 UART": ESP + "api-reference/peripherals/uart.html",
    "ESP32-S3 Watchdog Timers": ESP + "api-reference/system/wdts.html",
    "ESP32-S3 FreeRTOS": ESP + "api-reference/system/freertos_idf.html",
    "ESP32-S3 Heap Debugging": ESP + "api-reference/system/heap_debug.html",
    "Python Memory Diagnostics": "https://docs.python.org/3/library/tracemalloc.html",
    "Python Unit Testing": "https://docs.python.org/3/library/unittest.html",
    "Python SQLite": "https://docs.python.org/3/library/sqlite3.html",
    "Linux Memory Management": "https://docs.kernel.org/admin-guide/mm/index.html",
}

ALLOWED = {
    "docs.espressif.com",
    "docs.python.org",
    "docs.kernel.org",
}

class TextParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "nav"):
            self.skip += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style", "nav"):
            self.skip = max(0, self.skip - 1)

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)

def fetch(url):
    if urlparse(url).hostname not in ALLOWED:
        raise ValueError("Source not approved")

    request = Request(
        url,
        headers={"User-Agent": "LucyAI Educational Research"}
    )

    with urlopen(request, timeout=30) as response:
        if urlparse(response.geturl()).hostname not in ALLOWED:
            raise ValueError("Unexpected redirect")

        raw = response.read(1500000)

    parser = TextParser()
    parser.feed(raw.decode("utf-8", errors="replace"))

    text = re.sub(r"\s+", " ", " ".join(parser.parts)).strip()

    if len(text) < 300:
        raise RuntimeError("Insufficient educational material")

    return text[:12000], url

if __name__ == "__main__":
    text, source = fetch(SOURCES["ESP32-S3 Heap Memory"])
    print("Source:", source)
    print("Characters retrieved:", len(text))
    print(text[:1500])
