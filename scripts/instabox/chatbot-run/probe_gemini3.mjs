import { connect, send, openTab, navigate, evaluate, sleep, screenshot } from '/data/workspace/chatbot-run/cdp.mjs';
import fs from 'node:fs';
const FOLDER = '/data/home/Desktop/PANEL 2026-12-01';
const files = fs.readdirSync(FOLDER).filter(f=>/^outline\d.*\.txt$/i.test(f)).sort().map(f=>FOLDER+'/'+f);
console.log('FILES', files);
await connect();
const { targetId, sessionId } = await openTab('https://gemini.google.com/app');
await navigate(sessionId, 'https://gemini.google.com/app', 9000);
const s = sessionId;
const before = await evaluate(s, `(() => ({chips:(document.body.innerText.match(/outline\d/gi)||[]).length}))()`);
console.log('BEFORE', before);

// try each txt-accept input directly
const { root } = await send('DOM.getDocument', { depth: 0 }, s);
const { nodeIds } = await send('DOM.querySelectorAll', { nodeId: root.nodeId, selector: 'input[type=file]' }, s);
console.log('INPUT NODES', nodeIds.length);
for (let i = 0; i < nodeIds.length; i++) {
  try {
    await send('DOM.setFileInputFiles', { files, nodeId: nodeIds[i] }, s);
    await sleep(5000);
    const st = await evaluate(s, `(() => {
      const t = document.body.innerText||'';
      return {i:${i}, chips:(t.match(/outline\d/gi)||[]).length, tail:t.slice(-300)};
    })()`);
    console.log('SET', JSON.stringify(st));
    if (st.chips >= 3) break;
  } catch (e) { console.log('ERR', i, String(e).slice(0,200)); }
}
await screenshot(s, '/data/workspace/chatbot-run/gemini_direct_probe.png');
await send('Target.closeTarget', { targetId });
process.exit(0);
