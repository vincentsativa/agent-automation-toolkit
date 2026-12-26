import { connect, openTab, navigate, evaluate, send, sleep } from './cdp.mjs';
await connect();
const t = await openTab('https://gemini.google.com/app');
const s = t.sessionId;
await navigate(s, 'https://gemini.google.com/app', 8000);
const dump = () => evaluate(s, `(() => {
  const items = Array.from(document.querySelectorAll('[role=menuitem],[role=menuitemradio]')).filter(e=>e.offsetParent!==null);
  return { picker: (document.querySelector('[aria-label^="Open mode picker"]')||{}).ariaLabel || null,
    items: items.map(e => ({ t: (e.innerText||'').replace(/\s+/g,' ').slice(0,40), role: e.getAttribute('role'),
      checked: e.getAttribute('aria-checked'), sel: e.getAttribute('aria-selected'),
      cls: (e.className||'').toString().slice(0,50), r: (()=>{const b=e.getBoundingClientRect();return [Math.round(b.x),Math.round(b.y),Math.round(b.width),Math.round(b.height)];})() })) };
})()`);
await evaluate(s, `(() => { const b=document.querySelector('[aria-label^="Open mode picker"]'); if(b) b.click(); })()`);
await sleep(2000);
console.log('BEFORE:', JSON.stringify(await dump(), null, 1));
// click the 3.1 Pro row via realClick on its own centre
const row = await evaluate(s, `(() => {
  const e = Array.from(document.querySelectorAll('[role=menuitem],[role=menuitemradio]')).filter(x=>x.offsetParent!==null).find(x=>/3\.1 Pro/i.test(x.innerText||''));
  if (!e) return null; const b = e.getBoundingClientRect();
  return { x: b.x + b.width/2, y: b.y + b.height/2 }; })()`);
console.log('ROW:', JSON.stringify(row));
if (row) {
  await send('Input.dispatchMouseEvent', { type:'mouseMoved', x:row.x, y:row.y }, s);
  await sleep(150);
  await send('Input.dispatchMouseEvent', { type:'mousePressed', x:row.x, y:row.y, button:'left', buttons:1, clickCount:1 }, s);
  await sleep(120);
  await send('Input.dispatchMouseEvent', { type:'mouseReleased', x:row.x, y:row.y, button:'left', buttons:0, clickCount:1 }, s);
}
await sleep(2500);
console.log('AFTER:', JSON.stringify(await dump(), null, 1));
process.exit(0);
