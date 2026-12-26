import { connect, openTab, navigate, evaluate, send, sleep, closeTab } from './cdp.mjs';
await connect();
const t = await openTab('https://gemini.google.com/app');
const s = t.sessionId;
await navigate(s, 'https://gemini.google.com/app', 8000);
console.log('inputs before:', await evaluate(s, `document.querySelectorAll('input[type=file]').length`));
console.log('btn click:', await evaluate(s, `(() => { const b=document.querySelector('[aria-label="Upload & tools"]'); if(!b) return 'no btn'; b.click(); return 'ok'; })()`));
await sleep(2500);
const info = await evaluate(s, `(() => Array.from(document.querySelectorAll('input[type=file]')).map((f,i)=>({i, accept:f.accept, multiple:f.multiple, hidden:f.offsetParent===null})))()`);
console.log('inputs after:', JSON.stringify(info));
const { root } = await send('DOM.getDocument', { depth: 0 }, s);
const { nodeIds } = await send('DOM.querySelectorAll', { nodeId: root.nodeId, selector: 'input[type=file]' }, s);
console.log('nodeIds:', JSON.stringify(nodeIds));
const files = ['/data/workspace/chatbot-run/test-input/outline1-test1.txt','/data/workspace/chatbot-run/test-input/outline2-test2.txt','/data/workspace/chatbot-run/test-input/outline3-test3.txt'];
for (const id of nodeIds) {
  try {
    await send('DOM.setFileInputFiles', { files, nodeId: id }, s);
    console.log('set on node', id);
  } catch (e) { console.log('fail node', id, e.message.slice(0,80)); }
}
await sleep(8000);
const txt = await evaluate(s, `(document.body.innerText||'').slice(-600)`);
console.log('TAIL:', txt);
process.exit(0);
