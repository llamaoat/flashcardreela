# Privacy

*Last updated: 22 December 2026. Applies to the Reelcards Android app, the web demo (and the home-screen app made from it), the Reelcards Feed page and the browser extension.*

Reelcards is built for school students, so it's built to know as little as possible.

**In short:** no account, no ads, no analytics, no tracking. The app doesn't even request Android's
Internet permission, so it can't send anything anywhere. Everything stays in one file on your phone.
The exceptions are videos: the separate [Reelcards Feed](#the-reelcards-feed) web page, and the
[real videos in the home-screen app](#real-videos-in-the-home-screen-app), load videos from YouTube (the
Feed also from TikTok). The Feed asks you first. The home-screen app's videos are on from the start: its first
screen says so, and you can turn them off.

## What the accessibility permission is used for

Reelcards needs Android's accessibility permission to notice when you swipe to a new reel and to draw
a card on top of the app. It is set up to receive only two kinds of event:

- **scroll events**, to tell a new reel from other scrolling, using the size and position of the
  scrolling view and Android's internal view names (like `reel_viewer`);
- **window changes**, to take the card down when you leave the app.

It does **not** read messages, comments, captions or any other text on screen, and it doesn't record
what you watch, who posted it or how long you watched any particular account. It uses the time between
swipes (a number of seconds) to avoid interrupting a reel you were absorbed in, and keeps counts (how
many reels you swiped, and the seconds between swipes, per app) in the file described below, so it
learns when to show a card.

Before you switch it on, the app shows this on its *Switch it on* screen, and only opens Android's
settings if you tap *Agree*.

The **Reel detection log** in the app shows exactly what the watcher saw (app, view name and whether it
counted as a swipe), so you can check this yourself. It keeps the last 40 entries, on your phone only.

## Match my feed's colours (optional, off by default)

If you switch this on (Android 11+), after each reel settles the app takes one screenshot,
shrinks it to 24 × 48 pixels in memory, works out a single colour (a hue from 0 to 360) and
deletes the image straight away. Only that one number is kept, and it's used to tint the next card.
Screenshots are never saved or sent anywhere. Switch it off any time on the dashboard.

## What's stored on your phone

One file in the app's private storage holds your cards, their review history and schedule, your
settings (exam date, interests, how often), daily counts, and what the engine learned about which card
styles and rhythm suit you. Uninstalling the app or tapping *Reset everything* deletes it. If your
phone's system backup is turned on, Android may include this file in your own backup, as it does for
other apps.

If you open an Anki file, the pictures from its cards are saved in the app's private storage too, so the
cards can show them. They're left out of system backups (to keep backups small), and *Reset everything*
or uninstalling deletes them. The Anki file itself is read from the copy you picked and isn't kept.

## The web demo

The web demo runs in your browser, with the same rules (the [Reelcards Feed](#the-reelcards-feed) page and the home-screen app's [real videos](#real-videos-in-the-home-screen-app) are the exceptions): no account, no analytics, and your cards and
answers aren't sent anywhere. Once you finish setup, it keeps your cards, their schedule, your settings
and the same daily counts in your browser's own storage on that device, so it carries on where you left
off (including when it's added to your home screen). If you open an Anki file with pictures or sounds,
that file is kept there too, so the pictures can show next time. *Reset everything* deletes all of it,
and so does clearing the site's data in your browser.

Loading the page itself does go over the internet: the site is hosted by GitHub Pages, and the page asks
Google Fonts for its fonts, so like any website, they see your device's IP address when it loads. Neither
sees your cards. After the first visit, the page can also open from a copy kept on your device, with no
signal.

## Real videos in the home-screen app

When the web demo is added to a phone's home screen, its For You tab can play short videos from YouTube
between your cards, in place of the pretend reels. Nobody has to find or paste anything: the list of videos
is made once a day, on GitHub's servers, using YouTube API Services (with YouTube's SafeSearch on strict,
and each video checked: public, not age-restricted, not made for young children, 3 minutes or less). Your
phone downloads that list from Reelcards' own site, like the page itself. The list is only video ids, and
it's remade every day.

- **On from the start, and you can turn it off:** the app's first screen says that YouTube sees your phone's
  internet address, before you tap *Get started*. Nothing is loaded from YouTube until you've started and a
  video comes up. The first video says it again, with a *Turn off* button (if you set the app up before videos
  were added, that's where you'll see it first), and the dashboard has *Turn videos off*. Once they're off, the
  app doesn't contact YouTube.
- **What it contacts:** to play a video, your phone loads it from YouTube's privacy-enhanced domain
  (`youtube-nocookie.com`), inside a sandboxed frame. YouTube can see your device's internet address, your
  browser's details and which video was asked for, and may set or read its own cookies, under its own
  privacy policy. We don't control that and never receive any of it. YouTube acts as its own data
  controller. The videos are played by YouTube's own player, so the
  [YouTube Terms of Service](https://www.youtube.com/t/terms) and the
  [Google Privacy Policy](https://policies.google.com/privacy) apply to them.
- **What it doesn't do:** it doesn't send YouTube (or us) your cards, answers or settings. Only the video on
  screen is loaded, and it's removed when you swipe on. With no signal, it's the pretend reels.
- **What it keeps on your device:** whether videos are on or off, and which videos you've seen
  lately, so they don't repeat. *Reset everything* removes it.
- **Safety:** the page's Content Security Policy lets it run only its own two scripts and load frames only
  from YouTube's privacy-enhanced domain. Video ids from the list must match a strict pattern before they're
  used. SafeSearch and the checks above filter what YouTube offers, but no filter is perfect.
- **Age:** this is for people aged 13 or over.

## The Reelcards Feed

The Reelcards Feed is a separate web page (`feed.html`, next to the web demo). You paste links to YouTube
Shorts or TikTok videos, and it plays them one after another with your flashcards slipped in between. It
exists for browsers where extensions can't run, such as Chrome on an iPhone. **It connects to other companies**
(as the home-screen app's [real videos](#real-videos-in-the-home-screen-app) do), so it's kept apart from the rest and it asks before it does.

- **What it contacts:** to play a video, your browser loads it from YouTube's privacy-enhanced domain
  (`youtube-nocookie.com`) or from TikTok's embedded player, inside a frame on the page. Those companies
  can see your device's internet address, your browser's details and which video you asked for, and may set
  or read their own cookies, under their own privacy policies. We don't control that, and we never receive
  any of it. They act as their own data controllers, not on our behalf.
- **What it doesn't do:** it doesn't send them your cards, answers, notes or settings, and doesn't send
  anything to us, because we run no server. It has no analytics, no account and no ads of its own.
- **Asking first:** before the page does anything, it explains the above and asks you to confirm you
  understand and that you're 13 or over. Nothing is loaded from YouTube or TikTok until you've done that and
  tapped *Start scrolling*. Only the video on screen is loaded, and it's removed when you scroll on.
- **What it keeps on your device:** in your browser's own storage, your cards and their schedule, your
  settings, the notes you pasted, the links you pasted, and the fact that you agreed (with the date). *Delete
  everything this page keeps on this device* removes all of it, as does clearing the site's data in your
  browser.
- **Safety:** only links to YouTube and TikTok videos are accepted (other addresses are refused), the
  video's id must match a strict pattern, and nothing else from a link is ever used. The page's Content
  Security Policy lets it run only its own script and load frames only from those two hosts, and the frames
  are sandboxed.
- **Age:** this page is for people aged 13 or over. It's not for younger children, and nothing on it is
  aimed at them.

## The browser extension

The extension runs on TikTok, Instagram, YouTube and X (twitter.com) in your browser: Chrome or Edge on a
computer, or Safari on an iPhone, iPad or Mac (where Safari asks you first whether it may work on those sites,
and you can change that in Safari's settings at any time). To tell one
short video from the next, it looks at the size and position of the video players on the page, which way
the page scrolls and, on YouTube and Instagram, at the page address. While one of its cards is on screen it
keeps the touches, clicks, scrolls and keys meant for the card, so the site can't act on them too; it doesn't
record them, and the rest of the time it leaves them alone. It doesn't read text, comments or names on the page. So that
scrolling *back* can bring a card back, it remembers the last 30 videos of that visit (the page address,
or a marker for the video player) in the page's memory only. That list is never saved or sent, and it's
gone when you leave or close the tab. It pauses the playing video while a card is up and plays it again
afterwards.

Your cards, their schedule, your settings and daily counts are kept in the browser's storage for
extensions, on that device. The extension doesn't send anything anywhere: it has no server and no
analytics. *Reset everything* in its popup, or removing the extension (on an iPhone or iPad, deleting the
Reelcards app that holds it), deletes it all.

## Other apps

- **AnkiDroid** (only if you choose Anki decks): Reelcards reads the cards AnkiDroid says are due in the
  decks you picked, with each card's note and note type (its fields and card templates), and sends back
  your answers, using AnkiDroid's official API and permission, which Android asks you to approve.
- **Anki files** (only if you open one): Android's file picker gives Reelcards that one file, nothing else
  in your storage. It's read on the phone; nothing is uploaded.
- **Share button:** only when you tap it, the question (not the answer) goes to the app you pick in
  Android's share sheet.
- **Voiceover:** reads the hook and question with your phone's own text-to-speech engine.
- **Share my numbers (for a study):** only when you tap *Share*, a summary of counts (reels swiped,
  cards shown, answered and skipped each day, how many you remembered, which card styles you skipped)
  goes wherever you send it, with a random code instead of your name. It has no cards, deck or file
  names, or apps in it, and the app shows you all of it first.
- **Make cards with AI:** *Copy the AI prompt* puts a ready-made prompt on your clipboard. If you paste
  it, with your notes, into a chatbot, that's between you and that chatbot's maker, under their
  privacy policy (and their age rules). Reelcards only sees the reply if you paste it back in.

## Children

Reelcards is made for students aged 13 and over, and collects no personal data from anyone, of any
age: there's no account. Your cards and answers never leave the phone. The parts that play videos (the Feed page
and the home-screen app) are for people aged 13 or over, and contact YouTube or TikTok as described above.


## Security

How Reelcards handles security, and the rules it follows, is set out in [docs/SECURITY.md](https://github.com/llamaoat/flashcardreela/blob/main/docs/SECURITY.md). In short: no accounts, no server, no analytics, and your data stays on your device.

## Contact

Questions or concerns: open an issue at [github.com/llamaoat/flashcardreela](https://github.com/llamaoat/flashcardreela/issues).
If this policy changes, the new version is published at the same address, with a new date at the top.
