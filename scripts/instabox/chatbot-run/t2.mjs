import { connect, openTab, navigate, evaluate, screenshot, send, sleep } from './cdp.mjs';

await connect();
const { targetId, sessionId } = await openTab('https://chat.deepseek.com/sign_in');
await navigate(sessionId, 'https://chat.deepseek.com/sign_in', 5000);

const box = await evaluate(sessionId, `(() => {
  const els = Array.from(document.querySelectorAll('div,button,a,span'));
  const hit = els.find(e => (e.innerText||'').trim() === 'Log in with Google' || /^Log in with Google$/i.test((e.innerText||'').trim()));
  if (!hit) return null;
  const r = hit.getBoundingClientRect();
  return { x: r.x + r.width/2, y: r.y + r.height/2, w: r.width, h: r.height, tag: hit.tagName };
})()`);
console.log('BOX:', JSON.stringify(box));
if (box) {
  await send('Input.dispatchMouseEvent', { type: 'mouseMoved', x: box.x, y: box.y }, sessionId);
  await send('Input.dispatchMouseEvent', { type: 'mousePressed', x: box.x, y: box.y, button: 'left', clickCount: 1 }, sessionId);
  await send('Input.dispatchMouseEvent', { type: 'mouseReleased', x: box.x, y: box.y, button: 'left', clickCount: 1 }, sessionId);
}
await sleep(8000);
const targets = await (await fetch('http://127.0.0.1:9222/json/list')).json();
console.log('TABS:\n' + targets.map(t => t.url.slice(0, 160) + ' | ' + t.title).join('\n'));
console.log('DEEPSEEK:', JSON.stringify(await evaluate(sessionId, `({url:location.href,text:(document.body?document.body.innerText:'').slice(0,400)})`)));
await screenshot(sessionId, '/data/workspace/chatbot-run/test_deepseek_sso2.png');
process.exit(0);
