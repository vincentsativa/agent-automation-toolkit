import { connect, openTab, navigate, evaluate, send, sleep, closeTab } from './cdp.mjs';
await connect();
const sites = [
  ['gemini', 'https://gemini.google.com/app'],
  ['chatgpt', 'https://chatgpt.com/'],
  ['muse', 'https://muse.ai/'],
  ['grok', 'https://grok.com/'],
];
for (const [name, url] of sites) {
  const { targetId, sessionId } = await openTab(url);
  await navigate(sessionId, url, 8000);
  const info = await evaluate(sessionId, `(() => {
    const eds = Array.from(document.querySelectorAll('textarea,[contenteditable="true"],div[role="textbox"]'));
    const files = Array.from(document.querySelectorAll('input[type=file]')).map(f => ({accept: f.accept, multiple: f.multiple, hidden: f.offsetParent===null}));
    const btns = Array.from(document.querySelectorAll('button,[role=button]')).map(b => ({
      t: (b.innerText||'').trim().slice(0,28), a: b.getAttribute('aria-label'), id: b.id||null,
      dl: b.getAttribute('data-testid') || null, vis: b.offsetParent!==null
    })).filter(b => b.vis && (b.t || b.a));
    return {
      editors: eds.map(e => ({tag:e.tagName, id:e.id||null, cls:(e.className||'').toString().slice(0,45), role:e.getAttribute('role'), ph:e.getAttribute('aria-label')||e.getAttribute('data-placeholder')||null})),
      files, btns
    };
  })()`);
  console.log('##### ' + name);
  console.log(JSON.stringify(info));
  await closeTab(targetId);
}
process.exit(0);
