import { connect, openTab, navigate, evaluate, screenshot, send, sleep } from './cdp.mjs';
await connect();
const { targetId, sessionId } = await openTab('https://chat.deepseek.com/sign_in');
await navigate(sessionId, 'https://chat.deepseek.com/sign_in', 5000);

const cands = await evaluate(sessionId, `(() => {
  const out = [];
  for (const e of document.querySelectorAll('*')) {
    const txt = (e.innerText || '').trim();
    if (!/^log in with google$/i.test(txt)) continue;
    if (e.querySelector('*') && e.children.length && (e.children[0].innerText||'').trim() === txt) continue;
    const r = e.getBoundingClientRect();
    const cs = getComputedStyle(e);
    out.push({ tag: e.tagName, cls: (e.className||'').toString().slice(0,40), x: Math.round(r.x+r.width/2), y: Math.round(r.y+r.height/2), w: Math.round(r.width), h: Math.round(r.height), cursor: cs.cursor, role: e.getAttribute('role'), inView: r.top>=0 && r.bottom<=innerHeight });
  }
  return out;
})()`);
console.log('CANDIDATES:', JSON.stringify(cands, null, 1));

const target = (cands || []).filter(c => c.inView).sort((a,b) => a.w*a.h - b.w*b.h)[0];
console.log('CHOSEN:', JSON.stringify(target));
if (target) {
  await send('Input.dispatchMouseEvent', { type: 'mouseMoved', x: target.x, y: target.y }, sessionId);
  await sleep(200);
  await send('Input.dispatchMouseEvent', { type: 'mousePressed', x: target.x, y: target.y, button: 'left', buttons: 1, clickCount: 1 }, sessionId);
  await sleep(120);
  await send('Input.dispatchMouseEvent', { type: 'mouseReleased', x: target.x, y: target.y, button: 'left', buttons: 0, clickCount: 1 }, sessionId);
}
await sleep(9000);
const tabs = await (await fetch('http://127.0.0.1:9222/json/list')).json();
console.log('TABS:\n' + tabs.filter(t=>t.type==='page').map(t => t.url.slice(0,100) + ' | ' + t.title).join('\n'));
console.log('DS:', JSON.stringify(await evaluate(sessionId, `({url:location.href,text:(document.body?document.body.innerText:'').slice(0,300)})`)));
await screenshot(sessionId, '/data/workspace/chatbot-run/ds_try4.png');
process.exit(0);
