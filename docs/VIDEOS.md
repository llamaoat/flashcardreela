# Real videos in the home-screen app

The web demo, added to a phone's home screen, can play YouTube Shorts in its For You tab, with the student's
cards slipping in between, in place of the pretend reels. Students don't find or paste anything: Reelcards
makes the list of videos itself, once a day.

## How it works

1. Every day, the **Web demo** workflow (`.github/workflows/pages.yml`) runs `tools/fetch-videos.py` on GitHub's
   servers. It searches YouTube for each topic in `tools/video-topics.txt`, with SafeSearch on strict, for the
   UK, in English, short and embeddable.
2. Each video is then checked one by one, and left out if it is:
   - not public;
   - not allowed to play on other sites;
   - age-restricted;
   - marked as made for kids (those are aimed at under-13s);
   - live, or blocked in the UK;
   - over 3 minutes;
   - titled with a word on the blocklist (the `-` lines in `tools/video-topics.txt`).

   No more than 3 videos come from one channel.
3. The ids of the videos that pass (up to 300) go into `videos.json`, which is published with the site. Nothing
   else is kept.
4. The home-screen app downloads `videos.json` from Reelcards' own site and plays the videos, **on from the start**.
   Its first screen says YouTube will see the phone's internet address, before *Get started*; the first video says
   it again with a *Turn off* button; the dashboard has the switch. Videos play in YouTube's privacy-enhanced player
   (`youtube-nocookie.com`). Each starts muted (YouTube's own player turns the sound on) and loops until the student
   swipes on. Videos don't repeat until the student has seen the whole list. On by default may fall short of UK
   rules for under-18s: see *Open question* in [SECURITY.md](SECURITY.md).
5. With no signal, no list, or videos turned off, the app shows its pretend reels, as before.

Students' phones never call YouTube's API, and the key is never in the page.

## One-time setup (about five minutes, by whoever runs the repository)

The list needs a free YouTube Data API key. Until there is one, the workflow skips the list and the app keeps
its pretend reels.

1. Go to the [Google Cloud console](https://console.cloud.google.com/) and create a project (any name, such as
   "reelcards").
2. In *APIs & Services → Library*, find **YouTube Data API v3** and click *Enable*.
3. In *APIs & Services → Credentials*, click *Create credentials → API key*. Copy the key.
4. Click the new key and, under *API restrictions*, choose *Restrict key* and tick only **YouTube Data API v3**.
   Save. (No website restriction is needed: the key is only used by GitHub's servers.)
5. On GitHub, open the repository's *Settings → Secrets and variables → Actions → New repository secret*. Name it
   `YOUTUBE_API_KEY` and paste the key.
6. Open *Actions → Web demo → Run workflow*. When it finishes, the log of its "Today's YouTube Shorts" step says
   how many videos it kept, and `videos.json` is live on the site. After that it runs every day by itself.

The free quota is 10,000 units a day. Each topic costs 100 units a run, so the 17 topics use about 1,700 a day.

## Changing what plays

Edit `tools/video-topics.txt`: one search per line, and lines starting with `-` for words that keep a video out
if its title has them. The next run (or *Run workflow*) uses the new list.

## Limits, honestly

- SafeSearch and the checks above filter what YouTube offers, but no filter is perfect. If something
  unsuitable gets through, add a word to the blocklist or drop the topic.
- This is a list of YouTube videos picked by topic, not the student's own YouTube or TikTok feed. No site lets
  another app show someone's own feed. For that, use the Android app, or the browser extension (Safari on
  iPhone included), on the sites themselves.
- YouTube's rules don't let API data be kept for more than 30 days. So the list is remade daily, it isn't stored
  in git (`web-demo/videos.json` is ignored), and the app ignores a list older than 30 days.
- Tested in Chromium with a stand-in for YouTube's player, at phone size with touch. Not yet tried on a real
  iPhone, where it matters most: check that a swipe on the video moves on (the **Next** button is there in
  case it doesn't), and that the player's sound button works.

## Privacy

See [PRIVACY.md](../PRIVACY.md#real-videos-in-the-home-screen-app). The page's Content Security Policy only lets it
load frames from YouTube's privacy-enhanced domain, and the frames are sandboxed.
