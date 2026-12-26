import { connect, send, openTab, navigate, evaluate, sleep, screenshot } from '/data/workspace/chatbot-run/cdp.mjs';
import fs from 'node:fs';
const FOLDER = '/data/home/Desktop/PANEL 2026-12-01';
const files = fs.readdirSync(FOLDER).filter(f=>/^outline\d.*\.txt$/i.test(f)).sort().map(f=>FOLDER+'/'+f);
await connect();
const { targetId, sessionId } = await openTab('https://gemini.google.com/app');
await navigate(sessionId, 'https://gemini.google.com/app', 9000);
const s = sessionId;
const opened = await evaluate(s, `(() => { const b = document.querySelector('[aria-label^="Upload & tools"]'); if(!b) return false; b.click(); return true; })()`);
await sleep(2000);
const info = await evaluate(s, `(() => [...document.querySelectorAll('input[type=file]')].map((i,idx)=>({idx, cls:i.className, accept:(i.accept||'').slice(0,40), parentTestId:i.parentElement && i.parentElement.getAttribute('data-test-id'), visible:i.offsetParent!==null})))()`);
console.log('OPENED', opened, JSON.stringify(info));
const { root } = await send('DOM.getDocument', { depth: 0 }, s);
const { nodeIds } = await send('DOM.querySelectorAll', { nodeId: root.nodeId, selector: 'input[type=file]' }, s);
for (let i = 0; i < nodeIds.length; i++) {
  const meta = info[i] || {};
  if (!/\.txt/.test(meta.accept || '')) { console.log('SKIP', i, meta.accept); continue; }
  try {
    await send('DOM.setFileInputFiles', { files, nodeId: nodeIds[i] }, s);
    await sleep(6000);
    const st = await evaluate(s, `(() => { const t=document.body.innerText||''; return {chips:(t.match(/outline\d/gi)||[]).length, tail:t.slice(-250)}; })()`);
    console.log('SET', i, JSON.stringify(st));
    if (st.chips >= 3) break;
  } catch(e) { console.log('ERR', i, String(e).slice(0,150)); }
}
await screenshot(s, '/data/workspace/chatbot-run/gemini_direct2_probe.png');
await send('Target.closeTarget', { targetId });
process.exit(0);
