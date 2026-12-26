import { connect, openTab, navigate, evaluate, screenshot, closeTab } from './cdp.mjs';

const sites = [
  ['chatgpt', 'https://chatgpt.com/'],
  ['deepseek', 'https://chat.deepseek.com/'],
  ['muse', 'https://muse.ai/'],
  ['grok', 'https://grok.com/'],
];

await connect();
for (const [name, url] of sites) {
  const { targetId, sessionId } = await openTab(url);
  await navigate(sessionId, url, 9000);
  const st = await evaluate(sessionId, `(() => {
    const t = document.body ? document.body.innerText : '';
    const btns = Array.from(document.querySelectorAll('button,[role=button],a')).map(b => ((b.innerText||b.getAttribute('aria-label')||'').trim())).filter(Boolean);
    return { url: location.href, title: document.title, chars: t.length,
             text: t.slice(0,700),
             pw: !!document.querySelector('input[type=password]'),
             buttons: [...new Set(btns)].slice(0,60) };
  })()`);
  await screenshot(sessionId, `/data/workspace/chatbot-run/test_${name}.png`);
  console.log('===== ' + name + ' =====');
  console.log(JSON.stringify(st, null, 1));
  await closeTab(targetId);
}
process.exit(0);
