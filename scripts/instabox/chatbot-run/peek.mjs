import { connect, send, sleep } from './cdp.mjs';
await connect();
const tabs = await (await fetch('http://127.0.0.1:9222/json/list')).json();
for (const t of tabs.filter(x => x.type === 'page')) {
  if (!/grok|deepseek/.test(t.url)) continue;
  const { sessionId } = await send('Target.attachToTarget', { targetId: t.id, flatten: true });
  await send('Runtime.enable', {}, sessionId);
  await sleep(300);
  const r = await send('Runtime.evaluate', { expression: 'document.body.innerText.slice(-1200)', returnByValue: true }, sessionId);
  console.log('=====', t.url.slice(0, 90));
  console.log(r.result.value || '');
}
process.exit(0);
