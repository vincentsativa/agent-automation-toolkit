import { connect, openTab, navigate, evaluate, send, sleep } from './cdp.mjs';
await connect();
const t = await openTab('https://gemini.google.com/app');
await navigate(t.sessionId, 'https://gemini.google.com/app', 8000);
async function clickSmallest(pats) {
  const p = await evaluate(t.sessionId, `(() => {
    const pats = ${JSON.stringify(pats)};
    const els = Array.from(document.querySelectorAll('button,[role=button],[role=menuitem],[role=option],[role=menuitemradio],li,div,span'));
    const hits = [];
    for (const e of els) {
      if (e.offsetParent === null) continue;
      const t = ((e.innerText||'') + ' ' + (e.getAttribute('aria-label')||'')).trim();
      if (!t || t.length > 120) continue;
      if (pats.some(p => t.toLowerCase().includes(p.toLowerCase()))) {
        const r = e.getBoundingClientRect();
        hits.push({ x: r.x+r.width/2, y: r.y+r.height/2, a: r.width*r.height, text: t.slice(0,50) });
      }
    }
    hits.sort((a,b)=>a.a-b.a);
    return hits[0] || null;
  })()`);
  if (!p) return null;
  await send('Input.dispatchMouseEvent', { type:'mouseMoved', x:p.x, y:p.y }, t.sessionId);
  await send('Input.dispatchMouseEvent', { type:'mousePressed', x:p.x, y:p.y, button:'left', buttons:1, clickCount:1 }, t.sessionId);
  await send('Input.dispatchMouseEvent', { type:'mouseReleased', x:p.x, y:p.y, button:'left', buttons:0, clickCount:1 }, t.sessionId);
  return p.text;
}
console.log('picker:', await evaluate(t.sessionId, `(() => { const b=document.querySelector('[aria-label^="Open mode picker"]'); if(b) {b.click(); return b.getAttribute('aria-label');} return 'none'; })()`));
await sleep(2000);
const items = await evaluate(t.sessionId, `(() => Array.from(document.querySelectorAll('[role=menuitem],[role=menuitemradio],[role=option]')).filter(e=>e.offsetParent!==null).map(e=>({r:e.getAttribute('role'), t:(e.innerText||'').trim().slice(0,60)})))()`);
console.log('MENUITEMS:', JSON.stringify(items, null, 1));
console.log('clicked:', await clickSmallest(['3.1 Pro']));
await sleep(2000);
// reopen picker, click Thinking level
await evaluate(t.sessionId, `(() => { const b=document.querySelector('[aria-label^="Open mode picker"]'); if(b) b.click(); })()`);
await sleep(1500);
console.log('clicked thinking:', await clickSmallest(['Thinking level']));
await sleep(2000);
const sub = await evaluate(t.sessionId, `(() => Array.from(document.querySelectorAll('[role=menuitem],[role=menuitemradio],[role=option],[role=radio]')).filter(e=>e.offsetParent!==null).map(e=>({r:e.getAttribute('role'), t:(e.innerText||'').trim().slice(0,60)})))()`);
console.log('SUBMENU:', JSON.stringify(sub, null, 1));
const label = await evaluate(t.sessionId, `(() => { const b=document.querySelector('[aria-label^="Open mode picker"]'); return b? b.getAttribute('aria-label'):'none'; })()`);
console.log('PICKER LABEL NOW:', label);
process.exit(0);
