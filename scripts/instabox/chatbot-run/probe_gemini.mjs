import { connect, send, openTab, navigate, evaluate, sleep, waitEvent, screenshot } from '/data/workspace/chatbot-run/cdp.mjs';
import fs from 'node:fs';

await connect();
const { targetId, sessionId } = await openTab('https://gemini.google.com/app');
await navigate(sessionId, 'https://gemini.google.com/app', 9000);
const s = sessionId;

const pre = await evaluate(s, `(() => ({
  url: location.href,
  login: !/sign in/i.test((document.body.innerText||'').slice(0,500)),
  uploadBtn: !!document.querySelector('[aria-label^="Upload & tools"]'),
  inputs: Array.from(document.querySelectorAll('input[type=file]')).map(i => ({accept: i.accept, hidden: i.offsetParent === null, html: i.outerHTML.slice(0,200)}))
}))()`);
console.log('PRE', JSON.stringify(pre, null, 1));

const click = await evaluate(s, `(() => { const b = document.querySelector('[aria-label^="Upload & tools"]'); if (!b) return null; const r = b.getBoundingClientRect(); return {x:r.x+r.width/2, y:r.y+r.height/2, label:b.getAttribute('aria-label'), tag:b.tagName}; })()`);
console.log('BTN', JSON.stringify(click));
if (click) {
  await send('Input.dispatchMouseEvent', { type: 'mousePressed', x: click.x, y: click.y, button: 'left', clickCount: 1 }, s);
  await send('Input.dispatchMouseEvent', { type: 'mouseReleased', x: click.x, y: click.y, button: 'left', clickCount: 1 }, s);
}
await sleep(2500);

const menu = await evaluate(s, `(() => {
  const items = Array.from(document.querySelectorAll('[role=menuitem],[role=menuitemradio],button[role=menuitem],gem-menu-item'));
  return items.map(e => ({ tag: e.tagName, role: e.getAttribute('role'), label: e.getAttribute('aria-label'),
    text: (e.innerText||'').replace(/\\s+/g,' ').trim().slice(0,80), vis: e.offsetParent !== null,
    html: e.outerHTML.slice(0, 500) }));
})()`);
console.log('MENU', JSON.stringify(menu, null, 1));
await screenshot(s, '/data/workspace/chatbot-run/gemini_menu_probe.png');

// now intercept + click the upload row, watch chooser
await send('Page.setInterceptFileChooserDialog', { enabled: true }, s);
const chooser = waitEvent('Page.fileChooserOpened', s, 12000);
const row = await evaluate(s, `(() => {
  const els = Array.from(document.querySelectorAll('button[role=menuitem],[role=menuitem],gem-menu-item'));
  const e = els.find(x => /^upload files?\\b/i.test(((x.innerText||'') + ' ' + (x.getAttribute('aria-label')||'')).trim()));
  if (!e) return null;
  const r = e.getBoundingClientRect();
  return {x:r.x+r.width/2, y:r.y+r.height/2, text:(e.innerText||'').trim().slice(0,80), label:e.getAttribute('aria-label'), disabled: e.getAttribute('aria-disabled'), html: e.outerHTML.slice(0,600)};
})()`);
console.log('ROW', JSON.stringify(row, null, 1));
if (row) {
  await send('Input.dispatchMouseEvent', { type: 'mousePressed', x: row.x, y: row.y, button: 'left', clickCount: 1 }, s);
  await send('Input.dispatchMouseEvent', { type: 'mouseReleased', x: row.x, y: row.y, button: 'left', clickCount: 1 }, s);
}
const ev = await chooser;
console.log('CHOOSER', ev ? JSON.stringify({backendNodeId: ev.backendNodeId, mode: ev.mode}) : 'NONE');
await sleep(2000);
const post = await evaluate(s, `(() => ({
  inputs: Array.from(document.querySelectorAll('input[type=file]')).map(i => ({accept: i.accept, hidden: i.offsetParent === null, html: i.outerHTML.slice(0,200)})),
  menuOpen: Array.from(document.querySelectorAll('[role=menuitem]')).filter(e=>e.offsetParent!==null).map(e=>((e.innerText||'')+' | '+(e.getAttribute('aria-label')||'')).trim().slice(0,80)),
  tail: (document.body.innerText||'').slice(-600)
}))()`);
console.log('POST', JSON.stringify(post, null, 1));
await screenshot(s, '/data/workspace/chatbot-run/gemini_post_probe.png');
await send('Page.setInterceptFileChooserDialog', { enabled: false }, s);
await send('Target.closeTarget', { targetId });
process.exit(0);
