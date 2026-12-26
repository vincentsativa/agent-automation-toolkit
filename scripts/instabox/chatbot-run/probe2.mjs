import { connect, openTab, navigate, evaluate, send, sleep, closeTab } from './cdp.mjs';
await connect();

// --- GROK ---
{
  const { targetId, sessionId } = await openTab('https://grok.com/');
  await navigate(sessionId, 'https://grok.com/', 8000);
  const info = await evaluate(sessionId, `(() => ({
    editors: Array.from(document.querySelectorAll('textarea,[contenteditable="true"],div[role="textbox"]')).map(e=>({tag:e.tagName,cls:(e.className||'').toString().slice(0,40),ph:e.getAttribute('aria-label')||e.getAttribute('placeholder')||null})),
    files: Array.from(document.querySelectorAll('input[type=file]')).map(f=>({accept:f.accept,multiple:f.multiple})),
    btns: Array.from(document.querySelectorAll('button,[role=button]')).filter(b=>b.offsetParent!==null).map(b=>({t:(b.innerText||'').trim().slice(0,24),a:b.getAttribute('aria-label')})).filter(b=>b.t||b.a)
  }))()`);
  console.log('##### GROK ' + JSON.stringify(info));
  await closeTab(targetId);
}

// --- GEMINI mode picker ---
{
  const { targetId, sessionId } = await openTab('https://gemini.google.com/app');
  await navigate(sessionId, 'https://gemini.google.com/app', 8000);
  const r = await evaluate(sessionId, `(() => {
    const b = document.querySelector('[aria-label^="Open mode picker"]');
    if (!b) return 'no picker';
    b.click();
    return 'clicked';
  })()`);
  await sleep(2500);
  const menu = await evaluate(sessionId, `(() => Array.from(document.querySelectorAll('[role=menuitem],[role=option],[role=menuitemradio],button')).filter(e=>e.offsetParent!==null).map(e=>(e.innerText||'').trim()).filter(t=>t && t.length<60))()`);
  console.log('##### GEMINI MODE MENU ' + JSON.stringify(menu));
  // upload & tools menu
  const u = await evaluate(sessionId, `(() => { const b=document.querySelector('[aria-label="Upload & tools"]'); if(!b) return 'no upload'; b.click(); return 'clicked'; })()`);
  await sleep(2000);
  const umenu = await evaluate(sessionId, `(() => Array.from(document.querySelectorAll('[role=menuitem],[role=option],button,[role=button]')).filter(e=>e.offsetParent!==null).map(e=>(e.innerText||'').trim()).filter(t=>t && t.length<60))()`);
  console.log('##### GEMINI UPLOAD MENU ' + JSON.stringify(umenu));
  await closeTab(targetId);
}

// --- MUSE new side chat ---
{
  const { targetId, sessionId } = await openTab('https://muse.ai/');
  await navigate(sessionId, 'https://muse.ai/', 8000);
  const info = await evaluate(sessionId, `(() => {
    const b = Array.from(document.querySelectorAll('button,[role=button],a')).find(e=>/new side chat/i.test((e.innerText||e.getAttribute('aria-label')||'')));
    return { found: !!b, tag: b && b.tagName, text: b && (b.innerText||b.getAttribute('aria-label')), files: Array.from(document.querySelectorAll('input[type=file]')).length };
  })()`);
  console.log('##### MUSE ' + JSON.stringify(info));
  await closeTab(targetId);
}
process.exit(0);
