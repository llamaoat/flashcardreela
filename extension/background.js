/* Reelcards extension: one lock for every save. A tab or the popup asks for it before changing progress
   and hands it back after saving, so changes from different tabs never overlap, however close together.
   Each request has its own id. One that gives up waiting hands its place back, and a closed tab loses its places at
   once: a place nobody is using would otherwise hold up every save behind it. Any other holder loses it after 3 seconds. */
"use strict";
let held = null, timer = null, waiting = [];
function grant(q){ held = q; clearTimeout(timer); timer = setTimeout(release, 3000); try { q.reply(true); } catch (e) {} }
function release(){ clearTimeout(timer); held = null; const next = waiting.shift(); if (next) grant(next); }
function drop(gone){ waiting = waiting.filter(q => !gone(q)); if (held && gone(held)) release(); }
try { chrome.tabs.onRemoved.addListener(tab => drop(q => q.tab === tab)); } catch (e) {}
/* The welcome page, once, when Reelcards is first installed (or first switched on, in Safari). It sets itself up. */
chrome.runtime.onInstalled.addListener(d => { if (d.reason === "install") chrome.tabs.create({url: chrome.runtime.getURL("welcome.html")}); });
chrome.runtime.onMessage.addListener((msg, sender, reply) => {
  if (!msg) return;
  if (msg.type === "lock") { const q = {id:msg.id, tab:sender.tab ? sender.tab.id : null, reply}; if (held) waiting.push(q); else grant(q); return true; }
  if (msg.type === "unlock") { drop(q => q.id === msg.id); reply(true); }
  if (msg.type === "wake") reply(true);
  if (msg.type === "decks") { chrome.tabs.create({url: chrome.runtime.getURL("popup.html#tab")}); reply(true); } // "Change" on the first card
});
