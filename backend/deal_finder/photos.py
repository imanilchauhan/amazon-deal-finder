"""Look-alike photo check: two listings with different titles but the same product photo (a
colour or pack variant, or a reseller of the same item) count as the same post.

A 64-bit difference hash (dHash) of each product photo is compared with the photos posted in the
last IMAGE_DAYS. Anything that fails (no photo, download error) never blocks a post.
"""
from __future__ import annotations

import io
import logging
from datetime import datetime, timedelta
from typing import Callable

log = logging.getLogger(__name__)

MAX_CHECKS = 40  # photo downloads per run at most, so a run stays quick


def dhash_bytes(data: bytes, size: int = 8) -> str:
    from PIL import Image

    im = Image.open(io.BytesIO(data)).convert("L").resize((size + 1, size), Image.LANCZOS)
    px = list(im.getdata())
    bits = 0
    for row in range(size):
        for col in range(size):
            left, right = px[row * (size + 1) + col], px[row * (size + 1) + col + 1]
            bits = (bits << 1) | (1 if left > right else 0)
    return f"{bits:016x}"


def dhash_url(url: str, timeout: float = 6) -> str:
    import requests

    r = requests.get(url, timeout=timeout, headers={"User-Agent": "Mozilla/5.0 CartCrush"})
    r.raise_for_status()
    return dhash_bytes(r.content)


def distance(a: str, b: str) -> int:
    return bin(int(a, 16) ^ int(b, 16)).count("1")


def photo_url(doc: dict) -> str:
    imgs = doc.get("images")
    if isinstance(imgs, list) and imgs and isinstance(imgs[0], str):
        return imgs[0]
    return str(doc.get("image_url") or "")


class PhotoCheck:
    """`ok(doc)` is False when the product photo looks like one posted recently."""

    def __init__(self, history: list, when: datetime, *, days: int, max_distance: int,
                 fetch: Callable[[str], str] = dhash_url, max_checks: int = MAX_CHECKS):
        cutoff = when - timedelta(days=days)
        self._recent = [(e.asin, e.ihash) for e in history if getattr(e, "ihash", "") and e.at >= cutoff]
        self._max = max_distance
        self._fetch = fetch
        self._left = max_checks
        self._cache: dict[str, str] = {}

    def hash_of(self, doc: dict) -> str:
        asin = doc.get("asin", "")
        if asin in self._cache:
            return self._cache[asin]
        url = photo_url(doc)
        h = ""
        if url and self._left > 0:
            self._left -= 1
            try:
                h = self._fetch(url)
            except Exception as exc:  # noqa: BLE001 - a missing photo never blocks a post
                log.info("photo hash failed for %s: %s", asin, exc)
        self._cache[asin] = h
        return h

    def remember(self, doc: dict) -> None:
        h = self.hash_of(doc)
        if h:
            self._recent.append((doc.get("asin", ""), h))

    def ok(self, doc: dict) -> bool:
        if not self._recent:
            return True
        h = self.hash_of(doc)
        if not h:
            return True
        asin = doc.get("asin", "")
        for other, oh in self._recent:
            if other != asin and distance(h, oh) <= self._max:
                log.info("skipping %s: photo looks like %s, posted recently", asin, other)
                return False
        return True
