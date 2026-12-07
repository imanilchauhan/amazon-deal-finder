import io
from datetime import datetime, timedelta, timezone

from PIL import Image, ImageDraw

from deal_finder.photos import PhotoCheck, dhash_bytes, distance
from deal_finder.picker import LogEntry

WHEN = datetime(2026, 12, 7, 10, tzinfo=timezone.utc)


def png(color, shape="rect"):
    im = Image.new("RGB", (200, 200), "white")
    dr = ImageDraw.Draw(im)
    if shape == "rect":
        dr.rectangle([40, 30, 160, 170], fill=color)
    else:
        dr.ellipse([20, 60, 180, 140], fill=color)
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()


def test_same_photo_in_another_shade_is_close_and_a_different_one_is_far():
    a, b, c = dhash_bytes(png("navy")), dhash_bytes(png("black")), dhash_bytes(png("navy", "oval"))
    assert distance(a, b) <= 6 < distance(a, c)


def test_lookalike_photo_is_skipped_and_failures_never_block():
    hashes = {"u1": dhash_bytes(png("navy")), "u2": dhash_bytes(png("black")), "u3": dhash_bytes(png("navy", "oval"))}

    def fetch(url):
        if url == "bad":
            raise OSError("404")
        return hashes[url]

    old = LogEntry(asin="A", at=WHEN - timedelta(days=3), brand="", family="", department="", category="",
                   ihash=hashes["u1"])
    expired = LogEntry(asin="Z", at=WHEN - timedelta(days=20), brand="", family="", department="", category="",
                       ihash=hashes["u3"])
    pc = PhotoCheck([old, expired], WHEN, days=14, max_distance=6, fetch=fetch)
    assert not pc.ok({"asin": "B", "image_url": "u2"})
    assert pc.ok({"asin": "C", "image_url": "u3"})       # different photo; the match is too old
    assert pc.ok({"asin": "D", "image_url": "bad"})
    assert pc.ok({"asin": "A", "image_url": "u1"})       # its own earlier post is the queue's business


def test_a_run_skips_lookalike_photos_and_records_each_post():
    from deal_finder.post_queue import run_once
    from tests.conftest import make_deal
    from tests.test_post_queue import MORNING, Poster, Store, doc

    a = doc(make_deal("B0AAAAAAA1", title="Lamp Shade One"))
    b = doc(make_deal("B0AAAAAAA2", title="Wall Clock Two"))
    a["department"], a["category"] = "home-kitchen", "lighting"
    b["department"], b["category"] = "home-kitchen", "decor"
    same = dhash_bytes(png("navy"))

    class Recording(Store):
        def __init__(self, docs):
            super().__init__(docs)
            self.history = []

        def record_post(self, d, platform, slot, post_id):
            self.history.append((d["asin"], platform))

    store = Recording([a, b])
    x = Poster("x")
    slots = [MORNING + timedelta(hours=1), MORNING + timedelta(hours=2)]
    res = run_once(store, {"x": x}, MORNING, slots=slots,
                   photo_check=lambda h, w: PhotoCheck(h, w, days=14, max_distance=6, fetch=lambda u: same))
    assert len(x.sent) == 1 and len(res.skipped_slots) == 1   # second product has the same photo
    assert store.history == [(x.sent[0][0], "x")]
