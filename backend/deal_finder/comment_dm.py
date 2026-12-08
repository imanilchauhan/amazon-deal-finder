"""Comment LINK, get the product link by DM (Instagram and Facebook, through Zernio).

Each pass, for every post that has gone live in the last LOOKBACK_DAYS, we add a Zernio
"comment automation" to that post: anyone who comments LINK gets a DM with a "Buy on Amazon"
button for that exact product, and a public reply under their comment ("Link sent, check your
DMs"). Rules older than KEEP_DAYS are removed. Zernio bills only DMs actually sent
(2,000 a month free), and replies or received comments are free.

    python -m deal_finder.comment_dm      # one sync pass (also runs after every post_queue pass)
"""
from __future__ import annotations

import logging
import os
import random
from datetime import datetime, timedelta, timezone

from .captions import short_title

log = logging.getLogger(__name__)

API = "https://zernio.com/api/v1"
PLATFORMS = ("instagram", "facebook")
KEYWORDS = ["LINK", "Link", "link", "LINKS", "Links", "links"]
LOOKBACK_DAYS = 3      # posts this recent get a rule (older ones already have theirs)
KEEP_DAYS = 14         # rules are removed after this, so the account doesn't pile them up
NAME_PREFIX = "CartCrush DM "
REPLIES = [
    "Link sent 📩 Check your DMs!",
    "Sent! 📩 The link is in your DMs",
    "Done ✅ Check your DMs for the link",
    "Check your DMs 📩 the link is waiting for you!",
]
DM_TEXT = (
    "Here's the deal you asked for 👇\n{title}\n\n"
    "Tap the button to open it on Amazon. Prices change fast, so check the price before you buy.\n\n"
    "#ad As an Amazon Associate we earn from qualifying purchases."
)


def zernio_id(post_id: str) -> str:
    """Our stored post ids look like "zernio:<id>" (or a bare id from the reel poster)."""
    s = str(post_id or "")
    if ":" in s:
        name, _, rest = s.partition(":")
        return rest if name == "zernio" else ""
    return s


class ZernioApi:
    def __init__(self, key: str, session=None, timeout: int = 30):
        import requests

        self._key = key
        self._http = session or requests.Session()
        self._timeout = timeout

    def _req(self, method: str, path: str, json=None):
        r = self._http.request(method, API + path, json=json, timeout=self._timeout,
                               headers={"Authorization": f"Bearer {self._key}"})
        return r.status_code, (r.json() if r.content and r.headers.get("content-type", "").startswith("application/json") else {})

    def published(self, post_id: str, platform: str) -> tuple[str, str, str] | None:
        """(platformPostId, accountId, profileId) once the post is live on `platform`, else None."""
        code, data = self._req("GET", f"/posts/{post_id}")
        if code != 200:
            return None
        for p in (data.get("post") or data).get("platforms", []):
            acc = p.get("accountId") or {}
            if p.get("platform") == platform and p.get("status") == "published" and p.get("platformPostId"):
                return p["platformPostId"], acc.get("_id", ""), acc.get("profileId", "")
        return None

    def create_rule(self, body: dict) -> tuple[int, dict]:
        return self._req("POST", "/comment-automations", json=body)

    def rules(self) -> list[dict]:
        code, data = self._req("GET", "/comment-automations")
        return data.get("automations", []) if code == 200 else []

    def delete_rule(self, rule_id: str) -> bool:
        code, _ = self._req("DELETE", f"/comment-automations/{rule_id}")
        return code in (200, 204)


def rule_body(doc: dict, platform_post_id: str, account_id: str, profile_id: str, rng=random) -> dict:
    title = short_title(doc.get("title", ""), max_chars=90)
    return {
        "profileId": profile_id,
        "accountId": account_id,
        "name": f"{NAME_PREFIX}{doc.get('asin', '')}",
        "platformPostId": platform_post_id,
        "keywords": KEYWORDS,
        "matchMode": "word",
        "dmMessage": DM_TEXT.format(title=title),
        "buttons": [{"type": "url", "title": "Buy on Amazon", "url": doc.get("url", "")}],
        "commentReply": rng.choice(REPLIES),
    }


def sync(store, api, now: datetime, *, platforms=PLATFORMS) -> dict:
    """Add a rule to every live post that doesn't have one; remove old rules. Never raises."""
    out = {"added": 0, "waiting": 0, "removed": 0, "errors": 0}
    for platform in platforms:
        try:
            docs = store.recent_posted(platform, now - timedelta(days=LOOKBACK_DAYS))
        except Exception as exc:  # noqa: BLE001
            log.warning("comment DM: posts not loaded for %s: %s", platform, exc)
            out["errors"] += 1
            continue
        for doc in docs:
            stamp = (doc.get("posted") or {}).get(platform) or {}
            pid = zernio_id(stamp.get("id"))
            due = stamp.get("due") or stamp.get("at")
            if not pid or stamp.get("dm_rule_for") == pid or (due and due > now) or not doc.get("url"):
                continue
            try:
                live = api.published(pid, platform)
                if live is None:
                    out["waiting"] += 1
                    continue
                code, data = api.create_rule(rule_body(doc, *live))
                if code in (200, 201) or code == 409:  # 409: this post already has a rule
                    rule = (data.get("automation") or data).get("_id") or (data.get("automation") or data).get("id") or "exists"
                    store.mark_dm_rule(doc["asin"], platform, pid, str(rule))
                    out["added"] += code != 409
                else:
                    log.warning("comment DM rule not created for %s on %s: HTTP %s %s", doc.get("asin"), platform,
                                code, str(data)[:160])
                    out["errors"] += 1
            except Exception as exc:  # noqa: BLE001 - one post failing must not stop the rest
                log.warning("comment DM failed for %s on %s: %s", doc.get("asin"), platform, exc)
                out["errors"] += 1
    try:
        cutoff = now - timedelta(days=KEEP_DAYS)
        for r in api.rules():
            created = str(r.get("createdAt") or "")
            if not str(r.get("name", "")).startswith(NAME_PREFIX) or not created:
                continue
            when = datetime.fromisoformat(created.replace("Z", "+00:00"))
            if when < cutoff and api.delete_rule(r.get("_id") or r.get("id")):
                out["removed"] += 1
    except Exception as exc:  # noqa: BLE001
        log.warning("comment DM cleanup failed: %s", exc)
    log.info("comment DM: %s", out)
    return out


def enabled() -> bool:
    return os.environ.get("COMMENT_DM", "true").strip().lower() not in {"0", "false", "no", "off"}


def main() -> int:
    logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO"),
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    key, project = os.environ.get("ZERNIO_API_KEY", ""), os.environ.get("FIREBASE_PROJECT_ID", "")
    if not (key and project and enabled()):
        log.info("comment DM off (needs ZERNIO_API_KEY and FIREBASE_PROJECT_ID)")
        return 0
    from .store import DealStore, init_firestore

    sync(DealStore(init_firestore(None, project)), ZernioApi(key), datetime.now(timezone.utc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
