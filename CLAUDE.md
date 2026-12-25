# Reelcards: notes for Claude Code

Reelcards puts flashcards between TikTok, Instagram Reels and YouTube Shorts, drawn so they look
like just another reel. An adaptive engine picks *when* a card appears, *which* card and *how it
looks*. Audience: UK GCSE students, 14–16. Android first, open source (GPLv3).
`README.md` is the overview; `docs/ROADMAP.md` is what's left to build.

## Layout

- `engine/`: all the logic, in plain Java 8 with no Android and no dependencies. It covers scheduling
  (FSRS-6), rhythm, the format bandit, grading, answer shapes, copy, notes parsing and reading Anki
  files (`anki/`).
- `app/`: the Android app (minSdk 26). It holds the accessibility service and overlay, the setup and
  dashboard screens and the card renderer (`CardView.java`). All UI is built in code, with no layout XML, except the home-screen widget
  (`CardWidget.java`, `res/layout/card_widget.xml`): RemoteViews need it. The widget grades through
  `Engine.gradeOutside` and picks with `pickForWidget`, both mirrored in `engine.js`.
- `web-demo/src/`: a JavaScript port of the engine (`engine.js`, `apkg.js`), the card renderer
  (`render.js` + CSS in `head.html`) and the whole app journey (`app.js`). It's built into one file,
  `web-demo/index.html`, which is generated, so never edit it by hand. `manifest.webmanifest`, `sw.js`
  and `icons/` sit beside it so it can be added to a phone's home screen; opened from there (or with
  `?app=1`) it shows only the phone (`html.appmode`, set by a small script in `<head>` so the website never
  flashes up) and skips the accessibility step. It draws under the status bar and home indicator
  (black-translucent, `viewport-fit=cover`): inside `.phone`, `--sat`/`--sab` are those insets (0 on the
  website), so new things placed at the top or bottom of a phone screen need them added. It opens on a card
  (`cardOnOpen`). On an iPhone it has its own storage and service worker, apart from Safari's. Bump `CACHE` in
  `sw.js` if you add files it should keep offline.
- Real videos (home-screen app only, `docs/VIDEOS.md`): YouTube Shorts replace the pretend reels, on by
  default (the owner's choice; `UI.vidOff`). The first screen and the first video say YouTube sees the IP. The list is
  `videos.json`, ids only, made daily by `tools/fetch-videos.py` in the Pages workflow from `tools/video-topics.txt`
  with the `YOUTUBE_API_KEY` secret. It's never in git, and the app ignores it after 30 days (YouTube's rules).
  `nextReel()` picks a video or a pretend reel. A video sits in a real scroller (`watchVideo`), because a finger
  on YouTube's player never reaches our swipe code; landing on the slide below or above is the swipe. Re-renders
  keep a playing video's iframe (`vidKey`). Keep PRIVACY.md in step if what's loaded changes.
- `index.html` has a Content Security Policy (top of `head.html`). `build-web-demo.py` fills in the hashes of its
  inline scripts, so any new inline script is covered, but nothing else may load from a new host without adding
  it there: frames only from youtube-nocookie.com, connections only to its own site. Screenshot tools pass
  `bypass_csp=True`.
- The website (GitHub Pages) is the same file: a deep-sea landing page (`.sitenav`, `.landing` with the sea from
  `sea.js` and the orcas from `orca.js`, "How it works", "Get Reelcards", then the phone demo and its panels, "More
  under the hood", the design lab and a footer). Its CSS is one block just before the `html.appmode` rules in
  `head.html`, after the "Add to Home Screen" marker, so the Feed and the extension don't get it. Opened as the
  home-screen app (`?app=1`) it hides everything but the phone. The phone's own UI already uses the class names
  `hero`, `brand`, `num` and `steps`, so the page's are `landing`, `nav-brand`, `how-num` and `details.fold`: don't
  reuse the phone's. Keep every `id` in `body.html`: `app.js` reads them. `tools/og-image.py` makes the share picture
  (`web-demo/icons/og.jpg`) from the first screen; run it after changing how that looks.
- The web demo saves like `Store` does: once setup is done, `save()` in `app.js` keeps the engine's state
  in localStorage (`reelcards-demo`) and Anki files with pictures or sounds in IndexedDB, and `restore()`
  reads them back on load. New engine state that should survive a reload goes in `ENGINE_FIELDS` (or the
  `engine` object in `save()`); new per-card fields are saved automatically.
- `extension/`: the browser extension (Chrome/Edge, Manifest V3, and Safari on iPhone, iPad and Mac) for TikTok,
  Instagram Reels, YouTube Shorts and X. Its own files are `manifest.json`, `content.js` (spots the next video,
  draws the card in a shadow root; on a phone the card fills the screen and a finger drags it, as `CardView`
  does), `popup.*`, `welcome.*` (opens at install, already set up; Safari may never open it, so the first
  feed sets itself up too: `autoSetup`, only if `RCSetup.isNew`, never for someone who removed their cards), `setup.js` (that and Safari's site question, shared by all
  three), `guard.js` (loaded at document_start so the card's touches, clicks, scrolls and keys reach no site
  code: `content.js` handles them in `__rcGuard`, using `composedPath()[0]` as the target), `sound.js` (videos
  restart from touchend/click/keydown, else muted with "Tap for sound") and `state.js`; `lib/` is copied from `web-demo/src/` by
  `python3 tools/build-extension.py`, never edited by hand, and CI fails if it's out of date. So a
  change to the engine or the cards reaches the extension when you rerun that script. `content.js` keeps a
  trail of the last 30 videos so that scrolling back to a card's place brings it back (`watch`, `backTo`,
  `revisit`): the same idea as the slots in `ReelWatcherService`, so change them together.
  `python3 tools/extension-test.py` runs the extension in Chromium on stand-in feeds (see the extension README),
  including a phone-sized one with touch. `python3 tools/build-safari.py` packs it for Apple's Safari Web Extension
  Packager (`docs/SAFARI.md`); there's no WebKit or iPhone in these sessions, so Safari itself is untested.
- `web-demo/feed.html` (generated by `build-web-demo.py` from `src/feed.html` + `feed.js`, shipped by Pages): the
  Reelcards Feed, embedded YouTube/TikTok with cards between. Its CSP pins the inline script by sha256, so
  never edit it by hand. Links are parsed strictly (`parseLink`).
- `docs/`: `SECURITY.md` (checklist status), `ENGINE.md` (how and why the engine works), `DESIGN.md` (card design), `ROADMAP.md`.
- `tools/`:
  - the APK and web-demo builds;
  - the test-deck maker;
  - Java/JS cross-checks;
  - design-lab screenshots;
  - the shared debug signing key.

## Commands

```
./gradlew :engine:engineChecks     # 129 checks, must all pass (no Gradle: see README "Run them yourself")
./gradlew :engine:simulate         # 30-day simulated students, ~2 min → compare with engine/results/simulation.txt
tools/crosscheck/run.sh            # Java engine vs JS port: answer splitting, notes, every card from the test decks
python3 tools/build-web-demo.py    # rebuild web-demo/index.html after editing web-demo/src/
python3 tools/extension-test.py    # the extension in a real Chromium on stand-in feeds, ~6 min (CHROMIUM=… if Playwright's own is missing)
python3 tools/build-safari.py      # build/safari/Reelcards-safari.zip for Apple's packager (docs/SAFARI.md)
python3 tools/fetch-videos.py --check-filters   # the video list's filters on made-up videos (no key needed)
YOUTUBE_API_KEY=… python3 tools/fetch-videos.py # web-demo/videos.json, as the Pages workflow makes it daily (docs/VIDEOS.md)
python3 tools/lab-shots.py --cards long|short|anki --states q a hint   # PNGs of the design lab in build/shots/
python3 tools/lab-shots.py --deck any.apkg --pages 5   # any Anki file in the lab, 8 cards a page (CHROMIUM=… if Playwright's own is missing)
./gradlew assembleDebug            # the APK (needs the Android SDK); CI builds it on every push
python3 tools/store-assets.py      # Play listing graphics in docs/play-store/ (needs Playwright + Pillow)
python3 tools/make-test-decks.py   # regenerate engine/src/test/resources/anki/*.apkg
<venv with `pip install anki pillow`>/bin/python tools/real-anki-decks.py   # regenerate anki/real/ with Anki's own code
<same venv>/bin/python tools/usmle-deck.py        # anki/real/usmle.apkg: a dense USMLE Step 1-style deck, the stress test
```

`tools/build-apk.sh` builds the APK with no Gradle, from `aapt2`, `javac`, a dexer and `apksigner`
(the paths go in environment variables). `release/Reelcards.apk` was made that way.

## Hard rules

- **Java 8, no lambdas and no method references**, in `engine/` and `app/`. Use anonymous classes.
  The Gradle-free build uses the old `dx` dexer, which can't handle them, and the code stays consistent.
- **No third-party libraries and no AndroidX.** The app is ~410 KB. New file formats get small readers
  written in-house, like `anki/SqliteFile.java` and `anki/Zstd.java`.
- **No INTERNET permission, no analytics, no accounts.** Privacy is a feature for an under-18 audience
  (`PRIVACY.md`). Data stays in `Store.java`'s JSON file, plus imported pictures in no-backup storage.
- **Keep Java and JavaScript in step.** The web demo mirrors the app:
  - `engine/…` ↔ `web-demo/src/engine.js`
  - `engine/…/anki/AnkiPackage.java` ↔ `web-demo/src/apkg.js`
  - `app/…/CardView.java` ↔ `web-demo/src/render.js` + `head.html`

  Change both sides in the same commit and run `tools/crosscheck/run.sh`. Card designs are checked
  visually in the web demo's design lab, because there's no emulator in most sessions.
- Minimum Android 8.0 (API 26); don't use newer APIs without a version check (put them in a nested
  `ApiNN` class, as `MainActivity.Api33`/`Api35` and `ReelWatcherService.Api30` do).
- Targets API 36 (Google Play's rule). Pages are drawn edge to edge on Android 15+, so new full-screen
  views need insets; back is an `OnBackInvokedCallback` while `back != null` (Android 16 never calls
  `onBackPressed`), so set `back` through `page()`.
- The accessibility disclosure (`MainActivity.DISCLOSURE`), `PRIVACY.md` and the Play declaration in
  `docs/PLAY-STORE.md` must say the same thing. If the service starts using anything new, update all
  three, or Play can pull the app.

## How to work here

- **After engine changes:** run the engine checks and the cross-check. Run the simulation when
  scheduling, rhythm or format choice changes, and save the new outputs in `engine/results/` if they move.
- **After card or design changes:** rebuild the web demo and screenshot the design lab
  (`tools/lab-shots.py`). Look at every look (caption, subtitle, clean, neon, paper) and host
  (`--host instagram|youtube`), plus the hint and answer states. The fit pass shrinks text when it
  would spill out of the safe zone; `fit steps` in the tool's output shows where that happened.
- **Android code is mostly unverified on devices.** It builds in CI and has been run under Robolectric
  (Android 14 and 16), but has never run on a phone or emulator. Don't claim device testing that
  didn't happen. If you have an emulator or a phone with `adb`, use it with `docs/PHONE-TESTS.md`, and
  say what you checked.
- **New check:** add it to `engine/src/test/java/EngineChecks.java`. Update the count in README.md,
  CONTRIBUTING.md and this file, and save the output to `engine/results/checks.txt`.
- **Release:**
  1. Bump `versionCode`/`versionName` in `app/build.gradle`.
  2. Add a CHANGELOG entry.
  3. Copy the APK to `release/`.
  4. Tag `vX.Y.Z`. CI publishes a GitHub Release for tags, and a Play bundle (.aab) when the upload
     key is in the repo's secrets (`docs/PLAY-STORE.md`). Never sign anything for Play with the
     shared demo key: `tools/check-play-bundle.sh` refuses it.
- **Writing:** UK English, plain words, short sentences. In-app copy talks to teenagers: friendly,
  never babyish. Docs say what's measured and what's modelled, with no hype.

## Things that bite

- `CardView.renderBody()` redraws the whole card body up to 20 times in one pass (the fit pass), so
  views are created and thrown away quickly. Keep side effects out of view construction. Animations
  key off `justRevealed`/`justHinted`, and detached views must cancel their animators.
- Each host app has different safe zones (`CardView.safeZone`, `--st/--sb/--sl/--sr` in CSS). The
  right-hand rail and the caption band are reserved for the host's own buttons.
- Picture cards always use the big-text layout. An image occlusion card leads with its picture and
  top-aligns its body on Android. Masks are fractions of the picture, and the picture is sized from
  its stored dimensions so they line up.
- The web demo embeds `engine/src/test/resources/anki/sample.apkg` as its built-in sample deck when it
  is built.
- Two kinds of test Anki decks. `tools/make-test-decks.py` writes Anki's file formats by hand (all
  three formats, the old add-on). `tools/real-anki-decks.py` builds a collection with Anki's own
  library and exports it the ways a student can (`anki/real/`), plus `anki-says.tsv`: how Anki itself
  shows each card, which EngineChecks compares against. Run the cross-check on any real deck you get:
  `tools/crosscheck/run.sh path/to/deck.apkg`.
- AnkiDroid connection (`AnkiBridge.java`):
  - Reelcards reads due cards through AnkiDroid's content provider, then each card's note and note
    type (`notes/<id>`, `models/<id>`, `models/<id>/templates`), and turns them into cards with
    `AnkiPackage.noteCard`: the same rules as an `.apkg`, so cloze works. Older AnkiDroid falls back to
    the rendered card text.
  - Other apps can't read AnkiDroid's pictures: cards whose question needs one (and image occlusion)
    stay in AnkiDroid, and the dashboard suggests a `.apkg` export of that deck.
  - Grades go back unless the card was answered in AnkiDroid meanwhile (checked against the
    `schedule` query just before sending). Leaving AnkiDroid triggers a refill that drops held cards
    AnkiDroid no longer lists as due.
  - The chosen decks live in preferences (`AnkiBridge.selected`). Removing a deck on the dashboard
    also unselects it, or the next refill would bring its cards back.
- The overlay is drawn above every app, including the share sheet. While sharing, the card steps
  aside (invisible, `FLAG_NOT_TOUCHABLE`) rather than closing, and comes back when the app it was
  shown over returns (`ReelWatcherService.stepAside`/`comeBack`).
- Pictures aren't in Android's backup, so after a phone move `Store.checkMedia` puts cards with a missing
  picture or sound in `Engine.hidden` (never saved; `buried()` skips them, in both engines), and the
  dashboard offers to reopen the Anki file. Files are named by their content, so reopening restores them.
- A card's picture opens full screen on a tap once the answer shows (`CardView.zoom`, `ZoomView`; `Render.zoomIn` in `render.js`, used by the web demo and the extension). While it's open the card ignores touches. The web page's download button points at `releases/latest`, so publish each release as the latest one, not a pre-release.
- Imported pictures: cards store a file name in `Store.mediaDir` (resolve with `Store.mediaFile`).
  `Store.cleanMedia` deletes pictures no card uses (a removed deck, an unused import), sparing files
  under 10 minutes old. Card pictures decode off the main thread (`Ui.picture` with a callback).
- MainActivity handles rotation itself (`configChanges` in the manifest), so an import that's still
  reading survives it. Don't add orientation-specific resources without revisiting that.
- Anki text-to-speech (`{{tts en_US:Front}}`) becomes a sound ref `tts:en_US:text` (`renderTpl` in both importers);
  players speak it (`Speaker.say`, `speechSynthesis`) and media checks skip it.
- Anki sounds: `Card.audio`/`answerAudio` (stored like pictures, cleaned up with them). CardView plays
  the question's when it's attached and the answer's on reveal, and releases its `MediaPlayer` when
  detached. Sound cards use the big-text layout, which has room for the *▶ Listen* button.
- *Share my numbers* (`PilotReport`) must stay counts only: no card text, deck or file names, apps or
  times of day (a test checks this). `docs/PILOT.md` and PRIVACY.md describe it.
- "Make cards with AI" copies `NotesParser.AI_PROMPT` (mirrored in `web-demo/src/notes.js`); the
  reply is Q:/A: lines. Change the prompt and the parser together.
- Dense cards (`usmle.apkg`, as medical students use) set several rules, all in both engines:
  - A table becomes one point per row, labelled from its header (`tableLines`, also used by both importers).
  - A cloze card's big question starts at or before the sentence with its gap (`splitQuestion(q, cloze)`).
  - Questions over `COMMENT_MAX` (180) characters aren't drawn as a comment; a vignette uses the set-up box.
  - A quiz's wrong answer is never text the question already shows, looks like the right one (`likeness`)
    and comes from a question that starts the same way (`kin`).
  - Text whose capitals carry meaning (Na+, pH, mEq/L) isn't upper-cased by the bold looks (`caseMatters`).
  - Extras from separate fields are kept on separate lines; `inline()` joins them for one-line display.
  The deck chip shows the deck's last part (`deckLabel`: "Renal", not "USMLE Step 1 · Renal").
- `Store` keeps the previous save as `engine.json.bak`; a save that won't load is renamed
  `engine.json.damaged` (never overwritten) and the backup is used.
- Paper look: the rules are drawn under each line of Caveat text (`CardView.drawRules`, and `lh`-based
  backgrounds in `head.html`), not as a fixed grid, so they never cross the writing.
- `Store` saves the session too (skipped cards waiting to come back, skips this session, the
  warm-up count), so a restart mid-session carries on. New engine state that matters within a
  session needs saving there as well.
- In cloud sessions, Google Fonts and Google's Maven repository may be blocked:
  - The engine checks, the cross-check and the web demo only need a JDK, Node and Python.
  - `FONTS_DIR` makes the screenshots use local fonts.
  - The APK still builds in GitHub Actions.
