import { connect, openTab, navigate, evaluate, send, sleep } from './cdp.mjs';
await connect();
const t = await openTab('https://gemini.google.com/app');
await navigate(t.sessionId, 'https://gemini.google.com/app', 7000);
const p = await evaluate(t.sessionId, `(() => {
  const e = document.querySelector('[aria-label^="Open mode picker"]');
  if (!e) return null;
  const r = e.getBoundingClientRect();
  return { x: r.x + r.width/2, y: r.y + r.height/2 };
})()`);
console.log('P =', JSON.stringify(p));
try {
  const res = await send('Input.dispatchMouseEvent', { type: 'mouseMoved', x: p.x, y: p.y }, t.sessionId);
  console.log('MOVED OK', JSON.stringify(res));
} catch (e) { console.log('MOVE ERR', e.message); }
process.exit(0);
