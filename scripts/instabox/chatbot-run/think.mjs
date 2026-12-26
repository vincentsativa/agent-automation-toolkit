import { connect, openTab, navigate, evaluate, send, sleep, closeTab } from './cdp.mjs';

await connect();
const t = await openTab('https://chatgpt.com/');
const s = t.sessionId;
await navigate(s, 'https://chatgpt.com/', 9000);

const DUMP = `(() => {
  const els = Array.from(document.querySelectorAll('button,[role=button],div[role=button],span')).filter(e => e.offsetParent !== null);
  const mine = els.filter(e => (e.innerText || '').trim() === 'Think');
  return mine.map(e => ({
    tag: e.tagName,
    cls: (e.className || '').toString().slice(0, 70),
    pressed: e.getAttribute('aria-pressed'),
    state: e.getAttribute('data-state'),
    aria: e.getAttribute('aria-label'),
    html: e.outerHTML.slice(0, 200)
  }));
})()`;

const before = await evaluate(s, DUMP);
console.log('BEFORE:', JSON.stringify(before, null, 1));

const box = await evaluate(s, `(() => {
  const e = Array.from(document.querySelectorAll('button,[role=button],div[role=button]')).filter(x => x.offsetParent !== null).find(x => (x.innerText || '').trim() === 'Think');
  if (!e) return null;
  const r = e.getBoundingClientRect();
  return { x: r.x + r.width / 2, y: r.y + r.height / 2 };
})()`);
console.log('BOX:', JSON.stringify(box));

if (box) {
  await send('Input.dispatchMouseEvent', { type: 'mouseMoved', x: box.x, y: box.y }, s);
  await sleep(120);
  await send('Input.dispatchMouseEvent', { type: 'mousePressed', x: box.x, y: box.y, button: 'left', buttons: 1, clickCount: 1 }, s);
  await sleep(100);
  await send('Input.dispatchMouseEvent', { type: 'mouseReleased', x: box.x, y: box.y, button: 'left', buttons: 0, clickCount: 1 }, s);
  await sleep(2500);
}

const after = await evaluate(s, DUMP);
console.log('AFTER:', JSON.stringify(after, null, 1));
await closeTab(t.targetId);
process.exit(0);
