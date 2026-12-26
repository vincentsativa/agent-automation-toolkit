import { connect, openTab, navigate, evaluate, send, sleep, waitEvent, closeTab } from './cdp.mjs';
await connect();
const files = ['/data/workspace/chatbot-run/test-input/outline1-test1.txt','/data/workspace/chatbot-run/test-input/outline2-test2.txt','/data/workspace/chatbot-run/test-input/outline3-test3.txt'];

// ---- GEMINI: real click on the menu row ----
{
  const t = await openTab('https://gemini.google.com/app');
  const s = t.sessionId;
  await navigate(s, 'https://gemini.google.com/app', 8000);
  const btn = await evaluate(s, `(() => { const b=document.querySelector('[aria-label="Upload & tools"]'); if(!b) return false; b.click(); return true; })()`);
  await sleep(2200);
  await send('Page.setInterceptFileChooserDialog', { enabled: true }, s);
  const chooser = waitEvent('Page.fileChooserOpened', s, 20000);
  const row = await evaluate(s, `(() => {
    const e = Array.from(document.querySelectorAll('button[role=menuitem]')).filter(x=>x.offsetParent!==null).find(x=>/upload file/i.test(x.innerText||''));
    if(!e) return null; const b=e.getBoundingClientRect(); return {x:b.x+b.width/2,y:b.y+b.height/2,t:e.innerText.trim()}; })()`);
  if (row) {
    await send('Input.dispatchMouseEvent', { type:'mouseMoved', x:row.x, y:row.y }, s);
    await sleep(120);
    await send('Input.dispatchMouseEvent', { type:'mousePressed', x:row.x, y:row.y, button:'left', buttons:1, clickCount:1 }, s);
    await sleep(100);
    await send('Input.dispatchMouseEvent', { type:'mouseReleased', x:row.x, y:row.y, button:'left', buttons:0, clickCount:1 }, s);
  }
  const ev = await chooser;
  console.log('GEMINI btn=', btn, 'row=', JSON.stringify(row), 'chooser=', JSON.stringify(ev));
  if (ev) {
    await send('DOM.setFileInputFiles', { files, backendNodeId: ev.backendNodeId }, s);
    await send('Page.setInterceptFileChooserDialog', { enabled: false }, s);
    await sleep(8000);
    console.log('GEMINI after upload, tail:', (await evaluate(s, `(document.body.innerText||'').slice(-400)`)));
  }
  await closeTab(t.targetId);
}

// ---- DEEPSEEK: find attach + send controls ----
{
  const t = await openTab('https://chat.deepseek.com/');
  const s = t.sessionId;
  await navigate(s, 'https://chat.deepseek.com/', 9000);
  const info = await evaluate(s, `(() => ({
    url: location.href,
    inputs: Array.from(document.querySelectorAll('input[type=file]')).map(f=>({accept:f.accept,multiple:f.multiple})),
    editors: Array.from(document.querySelectorAll('textarea,[contenteditable="true"]')).map(e=>({tag:e.tagName,id:e.id||null,ph:e.getAttribute('placeholder')||null})),
    btns: Array.from(document.querySelectorAll('button,[role=button]')).filter(b=>b.offsetParent!==null).map(b=>({t:(b.innerText||'').trim().slice(0,20),a:b.getAttribute('aria-label')})).filter(b=>b.t||b.a)
  }))()`);
  console.log('DEEPSEEK:', JSON.stringify(info));
  await closeTab(t.targetId);
}
process.exit(0);
