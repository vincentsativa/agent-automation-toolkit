import { connect, openTab, navigate, evaluate, sleep, closeTab } from './cdp.mjs';
await connect();
const t = await openTab('https://chat.deepseek.com/');
const s = t.sessionId;
await navigate(s, 'https://chat.deepseek.com/', 9000);
const info = await evaluate(s, `(() => ({
  url: location.href,
  inputs: Array.from(document.querySelectorAll('input[type=file]')).map(f=>({accept:f.accept,multiple:f.multiple,hidden:f.offsetParent===null})),
  editors: Array.from(document.querySelectorAll('textarea,[contenteditable="true"]')).map(e=>({tag:e.tagName,id:e.id||null,ph:e.getAttribute('placeholder')||null})),
  btns: Array.from(document.querySelectorAll('button,[role=button],div[role=button]')).filter(b=>b.offsetParent!==null).map(b=>({t:(b.innerText||'').trim().slice(0,18),a:b.getAttribute('aria-label'),cls:(b.className||'').toString().slice(0,30)})).filter(b=>b.t||b.a)
}))()`);
console.log('DEEPSEEK:', JSON.stringify(info, null, 1));
await closeTab(t.targetId);
process.exit(0);
