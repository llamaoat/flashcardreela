#!/usr/bin/env python3
"""Makes web-demo/videos.json: the YouTube Shorts that the home-screen app plays between cards.

    YOUTUBE_API_KEY=... python3 tools/fetch-videos.py [web-demo/videos.json]
    python3 tools/fetch-videos.py --check-filters      # the filters on made-up videos, no key needed

It runs every day in the Pages workflow (.github/workflows/pages.yml), with the key in the repo's
YOUTUBE_API_KEY secret (docs/VIDEOS.md). Students' phones never call YouTube's API: they download this
list from Reelcards' own site, and only after the student turns videos on do they load the videos, in
YouTube's privacy-enhanced player.

What gets in: a search for each topic in tools/video-topics.txt, with SafeSearch on strict, for the UK, in
English, short and embeddable. Then each video is checked: public, playable on other sites, not age-restricted,
not made for kids (those are for under-13s), not live, not blocked in the UK, 3 minutes at most, nothing from
the topics file's blocklist in its title, and no more than 3 from one channel. Only the video ids are kept,
with the date: the list is remade every day, as YouTube's rules don't let API data be kept for more than 30
days, and the app ignores a list older than that.

Without a key, or if YouTube says no, the old list stays as it is and the site still builds.
"""
import datetime, json, os, pathlib, re, sys, urllib.error, urllib.parse, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
TOPICS = ROOT / "tools" / "video-topics.txt"
API = "https://www.googleapis.com/youtube/v3/"
YT_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")
MAX_SECONDS, PER_CHANNEL, MAX_VIDEOS, AT_LEAST = 180, 3, 300, 10


def note(msg, level="notice"):
    """A line for the log; in GitHub Actions it's also shown on the run's page."""
    print(("::%s::" % level if os.environ.get("GITHUB_ACTIONS") else "") + msg)


def read_topics(path=TOPICS):
    topics, blocked = [], []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        (blocked if line.startswith("-") else topics).append(line.lstrip("-").strip().lower() if line.startswith("-") else line)
    return topics, blocked


def call(endpoint, params, key):
    url = API + endpoint + "?" + urllib.parse.urlencode(params)
    headers = {"Accept": "application/json", "User-Agent": "reelcards-video-list"}
    if key:
        headers["X-Goog-Api-Key"] = key  # in the header, so it never shows in a logged address
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
        return json.load(r)


def seconds(iso):
    """ISO 8601 duration (PT1M5S) -> seconds; None if it isn't one."""
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    if not m or not any(m.groups()):
        return None
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return ((d * 24 + h) * 60 + mi) * 60 + s


def why_not(v, blocked):
    """Why a video (an item from videos.list) can't go in, or None if it can."""
    vid = v.get("id", "")
    sn, cd, st = v.get("snippet", {}), v.get("contentDetails", {}), v.get("status", {})
    if not YT_ID.match(vid):
        return "odd id"
    if st.get("privacyStatus") != "public" or st.get("uploadStatus", "processed") != "processed":
        return "not public"
    if st.get("embeddable") is not True:
        return "can't be played on other sites"
    if st.get("madeForKids") or st.get("selfDeclaredMadeForKids"):
        return "made for kids"
    if cd.get("contentRating", {}).get("ytRating") == "ytAgeRestricted":
        return "age-restricted"
    if sn.get("liveBroadcastContent", "none") != "none":
        return "live"
    rr = cd.get("regionRestriction", {})
    if "GB" in rr.get("blocked", []) or ("allowed" in rr and "GB" not in rr["allowed"]):
        return "blocked in the UK"
    secs = seconds(cd.get("duration"))
    if secs is None or secs > MAX_SECONDS or secs < 3:
        return "too long or too short"
    title = (sn.get("title") or "").lower()
    if any(w in title for w in blocked):
        return "blocked word in the title"
    return None


def pick(per_topic, details, blocked):
    """per_topic: [[ids from topic 1], [ids from topic 2], ...]; details: id -> videos.list item.
    Takes the topics in turn so the list mixes them, keeps the ones that pass, at most PER_CHANNEL a channel."""
    out, seen, channels, dropped = [], set(), {}, {}
    queues = [list(q) for q in per_topic]
    while any(queues) and len(out) < MAX_VIDEOS:
        for q in queues:
            if not q:
                continue
            vid = q.pop(0)
            if vid in seen:
                continue
            seen.add(vid)
            v = details.get(vid)
            reason = "gone" if v is None else why_not(v, blocked)
            ch = v and v.get("snippet", {}).get("channelId", "")
            if reason is None and channels.get(ch, 0) >= PER_CHANNEL:
                reason = "enough from that channel"
            if reason:
                dropped[reason] = dropped.get(reason, 0) + 1
                continue
            channels[ch] = channels.get(ch, 0) + 1
            out.append(vid)
            if len(out) >= MAX_VIDEOS:
                break
    return out, dropped


def fetch(key):
    topics, blocked = read_topics()
    year_ago = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=365)).strftime("%Y-%m-%dT%H:%M:%SZ")
    per_topic = []
    for t in topics:
        r = call("search", {"part": "id", "type": "video", "q": t + " #shorts", "maxResults": 50, "safeSearch": "strict",
                            "regionCode": "GB", "relevanceLanguage": "en", "videoDuration": "short", "videoEmbeddable": "true",
                            "videoSyndicated": "true", "order": "viewCount", "publishedAfter": year_ago}, key)
        ids = [i.get("id", {}).get("videoId", "") for i in r.get("items", [])]
        per_topic.append([i for i in ids if YT_ID.match(i)])
    every = sorted({i for q in per_topic for i in q})
    details = {}
    for n in range(0, len(every), 50):
        r = call("videos", {"part": "snippet,contentDetails,status", "id": ",".join(every[n:n + 50]), "maxResults": 50}, key)
        for v in r.get("items", []):
            details[v.get("id")] = v
    out, dropped = pick(per_topic, details, blocked)
    note("%d topics, %d videos found, %d kept. Left out: %s. About %d of the day's 10,000 units used."
         % (len(topics), len(every), len(out), ", ".join("%s %d" % kv for kv in sorted(dropped.items())) or "none",
            100 * len(topics) + -(-len(every) // 50)))
    return out


def check_filters():
    """The filters on made-up videos: run with --check-filters. No key, no network."""
    ok = lambda i, **kw: {"id": i, "snippet": dict({"title": "Nice skills", "channelId": "c1", "liveBroadcastContent": "none"}, **kw.get("sn", {})),
                          "contentDetails": dict({"duration": "PT45S"}, **kw.get("cd", {})),
                          "status": dict({"privacyStatus": "public", "uploadStatus": "processed", "embeddable": True, "madeForKids": False}, **kw.get("st", {}))}
    blocked = ["prank", "18+"]
    cases = [
        (ok("aaaaaaaaaaa"), None),
        (ok("bad id!"), "odd id"),
        (ok("bbbbbbbbbbb", st={"privacyStatus": "unlisted"}), "not public"),
        (ok("ccccccccccc", st={"embeddable": False}), "can't be played on other sites"),
        (ok("ddddddddddd", st={"madeForKids": True}), "made for kids"),
        (ok("eeeeeeeeeee", cd={"contentRating": {"ytRating": "ytAgeRestricted"}}), "age-restricted"),
        (ok("fffffffffff", sn={"liveBroadcastContent": "live"}), "live"),
        (ok("ggggggggggg", cd={"regionRestriction": {"blocked": ["GB"]}}), "blocked in the UK"),
        (ok("hhhhhhhhhhh", cd={"regionRestriction": {"allowed": ["US"]}}), "blocked in the UK"),
        (ok("iiiiiiiiiii", cd={"duration": "PT3M1S"}), "too long or too short"),
        (ok("jjjjjjjjjjj", cd={"duration": "PT3M"}), None),
        (ok("kkkkkkkkkkk", sn={"title": "Epic PRANK on my mum"}), "blocked word in the title"),
        (ok("lllllllllll", sn={"title": "Only 18+ can watch"}), "blocked word in the title"),
    ]
    bad = 0
    for v, want in cases:
        got = why_not(v, blocked)
        if got != want:
            bad += 1
            print("FAIL", v["id"], "got", got, "wanted", want)
    # three a channel, topics taken in turn, repeats dropped
    det = {i: ok(i, sn={"channelId": "same" if i[0] in "mn" else "other" + i}) for i in
           ["mmmmmmmmmm" + c for c in "abcde"] + ["nnnnnnnnnna", "ooooooooooa", "ppppppppppa"]}
    out, dropped = pick([["mmmmmmmmmma", "mmmmmmmmmmb", "mmmmmmmmmmc", "mmmmmmmmmmd"], ["ooooooooooa", "mmmmmmmmmma", "ppppppppppa"]], det, blocked)
    want = ["mmmmmmmmmma", "ooooooooooa", "mmmmmmmmmmb", "mmmmmmmmmmc", "ppppppppppa"]
    if out != want or dropped.get("enough from that channel") != 1:
        bad += 1
        print("FAIL pick", out, dropped)
    topics, blk = read_topics()
    if not topics or "prank" not in blk or any(t.startswith("-") for t in topics):
        bad += 1
        print("FAIL topics file", topics[:3], blk[:3])
    for iso, s in [("PT59S", 59), ("PT1M", 60), ("PT1H2M3S", 3723), ("P1DT1S", 86401), ("", None), ("PT", None)]:
        if seconds(iso) != s:
            bad += 1
            print("FAIL seconds", iso, seconds(iso))
    print("filters:", "all fine" if not bad else "%d failed" % bad)
    return 1 if bad else 0


def main():
    if "--check-filters" in sys.argv:
        return check_filters()
    out_path = pathlib.Path(next((a for a in sys.argv[1:] if not a.startswith("-")), ROOT / "web-demo" / "videos.json"))
    key = os.environ.get("YOUTUBE_API_KEY", "").strip()
    if not key and not os.environ.get("REELCARDS_KEY_FROM_PROXY"):
        note("No YOUTUBE_API_KEY, so the video list is left as it is (docs/VIDEOS.md says how to add one).")
        return 0
    try:
        ids = fetch(key)
    except urllib.error.HTTPError as e:
        try:
            msg = json.load(e).get("error", {}).get("message", "")
        except Exception:
            msg = ""
        note("YouTube said no (%d%s), so the video list is left as it is." % (e.code, ": " + msg if msg else ""), "warning")
        return 0
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        note("Couldn't reach YouTube (%s), so the video list is left as it is." % e, "warning")
        return 0
    if len(ids) < AT_LEAST:
        note("Only %d videos passed, so the video list is left as it is." % len(ids), "warning")
        return 0
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    out_path.write_text(json.dumps({"updated": stamp, "source": "YouTube", "videos": ids}, separators=(",", ":")) + "\n", encoding="utf-8")
    note("Wrote %s: %d videos." % (out_path, len(ids)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
