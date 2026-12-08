from datetime import datetime, timedelta, timezone

from deal_finder.comment_dm import NAME_PREFIX, rule_body, sync, zernio_id

NOW = datetime(2026, 12, 8, 18, 0, tzinfo=timezone.utc)


class Store:
    def __init__(self, docs):
        self.docs, self.marked = docs, []

    def recent_posted(self, platform, since):
        return [d for d in self.docs if (d.get("posted") or {}).get(platform)]

    def mark_dm_rule(self, asin, platform, post_id, rule_id):
        self.marked.append((asin, platform, post_id, rule_id))


class Api:
    def __init__(self, live=True, rules=()):
        self.live, self.created, self.deleted, self._rules = live, [], [], list(rules)

    def published(self, post_id, platform):
        return ("1789", "acc1", "prof1") if self.live else None

    def create_rule(self, body):
        self.created.append(body)
        return 200, {"automation": {"_id": "rule1"}}

    def rules(self):
        return self._rules

    def delete_rule(self, rid):
        self.deleted.append(rid)
        return True


def doc(asin="B0AAAAAAA1", due=NOW - timedelta(minutes=30), pid="zernio:abc123", **extra):
    stamp = {"at": NOW - timedelta(hours=5), "due": due, "id": pid, **extra}
    return {"asin": asin, "title": "Zurity Hoodie for Women Printed Winter Hoodie", "url": "https://amazon.in/dp/X?tag=t",
            "posted": {"instagram": stamp}}


def test_live_post_gets_a_rule_with_its_own_amazon_link():
    store, api = Store([doc()]), Api()
    out = sync(store, api, NOW, platforms=("instagram",))
    body = api.created[0]
    assert out["added"] == 1 and store.marked == [("B0AAAAAAA1", "instagram", "abc123", "rule1")]
    assert body["platformPostId"] == "1789" and body["accountId"] == "acc1" and body["profileId"] == "prof1"
    assert body["buttons"][0]["url"] == "https://amazon.in/dp/X?tag=t"
    assert "#ad" in body["dmMessage"] and "LINK" in body["keywords"] and "link" in body["keywords"]
    assert "DM" in body["commentReply"]


def test_posts_not_live_yet_or_already_done_are_skipped():
    later = doc(due=NOW + timedelta(hours=2))
    done = doc(asin="B0AAAAAAA2", dm_rule_for="abc123")
    store, api = Store([later, done]), Api()
    sync(store, api, NOW, platforms=("instagram",))
    assert api.created == []
    out = sync(Store([doc()]), Api(live=False), NOW, platforms=("instagram",))
    assert out["waiting"] == 1


def test_old_rules_are_removed_and_ids_are_parsed():
    old = {"_id": "r1", "name": NAME_PREFIX + "B01", "createdAt": (NOW - timedelta(days=20)).isoformat()}
    new = {"_id": "r2", "name": NAME_PREFIX + "B02", "createdAt": (NOW - timedelta(days=2)).isoformat()}
    mine_not = {"_id": "r3", "name": "Manual rule", "createdAt": (NOW - timedelta(days=40)).isoformat()}
    api = Api(rules=[old, new, mine_not])
    assert sync(Store([]), api, NOW)["removed"] == 1 and api.deleted == ["r1"]
    assert zernio_id("zernio:abc") == "abc" and zernio_id("buffer:abc") == "" and zernio_id("abc") == "abc"
    assert rule_body({"asin": "B1", "title": "x", "url": "u"}, "p", "a", "f")["name"] == NAME_PREFIX + "B1"
