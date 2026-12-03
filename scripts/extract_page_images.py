"""List image URLs and nearby alt text on a public page for manual photo review."""
import re
import sys
from html import unescape
from urllib.parse import urljoin

import requests

for page in sys.argv[1:]:
    try:
        response = requests.get(page, timeout=20, headers={"User-Agent": "Mozilla/5.0"})
        response.raise_for_status()
        response.encoding = response.apparent_encoding
        html = response.text
        print(f"\nPAGE {page} ({len(html)} chars)")
        seen = set()
        for match in re.finditer(r'<img\b[^>]*>', html, re.I):
            tag = match.group()
            url_match = re.search(r'(?:src|data-src)=["\']([^"\']+)', tag, re.I)
            if not url_match:
                continue
            url = urljoin(page, unescape(url_match.group(1)))
            if url in seen:
                continue
            seen.add(url)
            alt_match = re.search(r'alt=["\']([^"\']*)', tag, re.I)
            print(url, '|', unescape(alt_match.group(1)) if alt_match else '')
    except Exception as error:
        print(f"ERROR {page}: {error}")
