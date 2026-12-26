import { connect, openTab, navigate, evaluate, send, sleep, waitEvent } from './cdp.mjs';
await connect();
const t = await openTab('https://gemini.google.com/app');
const s = t.sessionId;
await navigate(s, 'https://gemini.google.com/app', 8000);
await evaluate(s, `(() => { const b=document.querySelector('[aria-label="Upload & tools"]'); if(b) b.click(); })()`);
await sleep(2000);
const menu = await evaluate(s, `(() => Array.from(document.querySelectorAll('[role=menuitem],[role=option],button,[role=button]')).filter(e=>e.offsetParent!==null).map(e=>({r:e.getAttribute('role'),t:(e.innerText||'').replace(/\s+/g,' ').slice(0,30),tag:e.tagName})).filter(x=>x.t))()`);
console.log('TOOLS MENU:', JSON.stringify(menu));
const inputs = await evaluate(s, `(document.querySelectorAll('input[type=file]').length)`);
console.log('file inputs now:', inputs);
await send('Page.setInterceptFileChooserDialog', { enabled: true }, s);
const opened = waitEvent('Page.fileChooserOpened', s, 12000);
const row = await evaluate(s, `(() => {
  const e = Array.from(document.querySelectorAll('[role=menuitem],[role=option],button,[role=button],div,span')).filter(x=>x.offsetParent!==null).find(x=>/^upload files$/i.test((x.innerText||'').trim()));
  if(!e) return null; const b=e.getBoundingClientRect(); return {x:b.x+b.width/2,y:b.y+b.height/2,tag:e.tagName}; })()`);
console.log('ROW:', JSON.stringify(row));
if (row) {
  await send('Input.dispatchMouseEvent', { type:'mouseMoved', x:row.x, y:row.y }, s);
  await sleep(120);
  await send('Input.dispatchMouseEvent', { type:'mousePressed', x:row.x, y:row.y, button:'left', buttons:1, clickCount:1 }, s);
  await sleep(100);
  await send('Input.dispatchMouseEvent', { type:'mouseReleased', x:row.x, y:row.y, button:'left', buttons:0, clickCount:1 }, s);
}
const ev = await opened;
console.log('CHOOSER EVENT:', JSON.stringify(ev));
console.log('file inputs after:', await evaluate(s, `(document.querySelectorAll('input[type=file]').length)`));
process.exit(0);
