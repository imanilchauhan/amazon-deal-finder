"""Add or remove a promo code on a product, so its posts say "Use code X".

  python -m deal_finder.promo B0HRK7NGPV WINTER15 "15% off on jackets" --until 2026-12-25
  python -m deal_finder.promo B0HRK7NGPV --clear

The code shows in posts until the end of the --until day (IST). Codes come from Amazon or the
brand (e.g. the Promo Codes page in Associates Central); never make one up.
"""
from __future__ import annotations

import argparse
import re
import sys
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))
CODE_RE = re.compile(r"^[A-Z0-9][A-Z0-9_-]{2,29}$")
ASIN_RE = re.compile(r"^[A-Z0-9]{10}$")


def promo_fields(code: str, text: str, until: str | None) -> dict:
    """The Firestore fields for a promo code; raises ValueError on bad input."""
    code = code.strip().upper()
    if not CODE_RE.match(code):
        raise ValueError(f"not a valid promo code: {code!r}")
    if len(text) > 100:
        raise ValueError("promo text is limited to 100 characters")
    fields = {"promo_code": code, "promo_text": text.strip(), "promo_until": None}
    if until:
        day = datetime.strptime(until, "%Y-%m-%d").replace(tzinfo=IST)
        fields["promo_until"] = (day + timedelta(days=1)).astimezone(timezone.utc)
    return fields


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("asin")
    p.add_argument("code", nargs="?")
    p.add_argument("text", nargs="?", default="")
    p.add_argument("--until", help="last day the code works, YYYY-MM-DD (IST)")
    p.add_argument("--clear", action="store_true", help="remove the promo code")
    a = p.parse_args(argv)
    asin = a.asin.strip().upper()
    if not ASIN_RE.match(asin):
        p.error("ASIN must be 10 letters/digits")
    if not a.clear and not a.code:
        p.error("give a code, or --clear")
    import os

    from .store import init_firestore

    db = init_firestore(None, os.environ.get("FIREBASE_PROJECT_ID", "deal-finder-d7a62"))
    ref = db.collection("deals").document(asin)
    if not ref.get().exists:
        print(f"{asin} is not in the catalogue yet; add it first (ASINS={asin} python -m deal_finder)")
        return 1
    try:
        fields = {"promo_code": "", "promo_text": "", "promo_until": None} if a.clear else promo_fields(a.code, a.text, a.until)
    except ValueError as exc:
        p.error(str(exc))
    ref.set(fields, merge=True)
    print(f"{asin}: " + ("promo code removed" if a.clear else f"code {fields['promo_code']} set"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
