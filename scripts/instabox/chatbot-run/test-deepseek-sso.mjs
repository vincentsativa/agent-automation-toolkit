import { connect, openTab, navigate, evaluate, screenshot, sleep, closeTab } from './cdp.mjs';

await connect();
const { targetId, sessionId } = await openTab('https://chat.deepseek.com/sign_in');
await navigate(sessionId, 'https://chat.deepseek.com/sign_in', 6000);

// click the Google SSO button
const clicked = await evaluate(sessionId, `(() => {
  const els = Array.from(document.querySelectorAll('button,[role=button],div,a'));
  const hit = els.find(e => /log in with google/i.test(e.innerText || ''));
  if (hit) { hit.click(); return 'clicked: ' + hit.innerText.trim(); }
  return 'not found';
})()`);
console.log('CLICK:', clicked);
await sleep(6000);

// if a Google account chooser opened in a popup/new tab, list targets
const { connect: _c } = await import('./cdp.mjs');
const targets = await (await fetch('http://127.0.0.1:9222/json/list')).json();
console.log('TABS:', targets.map(t => t.url.slice(0, 120) + ' | ' + t.title).join('\n'));

// what does the deepseek tab show now?
const st = await evaluate(sessionId, `({url: location.href, title: document.title, text: (document.body?document.body.innerText:'').slice(0,600)})`);
console.log('DEEPSEEK TAB:', JSON.stringify(st, null, 1));
await screenshot(sessionId, '/data/workspace/chatbot-run/test_deepseek_sso.png');
process.exit(0);
