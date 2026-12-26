import { connect, openTab, navigate, evaluate, send, sleep } from './cdp.mjs';
await connect();
const t = await openTab('https://gemini.google.com/app');
const s = t.sessionId;
await navigate(s, 'https://gemini.google.com/app', 8000);

const clickRow = async (re) => {
  const row = await evaluate(s, `(() => {
    const e = Array.from(document.querySelectorAll('[role=menuitem],[role=menuitemradio]')).filter(x=>x.offsetParent!==null).find(x=>new RegExp(${JSON.stringify(re)},'i').test(x.innerText||''));
    if (!e) return null; const b = e.getBoundingClientRect();
    return { x: b.x + b.width/2, y: b.y + b.height/2, t: (e.innerText||'').replace(/\s+/g,' ').slice(0,40) }; })()`);
  if (!row) return null;
  await send('Input.dispatchMouseEvent', { type:'mouseMoved', x:row.x, y:row.y }, s);
  await sleep(120);
  await send('Input.dispatchMouseEvent', { type:'mousePressed', x:row.x, y:row.y, button:'left', buttons:1, clickCount:1 }, s);
  await sleep(100);
  await send('Input.dispatchMouseEvent', { type:'mouseReleased', x:row.x, y:row.y, button:'left', buttons:0, clickCount:1 }, s);
  await sleep(1500);
  return row.t;
};
const openPicker = async () => { await evaluate(s, `(() => { const b=document.querySelector('[aria-label^="Open mode picker"]'); if(b) b.click(); })()`); await sleep(1800); };
const state = () => evaluate(s, `(() => {
  const items = Array.from(document.querySelectorAll('[role=menuitem],[role=menuitemradio]')).filter(e=>e.offsetParent!==null);
  return { picker: (document.querySelector('[aria-label^="Open mode picker"]')||{}).ariaLabel || null,
    items: items.map(e => ({ t:(e.innerText||'').replace(/\s+/g,' ').slice(0,32), cls:(e.className||'').toString().slice(0,40) })) };
})()`);

await openPicker();
console.log('pro click:', await clickRow('3\.1 Pro'));
await openPicker();
console.log('AFTER PRO:', JSON.stringify(await state()));
console.log('thinking click:', await clickRow('Thinking level'));
console.log('SUBMENU:', JSON.stringify(await state()));
console.log('high click:', await clickRow('^High|High\b'));
console.log('FINAL PICKER:', await evaluate(s, `(() => { const b=document.querySelector('[aria-label^="Open mode picker"]'); return b? b.getAttribute('aria-label'):'none'; })()`));
await openPicker();
console.log('FINAL STATE:', JSON.stringify(await state()));
process.exit(0);
