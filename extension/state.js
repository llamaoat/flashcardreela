/* Reelcards extension: the engine's state in chrome.storage.local, shared by the popup and every tab.
   Same format as the web demo's save() in web-demo/src/app.js. Pictures and sounds from Anki files are
   kept as separate entries ("media:…", data: URLs), and a card's img/aimg/snd/asnd holds that key, so the
   main save stays small. Nothing leaves the browser. */
"use strict";
const RCState = (function(){
const KEY = "reelcards";
const ENGINE_FIELDS = ["adaptiveRhythm","sessionId","sessionReels","reelsSinceCard","cardsToday","newToday","postponed","lastSwipeAt","snoozeUntil",
  "dayKey","rhythmArm","lastHost","lastDeck","recentFast","recentReel","requeue","log","anki","tzOffsetMin"];
// hadCards: they've had cards (so no cards now means they removed them, and nothing sets itself up again);
// off: switched off from the popup (no cards until it's switched on); firstCard: Get started was just pressed, so the
// first video brings a card at once; setupLater: "Not now" on a video page's Get started bar, until then
const freshMeta = () => ({onboarded:false, coachLeft:2, exam:14, vibes:[], firstDay:null, off:false, firstCard:false, setupLater:0, hadCards:false});

function toJSON(E, meta){
  const engine = {cards:E.cards.map(c => Object.assign({}, c)),
    settings:E.settings, stats:E.stats, bandit:E.bandit, calibration:E.calibration, rhythm:E.rhythm,
    personalScale:E.fsrs.personalScale, newShown:[...E.newShown]};
  ENGINE_FIELDS.forEach(k => { engine[k] = E[k]; });
  return {v:1, meta, engine};
}
function fromJSON(st){
  const E = new RC.Engine();
  if (!st || st.v !== 1) return {E, meta:freshMeta()};
  const s = st.engine;
  E.cards = s.cards || [];
  Object.assign(E.settings, s.settings); Object.assign(E.stats, s.stats);
  Object.assign(E.bandit, s.bandit); Object.assign(E.calibration, s.calibration); Object.assign(E.rhythm, s.rhythm);
  E.fsrs.personalScale = s.personalScale || 1; E.newShown = new Set(s.newShown || []);
  ENGINE_FIELDS.forEach(k => { if (k in s) E[k] = s[k]; });
  return {E, meta:Object.assign(freshMeta(), st.meta)};
}
function load(){ return new Promise(ok => chrome.storage.local.get(KEY, r => ok(fromJSON(r && r[KEY])))); }
function save(E, meta){ return new Promise(ok => chrome.storage.local.set({[KEY]: toJSON(E, meta)}, ok)); }
/* Read the newest save, change it, save it, while holding the background script's lock (background.js).
   Every tab and the popup changes progress this way, so no change is ever lost to another tab's, however
   close together they come. */
// Answers with the lock's id, to hand back with unlock(id). If the background script doesn't answer (it can be slow to wake
// on a phone), carry on after 2 seconds rather than stall every save; the unlock gives up the place in the queue too.
const lock = () => new Promise(ok => { const id = Math.random().toString(36).slice(2) + Date.now(), t = setTimeout(() => ok(id), 2000);
  try { chrome.runtime.sendMessage({type: "lock", id}, () => { void chrome.runtime.lastError; clearTimeout(t); ok(id); }); } catch (e) { clearTimeout(t); ok(id); } });
// wakes the background script (phones put it to sleep), so the lock is quick when the next video lands
const wake = () => { try { chrome.runtime.sendMessage({type: "wake"}, () => { void chrome.runtime.lastError; }); } catch (e) {} };
const unlock = id => { try { chrome.runtime.sendMessage({type: "unlock", id}, () => { void chrome.runtime.lastError; }); } catch (e) {} };
let queue = Promise.resolve();
// early(out, st) hears the answer before the save is written, so a card doesn't wait for the disk
function update(fn, early){
  let id;
  const step = queue.then(lock).then(got => { id = got; return new Promise(ok => chrome.storage.local.get(KEY, r => ok(fromJSON(r && r[KEY])))); })
    .then(st => { const out = fn(st.E, st.meta); if (early) early(out, st); return save(st.E, st.meta).then(() => ({E: st.E, meta: st.meta, out})); })
    .finally(() => unlock(id));
  queue = step.catch(() => {});
  return step;
}
function clear(){ return lock().then(id => new Promise(ok => chrome.storage.local.clear(ok)).then(() => save(new RC.Engine(), Object.assign(freshMeta(), {hadCards:true}))).finally(() => unlock(id))); }
const MEDIA = ["img","aimg","snd","asnd"];
/* key -> data: URL for the given media keys */
function media(keys){ keys = keys.filter(k => typeof k === "string" && k.startsWith("media:")); return keys.length ? new Promise(ok => chrome.storage.local.get(keys, ok)) : Promise.resolve({}); }
function putMedia(map){ return new Promise(ok => chrome.storage.local.set(map, ok)); }
/* deletes pictures and sounds no card uses any more (a removed deck) */
function cleanMedia(E){
  const used = new Set(); E.cards.forEach(c => MEDIA.forEach(k => { if (c[k]) used.add(c[k]); }));
  chrome.storage.local.get(null, all => { const gone = Object.keys(all).filter(k => k.startsWith("media:") && !used.has(k)); if (gone.length) chrome.storage.local.remove(gone); });
}
/* calls back when another page (the popup, another tab) saves */
function onChange(fn){ chrome.storage.onChanged.addListener((ch, area) => { if (area === "local" && ch[KEY]) fn(); }); }
return {load, save, update, wake, clear, onChange, fromJSON, toJSON, KEY, MEDIA, media, putMedia, cleanMedia};
})();
