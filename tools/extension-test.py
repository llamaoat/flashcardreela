#!/usr/bin/env python3
"""Tests the browser extension in a real Chromium, on stand-in pages that behave like each site's feed.

    python3 tools/build-extension.py
    python3 tools/extension-test.py

It loads extension/ unpacked, answers requests for tiktok.com, instagram.com, youtube.com and x.com itself (so
the content script runs as it would on the real sites, with nothing fetched from the internet), and drives the
popup and the feeds. The phone tests run the same extension in a Chromium the size of an iPhone, with touch
(Chrome's own touch input, so the pages get real touches): the closest this machine gets to Safari on a phone. It
isn't Safari: nothing here runs WebKit. The stand-ins copy how the extension tells one video from the next (the page address on
YouTube Shorts and Instagram Reels, a new <video> element on TikTok and X). They also behave badly on purpose, the
ways a real site might: they listen for swipes, scrolls and keys on the whole window before anything else does, a
phone one keeps its own banner in the browser's top layer, and one TikTok-style feed throws its video players away
and makes new ones as you scroll. They don't prove it works on the live sites, which change their pages and which
this machine can't reach.

Needs Python 3 with Playwright (pip install playwright). Set CHROMIUM=/path/to/chrome if Playwright's own browser
isn't installed. Exits 1 if anything fails.
"""
import json, os, pathlib, shutil, sys, tempfile, time
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
EXT = os.environ.get("EXTENSION_DIR") or str(ROOT / "extension")  # EXTENSION_DIR: try another copy of the extension
results = []

def check(name, ok, detail=""):
    results.append(bool(ok))
    print(("  PASS  " if ok else "  FAIL  ") + name + (("   [" + str(detail) + "]") if detail and not ok else ""))

# ---------------------------------------------------------------- stand-in pages
SHORTS = """<!doctype html><html><head><meta name="viewport" content="width=device-width, initial-scale=1"></head><body style="margin:0;background:#111;color:#fff;font:14px system-ui">
<video id="v" width="360" height="640" src="/clip.wav" loop playsinline style="display:block;margin:10px auto;background:#222"></video><p id="t" style="text-align:center"></p>
%(banner)s
<script>
// one player for every video, as on YouTube's phone site; a tap on it plays or pauses
const V = document.getElementById("v"); V.addEventListener("click", () => { if (V.paused) V.play(); else V.pause(); });
const IDS = "abcdefghijklmnop".split(""), PREFIX = "%(prefix)s", SUFFIX = "%(suffix)s";
const idx = () => { const m = location.pathname.match(/\\/(?:shorts|reels?)\\/([^\\/]+)/); return m ? IDS.indexOf(m[1]) : 0; };
if (!/\\/(?:shorts|reels?)\\/[^\\/]+/.test(location.pathname)) history.replaceState({}, "", PREFIX + IDS[0] + SUFFIX); // like the real feeds: /shorts goes to its first video
function go(d){ const i = Math.max(0, Math.min(IDS.length - 1, idx() + d)); history.pushState({}, "", PREFIX + IDS[i] + SUFFIX); show(); }
function show(){ document.getElementById("t").textContent = "Short " + IDS[idx()]; }
// a greedy site: it listens on the whole window, before anything else would (capture), for keys, scrolls and swipes
addEventListener("keydown", e => { if (e.key === "ArrowDown") go(1); else if (e.key === "ArrowUp") go(-1); }, true);
addEventListener("wheel", e => { if (e.defaultPrevented) return; if (e.deltaY > 30) go(1); else if (e.deltaY < -30) go(-1); }, {passive:true, capture:true});
let ty = null; // a finger, as on a phone: swipe up for the next video, down for the one before
addEventListener("touchstart", e => { ty = e.touches[0].clientY; }, {passive:true, capture:true});
addEventListener("touchend", e => { if (ty == null) return; const dy = e.changedTouches[0].clientY - ty; ty = null; if (dy < -50) go(1); else if (dy > 50) go(-1); }, {passive:true, capture:true});
show();
</script></body></html>"""

TIKTOK = """<!doctype html><html><head><meta name="viewport" content="width=device-width, initial-scale=1"></head><body style="margin:0;background:#111;color:#fff;font:14px system-ui">
<div id="feed" style="height:100vh;overflow-y:scroll;scroll-snap-type:y mandatory">
""" + "".join('<section style="height:100vh;scroll-snap-align:start;display:flex;align-items:center;justify-content:center"><video width="360" height="640" muted style="background:#222"></video></section>' for _ in range(14)) + """
</div></body></html>"""

# a feed that keeps a player only for the video on screen: each one is thrown away as you scroll off it and a new one
# made when you come back (some sites do this to save memory), so "back" can't be told from the player alone
TIKTOK_RECYCLE = TIKTOK.replace("</div></body>", """</div><script>
const feed = document.getElementById("feed"), secs = [...feed.children];
secs.forEach(s => s.innerHTML = "");
function player(){ const v = document.createElement("video"); v.width = 360; v.height = 640; v.muted = true; v.style.background = "#222"; return v; }
function settle(){ const i = Math.round(feed.scrollTop / innerHeight);
  secs.forEach((s, j) => { const v = s.querySelector("video"); if (j !== i && v) v.remove(); if (j === i && !v) s.appendChild(player()); }); }
feed.addEventListener("scroll", () => { clearTimeout(window.__t); window.__t = setTimeout(settle, 60); }, {passive:true});
settle();
</script></body>""")

# a phone site's own banner ("Open in the app"), kept in the browser's top layer, above anything with a z-index
BANNER = """<div id="banner" popover="manual" style="position:fixed;inset:0 0 auto 0;margin:0;width:100%;height:80px;border:0;padding:0 16px;box-sizing:border-box;background:#e0245e;color:#fff;font:600 15px system-ui;display:flex;align-items:center">Open in the app</div>
<script>const B = document.getElementById("banner"); if (B.showPopover) B.showPopover();</script>"""

PAGES = {
    "youtube": ("https://www.youtube.com/**", "https://www.youtube.com/shorts/a", SHORTS % {"prefix": "/shorts/", "suffix": "", "banner": ""}),
    "instagram": ("https://www.instagram.com/**", "https://www.instagram.com/reels/a/", SHORTS % {"prefix": "/reels/", "suffix": "/", "banner": ""}),
    "tiktok": ("https://www.tiktok.com/**", "https://www.tiktok.com/", TIKTOK),
    "tiktok-recycled": ("https://m.tiktok.com/**", "https://m.tiktok.com/", TIKTOK_RECYCLE),
    "youtube-phone": ("https://m.youtube.com/**", "https://m.youtube.com/shorts/a", SHORTS % {"prefix": "/shorts/", "suffix": "", "banner": BANNER}),
}

def wav(secs=4, rate=8000):
    """A few seconds of a quiet tone: the stand-in players play it, so there's real sound to stop and start."""
    import io, math, wave
    buf = io.BytesIO(); w = wave.open(buf, "wb"); w.setnchannels(1); w.setsampwidth(1); w.setframerate(rate)
    w.writeframes(bytes(128 + int(12 * math.sin(2 * math.pi * 440 * i / rate)) for i in range(secs * rate))); w.close()
    return buf.getvalue()
CLIP = wav()

def serve(route, request, html):
    if request.url.endswith(".wav"): route.fulfill(body=CLIP, content_type="audio/wav")
    else: route.fulfill(body=html, content_type="text/html")
IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1"

# ---------------------------------------------------------------- helpers
def launch(p, phone=False):
    profile = tempfile.mkdtemp(prefix="reelcards-ext-")
    exe = {"executable_path": os.environ["CHROMIUM"]} if os.environ.get("CHROMIUM") else {}
    size = dict(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, device_scale_factor=3, user_agent=IPHONE) if phone else dict(viewport={"width": 1000, "height": 800})
    ctx = p.chromium.launch_persistent_context(profile, headless=False, **size, **exe,
        args=["--headless=new", "--no-sandbox", "--disable-extensions-except=" + EXT, "--load-extension=" + EXT])
    for site, (pattern, _, html) in PAGES.items():
        ctx.route(pattern, lambda route, request, html=html: serve(route, request, html))
    for _ in range(40):
        if ctx.service_workers: break
        time.sleep(.25)
    sw = ctx.service_workers[0]
    if not phone: no_welcome(ctx, sw)
    return ctx, sw, sw.url.split("/")[2], profile

def no_welcome(ctx, sw):
    """Closes the welcome page the install opens (it sets Reelcards up by itself) and goes back to a new install."""
    wait_for(lambda: any(pg.url.endswith("/welcome.html") for pg in ctx.pages), 6, ctx.pages[0])
    for pg in list(ctx.pages):
        if pg.url.endswith("/welcome.html"): pg.close()
    time.sleep(.6); reset(sw)

def storage(sw):
    """The extension's saved state, as the content scripts and the popup see it."""
    return sw.evaluate("() => new Promise(ok => chrome.storage.local.get('reelcards', r => ok(r.reelcards || null)))")

def open_popup(ctx, ext_id):
    page = ctx.new_page(); page.goto("chrome-extension://%s/popup.html#tab" % ext_id); page.wait_for_selector("#stats b")
    return page

def open_site(ctx, site):
    page = ctx.new_page(); page.goto(PAGES[site][1]); page.wait_for_timeout(900)
    return page

def move(page, site, steps, back=False):
    """One step along the feed, the way a person does it: the arrow key on Shorts and Reels, a scroll on TikTok."""
    for _ in range(abs(steps)):
        if site.startswith("tiktok"):
            page.evaluate("(d) => { const f = document.getElementById('feed'); f.scrollTo({top: Math.round(f.scrollTop / innerHeight + d) * innerHeight}); }", -1 if back else 1)
        else:
            page.keyboard.press("ArrowUp" if back else "ArrowDown")
        page.wait_for_timeout(1100)  # the the card has landed by then

def overlay(page):
    return page.locator("#reelcards-overlay")

def card_up(page):
    return overlay(page).count() > 0

def where(page, site):
    """Which video the stand-in feed is showing."""
    if site.startswith("tiktok"): return page.evaluate("() => Math.round(document.getElementById('feed').scrollTop / innerHeight)")
    return page.inner_text("#t")

def dismiss(page, site):
    """Moves on from a card the way a person does: scroll on."""
    page.mouse.move(500, 400); page.mouse.wheel(0, 120); page.wait_for_timeout(500)

def set_intensity(popup, value):
    popup.select_option("#intensity", value); popup.wait_for_timeout(300)

def reset(sw):
    """Back to a new install: nothing saved."""
    sw.evaluate("() => new Promise(ok => chrome.storage.local.clear(ok))")

def tab_message(sw, message):
    """Sends a message to the content script in whichever tab has one, as the popup does, and returns its answer."""
    return sw.evaluate("""(msg) => new Promise(done => {
        chrome.tabs.query({}, tabs => {
            let left = tabs.length, answer = null;
            if (!left) { done(null); return; }
            tabs.forEach(t => chrome.tabs.sendMessage(t.id, msg, r => {
                void chrome.runtime.lastError;
                if (r && !answer) answer = r;
                if (--left === 0) done(answer);
            }));
        });
    })""", message)

def ready(ctx, sw, ext_id, intensity="demo"):
    """Cards in the extension (Get started, as a student does it) and the given how-often. Leaves the popup open."""
    popup = open_popup(ctx, ext_id)
    if popup.is_visible("#go"): popup.click("#go"); popup.wait_for_timeout(800)
    set_intensity(popup, intensity)
    return popup

def graded(sw):
    """How many cards have been graded so far (the engine's log keeps the last 40 lines)."""
    st = storage(sw)
    return sum(1 for line in st["engine"]["log"] if line.startswith("Graded")) if st else 0

def wait_for(ok, secs, page):
    """Polls ok() for up to secs seconds, waiting on page (Playwright only hears from the browser while it waits)."""
    end = time.time() + secs
    while time.time() < end:
        if ok(): return True
        page.wait_for_timeout(200)
    return ok()

def swipe(page, cdp, dy, x=195, y=None, ms=160, moves=8):
    """A finger dragged dy pixels up (negative) or down the screen, through Chrome's own touch input."""
    y = y if y is not None else (620 if dy < 0 else 220)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y}]})
    for i in range(1, moves + 1):
        page.wait_for_timeout(ms / moves)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x, "y": y + dy * i / moves}]})
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})

def note(page):
    n = overlay(page).locator(".note")
    return n.inner_text() if n.count() and n.is_visible() else ""

# ---------------------------------------------------------------- tests
def basics(ctx, sw, ext_id):
    print("The popup and the first card")
    popup = open_popup(ctx, ext_id)
    check("a new install has no cards and the popup says so", "No cards yet" in popup.inner_text("#mine"))
    popup.check('input[data-deck="GCSE Biology"]'); popup.wait_for_timeout(400)
    set_intensity(popup, "demo")
    st = storage(sw)
    check("ticking a deck saves its cards", st and len(st["engine"]["cards"]) > 10, st and len(st["engine"]["cards"]))
    check("Demo is saved as how often", st and st["engine"]["settings"]["intensity"] == "demo")
    for site in ("youtube", "instagram", "tiktok"):
        page = open_site(ctx, site)
        shown = False
        for _ in range(6):
            move(page, site, 1)
            if card_up(page): shown = True; break
        check("a card slips in between videos on a %s-style feed" % site, shown)
        if shown:
            check("  the card is drawn in a shadow root over the page", page.locator("#reelcards-overlay .card").count() == 1)
            spot = where(page, site)
            dismiss(page, site)
            check("  scrolling on dismisses it", not card_up(page))
            check("  and the site never saw that scroll: the video under it stays put", where(page, site) == spot, (spot, where(page, site)))
        page.close()
    popup.close()

def get_started(ctx, sw, ext_id):
    print("Get started and Switch off")
    popup = open_popup(ctx, ext_id)
    check("the popup offers Get started on a new install", popup.is_visible("#go"))
    popup.click("#go"); popup.wait_for_timeout(800)
    st = storage(sw)
    decks = sorted({c["deck"] for c in st["engine"]["cards"]}) if st else []
    check("Get started adds GCSE Biology and Chemistry", decks == ["GCSE Biology", "GCSE Chemistry"], decks)
    check("  \"Normal\" cards, no exam date", st and st["engine"]["settings"]["intensity"] == "normal" and not st["engine"]["settings"]["examDate"])
    check("  and it's marked as set up", st and st["meta"]["onboarded"] is True)
    check("the Get started box goes away once there are cards", not popup.is_visible("#go"))
    check("the popup says what to do next, where you can see it", popup.is_visible("#goMsg") and "first video brings a card" in popup.inner_text("#goMsg"), popup.inner_text("#goMsg"))
    popup.click("#off"); popup.wait_for_timeout(500)
    st = storage(sw)
    check("Switch off saves that cards are off", st and st["meta"]["off"] is True)
    check("  the popup says so and offers Switch on", "is off" in popup.inner_text("#state") and popup.inner_text("#off") == "Switch on")
    set_intensity(popup, "demo")
    page = open_site(ctx, "youtube")
    move(page, "youtube", 6)
    check("no card appears while it's switched off", not card_up(page))
    # the popup's test card still works when it's off
    r = tab_message(sw, {"type": "testCard"})
    page.wait_for_timeout(500)
    check("a test card can still be shown while it's off", r and r.get("ok") and card_up(page), r)
    dismiss(page, "youtube"); page.close()
    popup.click("#off"); popup.wait_for_timeout(500)
    check("Switch on turns cards back on", storage(sw)["meta"]["off"] is False)
    page = open_site(ctx, "youtube"); shown = False
    for _ in range(6):
        move(page, "youtube", 1)
        if card_up(page): shown = True; break
    check("and cards slip in again", shown)
    page.close()
    # your own deck, named like markup (decks can come from shared Anki files): shown as text, and removable
    popup.fill("#notes", "Osmosis - diffusion of water\nMitosis - cell division"); popup.fill("#notesDeck", "<b>My</b> notes")
    popup.click("#makeCards"); popup.wait_for_timeout(700)
    mine = popup.locator("#mine")
    check("a deck name is shown as text, not markup", "<b>My</b> notes" in mine.inner_text() and mine.locator("b").count() == 0, mine.inner_html()[:200])
    rm = mine.locator('[data-remove]')
    check("your own deck has Remove (ready-made ones are unticked instead)", rm.count() == 1)
    rm.click(); popup.wait_for_timeout(300)
    check("  one tap asks to confirm", "<b>My</b> notes" in sorted({c["deck"] for c in storage(sw)["engine"]["cards"]}))
    mine.locator('[data-remove]').click(); popup.wait_for_timeout(700)
    check("  the second removes it", "<b>My</b> notes" not in {c["deck"] for c in storage(sw)["engine"]["cards"]})
    popup.close()

def revisit(ctx, sw, ext_id):
    print("Scrolling back to a card")
    popup = ready(ctx, sw, ext_id, "demo")
    for site in ("youtube", "tiktok", "tiktok-recycled"):
        page = open_site(ctx, site)
        page.wait_for_timeout(500)
        if card_up(page): dismiss(page, site)  # a card on the very first video has no video before it to come back to
        shown = False
        for _ in range(8):
            move(page, site, 1)
            if card_up(page): shown = True; break
        check("[%s] a card slips in" % site, shown)
        if not shown: page.close(); continue
        first = where(page, site)
        check("[%s]   the first time, it has no note on it" % site, note(page) == "", note(page))
        dismiss(page, site)           # scrolled past it without answering: skipped
        page.wait_for_timeout(300)
        sr = storage(sw)["engine"]["sessionReels"]
        move(page, site, 1, back=True)
        check("[%s] going back to the video before puts the card on screen again" % site, card_up(page))
        check("[%s]   it says it was skipped" % site, "skipped" in note(page), note(page))
        check("[%s]   the video underneath is the one before" % site, where(page, site) != first)
        check("[%s]   going back doesn't count as a new video" % site, storage(sw)["engine"]["sessionReels"] == sr)
        # answer it this time: show the answer, say you knew it, and move on
        page.keyboard.press("Space"); page.wait_for_timeout(500); page.keyboard.press("l"); page.wait_for_timeout(300)
        before = graded(sw)
        page.keyboard.press("ArrowDown"); page.wait_for_timeout(700)
        check("[%s] answering it now grades it, once" % site, graded(sw) == before + 1, (before, graded(sw)))
        check("[%s]   and takes the card down without moving the video" % site, not card_up(page) and where(page, site) != first)
        set_intensity(popup, "chill")                    # no new card on the way forward
        move(page, site, 1)                              # on to the video the card was shown on
        check("[%s]   going on again shows no new card" % site, not card_up(page))
        move(page, site, 1, back=True)                   # and back again
        check("[%s] back to a card they did says so" % site, card_up(page) and note(page).startswith("You did this card already"), note(page))
        check("[%s]   with the answer showing" % site, overlay(page).locator(".card.rv").count() == 1)
        sr, before = storage(sw)["engine"]["sessionReels"], graded(sw)
        page.keyboard.press("ArrowDown"); page.wait_for_timeout(500)
        check("[%s]   looking at it again doesn't grade it again" % site, graded(sw) == before and not card_up(page), (before, graded(sw)))
        set_intensity(popup, "demo")
        page.close()
    popup.close()

def phone(ctx, sw, ext_id):
    print("On a phone (Chromium the size of an iPhone, with touch)")
    welcome = None
    if wait_for(lambda: any(pg.url.endswith("/welcome.html") for pg in ctx.pages), 6, ctx.pages[0]):
        welcome = next(pg for pg in ctx.pages if pg.url.endswith("/welcome.html"))
    check("installing it opens the welcome page by itself", welcome is not None)
    if not welcome: return
    # carry on in a copy the test opens itself: Playwright attaches late to a tab an extension opens, and can miss
    # the stand-in sites for it
    url = welcome.url; welcome.close(); welcome = ctx.new_page(); welcome.goto(url)
    welcome.wait_for_selector("#s-ready", state="visible", timeout=5000)
    st = storage(sw)
    decks = sorted({c["deck"] for c in st["engine"]["cards"]}) if st else []
    check("  and sets itself up, with nothing to tap: GCSE Biology and Chemistry, Normal, no exam date",
          decks == ["GCSE Biology", "GCSE Chemistry"] and st["engine"]["settings"]["intensity"] == "normal" and not st["engine"]["settings"]["examDate"], decks)
    check("  Chrome allows the video sites already, so it goes straight to them (Safari asks first)", not welcome.is_visible("#s-allow"))
    check("  with a button for each site", welcome.locator("#sites a").count() == 4)
    welcome.tap('#sites a[href*="youtube"]')
    page = welcome
    page.wait_for_url("**/shorts/a")
    shown = wait_for(lambda: card_up(page), 5, page)
    check("the first video brings a card straight away", shown)
    if not shown: return
    box, vw = overlay(page).locator(".frame").bounding_box(), page.viewport_size
    check("  it fills the phone's screen, like a reel", box and abs(box["width"] - vw["width"]) < 2 and abs(box["height"] - vw["height"]) < 2, box)
    check("  with no bar under it", not overlay(page).locator(".bar").is_visible())
    check("  above the site's own banner, which is in the browser's top layer",
          page.evaluate("() => document.elementFromPoint(195, 40) === document.getElementById('reelcards-overlay')"))
    if overlay(page).locator(".card.l-quiz").count(): overlay(page).locator('[data-act="pick"]').first.tap()  # a quiz is answered by picking
    else: page.touchscreen.tap(100, 620)
    page.wait_for_timeout(600)
    check("a tap shows the answer", overlay(page).locator(".card.rv").count() == 1)
    cdp = ctx.new_cdp_session(page)
    first = where(page, "youtube")
    swipe(page, cdp, -60, ms=320); page.wait_for_timeout(400)
    check("a short drag springs back: the card stays", card_up(page))
    swipe(page, cdp, -420); page.wait_for_timeout(700)
    check("swiping the card up takes it away", not card_up(page))
    check("  and the video under it stays put: the site never saw that swipe", where(page, "youtube") == first, where(page, "youtube"))
    popup = open_popup(ctx, ext_id); set_intensity(popup, "demo"); popup.close()
    page.bring_to_front()
    playing = "() => { const v = document.getElementById('v'); return !v.paused && !v.muted; }"
    page.touchscreen.tap(195, 330); page.wait_for_timeout(500)  # start the video, with its sound, as a person does
    check("(the stand-in's video plays, with sound)", page.evaluate(playing))
    shown = False
    for _ in range(8):
        swipe(page, cdp, -420); page.wait_for_timeout(1100)
        if card_up(page): shown = True; break
    check("swiping up the feed brings the next card", shown)
    if not shown: return
    check("  and the video stops under it", page.evaluate("() => document.getElementById('v').paused"))
    at_card = where(page, "youtube")
    page.touchscreen.tap(100, 620); page.wait_for_timeout(90); page.touchscreen.tap(102, 622); page.wait_for_timeout(500)
    badge = overlay(page).locator(".badge")
    check("a double tap says you knew it", badge.count() == 1 and "Knew it" in badge.inner_text(), badge.inner_text() if badge.count() else "no badge")
    before = graded(sw)
    swipe(page, cdp, -420); page.wait_for_timeout(800)
    check("  and swiping on grades it, once", graded(sw) == before + 1 and not card_up(page), (before, graded(sw)))
    check("  and the video plays again, with its sound (started from the swipe's touchend)", page.evaluate(playing))
    swipe(page, cdp, 420); page.wait_for_timeout(1300)
    check("swiping back to the video before brings the card again", card_up(page) and note(page).startswith("You did this card already"), note(page))
    check("  over the video before", where(page, "youtube") != at_card)
    under = where(page, "youtube")
    swipe(page, cdp, 420); page.wait_for_timeout(700)
    check("  and a swipe either way takes it away, leaving the video where it was", not card_up(page) and where(page, "youtube") == under, (card_up(page), under, where(page, "youtube")))
    check("  without grading it again", graded(sw) == before + 1, (before, graded(sw)))
    # one swiped past without answering, then come back to: it can be answered now, and counts
    shown = False
    for _ in range(8):
        swipe(page, cdp, -420); page.wait_for_timeout(1100)
        if card_up(page): shown = True; break
    if shown:
        swipe(page, cdp, -420); page.wait_for_timeout(800)   # past it, unanswered
        swipe(page, cdp, 420); page.wait_for_timeout(1300)   # and back
        check("one swiped past says so when you come back", card_up(page) and "skipped" in note(page), note(page))
        if overlay(page).locator(".card.l-quiz").count(): overlay(page).locator('[data-act="pick"]').first.tap()
        else: page.touchscreen.tap(100, 620)
        page.wait_for_timeout(600)
        check("  and it can be answered now", overlay(page).locator(".card.rv").count() == 1)
        before = graded(sw)
        swipe(page, cdp, -420); page.wait_for_timeout(800)
        check("  which counts", graded(sw) == before + 1 and not card_up(page), (before, graded(sw)))
    else:
        check("another card comes along", False)
    # TikTok's feed scrolls natively: the card must keep the finger from scrolling it underneath
    tk = open_site(ctx, "tiktok"); cdp2 = ctx.new_cdp_session(tk); shown = False
    for _ in range(8):
        swipe(tk, cdp2, -420); tk.wait_for_timeout(1300)
        if card_up(tk): shown = True; break
    check("[tiktok] swiping up the feed brings a card", shown)
    if shown:
        top = where(tk, "tiktok")
        swipe(tk, cdp2, -420); tk.wait_for_timeout(900)
        check("[tiktok]   swiping the card away doesn't scroll the feed under it", not card_up(tk) and where(tk, "tiktok") == top, (top, where(tk, "tiktok")))
    tk.close()

def phone_setup(ctx, sw, ext_id):
    print("On a phone, set up from the video page (for when Safari doesn't open the welcome page)")
    no_welcome(ctx, sw)
    page = ctx.new_page(); page.goto(PAGES["youtube-phone"][1])
    shown = wait_for(lambda: card_up(page), 4, page)
    st = storage(sw)
    decks = sorted({c["deck"] for c in st["engine"]["cards"]}) if st else []
    check("a new install needs no taps: opening a feed brings a card", shown)
    check("  from GCSE Biology and Chemistry", decks == ["GCSE Biology", "GCSE Chemistry"] and st["meta"]["onboarded"] is True, decks)
    intro = overlay(page).locator(".intro")
    check("  it says what it picked, with a way to change it", intro.is_visible() and "Biology and Chemistry" in intro.inner_text() and intro.locator("button").is_visible())
    first = where(page, "youtube")
    with ctx.expect_page() as tab: intro.locator("button").tap()
    check("  Change opens the decks", tab.value.url.endswith("/popup.html#tab"), tab.value.url)
    tab.value.close(); page.bring_to_front()
    check("  and the card is still there", card_up(page))
    cdp = ctx.new_cdp_session(page)
    # the feel of it: under the finger, springs back, a light flick is enough
    y = "() => new DOMMatrix(getComputedStyle(document.getElementById('reelcards-overlay').shadowRoot.querySelector('.frame')).transform).m42"
    check("  it fills the screen with nothing dimmed behind it", overlay(page).locator(".dim").is_hidden())
    pt = lambda t, yy: cdp.send("Input.dispatchTouchEvent", {"type": t, "touchPoints": [] if t == "touchEnd" else [{"x": 195, "y": yy}]})
    pt("touchStart", 600)
    for k in range(1, 11): pt("touchMove", 600 - 12*k); page.wait_for_timeout(20)
    at = page.evaluate(y); check("the card stays under the finger", -122 <= at <= -106, at)
    page.wait_for_timeout(150); pt("touchMove", 479); page.wait_for_timeout(20); pt("touchEnd", 0); page.wait_for_timeout(500)
    check("  let go after stopping: it springs back", card_up(page) and abs(page.evaluate(y)) < 1)
    pt("touchStart", 300)
    for k in range(1, 9): pt("touchMove", 300 + 20*k); page.wait_for_timeout(16)
    at = page.evaluate(y); pt("touchEnd", 0); check("  the wrong way it only gives a little", 5 < at < 60 and card_up(page), at)
    page.wait_for_timeout(450)
    swipe(page, cdp, -90, ms=30, moves=2); page.wait_for_timeout(420)  # few moves: this browser takes ~50 ms to draw each
    check("a light flick is enough to move on", not card_up(page))
    check("  and the video didn't move", where(page, "youtube") == first)
    # someone who removes all their cards isn't given them back
    popup = open_popup(ctx, ext_id)
    for d in ("GCSE Biology", "GCSE Chemistry"): popup.uncheck('input[data-deck="%s"]' % d); popup.wait_for_timeout(400)
    popup.close(); page.reload()
    chip = page.locator("#reelcards-setup")
    check("cards someone removed don't come back by themselves: a bar offers Get started", wait_for(lambda: chip.count() == 1 and chip.locator(".go").is_visible(), 4, page) and not storage(sw)["engine"]["cards"])
    check("  above the site's own banner", page.evaluate("() => document.elementFromPoint(195, 40) === document.getElementById('reelcards-setup')"))
    chip.locator(".x").tap(); page.wait_for_timeout(500)
    st = storage(sw)
    check("\"Not now\" puts it away for a day", chip.count() == 0 and st["meta"]["setupLater"] > time.time() * 1000 + 23 * 3600 * 1000)
    page.close()

def sound_fallback(ctx, sw, ext_id):
    print("Sound after a card, when a phone says no (sound.js)")
    page = ctx.new_page(); page.goto("chrome-extension://%s/welcome.html" % ext_id)
    page.add_script_tag(url="chrome-extension://%s/sound.js" % ext_id)
    r = page.evaluate("""async () => {
        // a stand-in player: it plays muted whenever asked, but with sound only if the phone allows it
        const player = allow => ({muted:false, paused:true, play(){ if (!this.muted && !allow) return Promise.reject(Object.assign(new Error("no"), {name:"NotAllowedError"})); this.paused = false; return Promise.resolve(); }});
        const ok = player(true), no = player(false), told = [];
        RCSound.resume([ok, no], v => told.push(v));
        await new Promise(r => setTimeout(r, 50));
        const before = {okPlaying: !ok.paused, okMuted: ok.muted, noPlaying: !no.paused, noMuted: no.muted, told: told.length === 1 && told[0] === no};
        no.play = function(){ this.paused = false; return Promise.resolve(); }; // the tap on "Tap for sound" is allowed
        RCSound.unmute(no);
        return Object.assign(before, {after: !no.muted && !no.paused});
    }""")
    check("a video the phone lets play goes on as it was, with sound", r["okPlaying"] and not r["okMuted"], r)
    check("one it won't let play with sound plays on muted, rather than stopping", r["noPlaying"] and r["noMuted"], r)
    check("  and \"Tap for sound\" is offered for it", r["told"], r)
    check("  which gives the sound back", r["after"], r)
    page.close()

def saves(ctx, sw, ext_id):
    print("The queue for saving (background.js)")
    a, b = open_popup(ctx, ext_id), open_popup(ctx, ext_id)
    took = "() => { const t = performance.now(); return RCState.update(() => 1).then(() => performance.now() - t); }"
    ask = "(id) => { chrome.runtime.sendMessage({type:'lock', id}, () => { void chrome.runtime.lastError; }); }"
    for n in range(3): a.evaluate(ask, "left%d" % n)   # places in the queue that nobody will use
    a.wait_for_timeout(150); a.close(); b.wait_for_timeout(150)
    ms = b.evaluate(took)
    check("a closed tab doesn't hold up anyone's saves", ms < 1000, round(ms))
    b.evaluate(ask, "stuck"); b.wait_for_timeout(100)  # one that never hands it back, in a tab that stays open
    first, second, third = b.evaluate(took), b.evaluate(took), b.evaluate(took)
    check("  and one stuck holder delays saves once, not every time after", first < 2600 and third < 500, [round(first), round(second), round(third)])
    got = b.evaluate("() => Promise.all([1,2,3,4,5].map(() => RCState.update((E, m) => { m.t = (m.t || 0) + 1; }))).then(() => RCState.load()).then(r => r.meta.t)")
    check("  and saves asked for together all count", got == 5, got)
    b.close()

def run(only=None):
    with sync_playwright() as p:
        for is_phone, tests in ((False, TESTS), (True, PHONE_TESTS)):
            tests = [t for t in tests if not only or only in t[0]]
            if not tests: continue
            if is_phone:  # each phone test is a new install: one starts from the welcome page, one from a video page
                for name, fn in tests:
                    ctx, sw, ext_id, profile = launch(p, phone=True)
                    try: fn(ctx, sw, ext_id)
                    finally: ctx.close(); shutil.rmtree(profile, ignore_errors=True)
                continue
            ctx, sw, ext_id, profile = launch(p)
            try:
                for name, fn in tests:
                    reset(sw)  # every test starts from a new install
                    fn(ctx, sw, ext_id)
            finally:
                ctx.close(); shutil.rmtree(profile, ignore_errors=True)
    print("\n%d of %d checks passed" % (sum(results), len(results)))
    return 0 if all(results) else 1

TESTS = [("basics", basics), ("get_started", get_started), ("revisit", revisit), ("sound_fallback", sound_fallback), ("saves", saves)]
PHONE_TESTS = [("phone", phone), ("phone_setup", phone_setup)]

if __name__ == "__main__":
    sys.exit(run(sys.argv[1] if len(sys.argv) > 1 else None))
