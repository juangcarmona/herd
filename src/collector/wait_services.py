#!/usr/bin/env python3
import os
import time
from urllib.error import URLError
from urllib.request import urlopen

urls = [os.environ["SURICATA_MODEL_HEALTH_URL"], os.environ["SURICATA_HEALTH_URL"]]
deadline = time.monotonic() + 110
for url in urls:
    while True:
        try:
            with urlopen(url, timeout=2) as response:
                if response.status == 200:
                    break
        except (OSError, URLError):
            pass
        if time.monotonic() >= deadline:
            raise SystemExit("A required local service did not become healthy")
        time.sleep(2)
