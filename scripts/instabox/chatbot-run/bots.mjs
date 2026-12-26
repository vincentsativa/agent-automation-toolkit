// Article-outline chatbot panel runner.
// usage: node bots.mjs <inputFolder>
// Reads the prompt from prompt.txt in the folder, attaches every outline*.txt in the
// folder, drives the logged-in Chrome profile over CDP, writes one .md per bot plus
// status.json into out/<stamp>/.
import { connect, send, openTab, navigate, evaluate, screenshot, sleep, waitEvent } from './cdp.mjs';
import fs from 'node:fs';
import path from 'node:path';
import { spawn, spawnSync } from 'node:child_process';

const FOLDER = process.argv[2];
if (!FOLDER) { console.error('usage: node bots.mjs <inputFolder>'); process.exit(2); }

const RUN = '/data/workspace/chatbot-run';
const CHROME_PROFILE = '/data/workspace/chrome-cdp-profile';

// Chrome reopens every tab it had at the last shutdown, and Default/Sessions keeps that
// restore data across runs, so the panel added five tabs to the window every day and none
// of them ever disappeared. Two guards stop it: the restored tabs are closed before any bot
// tab is opened, and the session files are deleted once Chrome has exited.
const SESSION_DIRS = [
  path.join(CHROME_PROFILE, 'Default', 'Sessions'),
  path.join(CHROME_PROFILE, 'Default', 'Sessions_Encrypted'), // Chrome 156 writes the live store here
];

function clearSessionStore() {
  const doomed = [
    path.join(CHROME_PROFILE, 'Default', 'Current Session'), // pre-2019 names, still read on old profiles
    path.join(CHROME_PROFILE, 'Default', 'Current Tabs'),
  ];
  for (const d of SESSION_DIRS) {
    try {
      for (const f of fs.readdirSync(d)) {
        if (/^(Session|Tabs)_/.test(f)) doomed.push(path.join(d, f));
      }
    } catch {}
  }
  let removed = 0;
  for (const f of doomed) {
    try {
      if (fs.existsSync(f)) { fs.rmSync(f, { force: true }); removed++; }
    } catch {}
  }
  return removed;
}

function setNoRestore() {
  const prefsPath = path.join(CHROME_PROFILE, 'Default', 'Preferences');
  try {
    const prefs = JSON.parse(fs.readFileSync(prefsPath, 'utf8'));
    prefs.session = prefs.session || {};
    prefs.session.restore_on_startup = 5; // 5 = open the new tab page, never the last session
    prefs.profile = prefs.profile || {};
    prefs.profile.exit_type = 'Normal';
    prefs.profile.exited_cleanly = true;
    fs.writeFileSync(prefsPath, JSON.stringify(prefs));
  } catch {}
}

function chromePids() {
  const r = spawnSync('pgrep', ['-f', 'user-data-dir=' + CHROME_PROFILE], { encoding: 'utf8', timeout: 15000 });
  return (r.stdout || '').trim();
}

async function closeRestoredTabs() {
  let closed = 0;
  try {
    const { targetInfos } = await send('Target.getTargets');
    const pages = (targetInfos || []).filter((t) => t.type === 'page' || t.type === 'tab');
    // Closing the only page would quit Chrome, so make sure one blank tab survives first.
    let keep = pages.find((t) => t.url === 'about:blank');
    if (!keep) keep = { targetId: (await send('Target.createTarget', { url: 'about:blank' })).targetId };
    for (const t of pages) {
      if (t.targetId === keep.targetId) continue;
      try { await send('Target.closeTarget', { targetId: t.targetId }); closed++; } catch {}
    }
  } catch {}
  return closed;
}

// ---------- shutdown ----------
// The browser is launched detached, so it outlives this process unless it is closed.
// closeChrome() asks it to quit; killChromeSync() runs on every exit path (fatal error,
// bad folder, timeout kill) so a dead run cannot leave Chrome sitting on the box.
function killChromeSync() {
  try { spawnSync('pkill', ['-f', 'user-data-dir=' + CHROME_PROFILE], { timeout: 15000 }); } catch {}
}
process.on('exit', killChromeSync);

async function closeChrome() {
  try { await send('Browser.close'); } catch {}
  for (let i = 0; i < 24; i++) {
    try { await fetch('http://127.0.0.1:9222/json/version'); } catch { break; }
    await sleep(250);
  }
  for (let i = 0; i < 20 && chromePids(); i++) await sleep(250);
  killChromeSync();
  // Chrome writes Default/Sessions on the way out; delete it once the process is gone so the
  // next launch starts on about:blank instead of every panel tab from every earlier run.
  const cleared = clearSessionStore();
  setNoRestore();
  return cleared;
}
const stamp = new Date().toISOString().replace(/[:.]/g, '-').slice(0, 19);
const OUT = path.join(RUN, 'out', stamp);
fs.mkdirSync(OUT, { recursive: true });

const promptPath = path.join(FOLDER, 'prompt.txt');
const PROMPT = fs.readFileSync(promptPath, 'utf8').trim();
const outlines = fs.readdirSync(FOLDER)
  .filter((f) => /^outline\d.*\.txt$/i.test(f))
  .sort()
  .map((f) => path.join(FOLDER, f));

const status = { stamp, folder: FOLDER, prompt_chars: PROMPT.length, attachments: outlines.map((p) => path.basename(p)), bots: {}, done: false };
const statusFile = path.join(OUT, 'status.json');
const writeStatus = () => fs.writeFileSync(statusFile, JSON.stringify(status, null, 1));
writeStatus();

if (outlines.length !== 3) {
  status.fatal = `expected 3 outline files, found ${outlines.length}`;
  writeStatus();
  console.error(status.fatal);
  process.exit(3);
}

// ---------- chrome ----------
async function ensureChrome() {
  try {
    const r = await fetch('http://127.0.0.1:9222/json/version');
    if (r.ok) return (await r.json()).Browser;
  } catch {}
  setNoRestore();
  const child = spawn('google-chrome', [
    '--remote-debugging-port=9222', '--remote-allow-origins=*',
    '--user-data-dir=' + CHROME_PROFILE, '--profile-directory=Default',
    '--no-first-run', '--no-default-browser-check', '--disable-popup-blocking',
    '--start-maximized', 'about:blank',
  ], { detached: true, stdio: 'ignore', env: { ...process.env, DISPLAY: ':1' } });
  child.unref();
  for (let i = 0; i < 40; i++) {
    await sleep(1500);
    try {
      const r = await fetch('http://127.0.0.1:9222/json/version');
      if (r.ok) return (await r.json()).Browser;
    } catch {}
  }
  throw new Error('chrome did not expose CDP on 9222');
}

// ---------- generic helpers ----------
async function clickSelector(sessionId, selector) {
  const p = await evaluate(sessionId, `(() => {
    const e = document.querySelector(${JSON.stringify(selector)});
    if (!e) return null;
    e.scrollIntoView({block:'center'});
    const r = e.getBoundingClientRect();
    return { x: r.x + r.width/2, y: r.y + r.height/2 };
  })()`);
  if (!p || typeof p.x !== 'number') return false;
  await realClick(sessionId, p.x, p.y);
  return true;
}

async function realClick(sessionId, x, y) {
  await send('Input.dispatchMouseEvent', { type: 'mouseMoved', x, y }, sessionId);
  await sleep(80);
  await send('Input.dispatchMouseEvent', { type: 'mousePressed', x, y, button: 'left', buttons: 1, clickCount: 1 }, sessionId);
  await sleep(60);
  await send('Input.dispatchMouseEvent', { type: 'mouseReleased', x, y, button: 'left', buttons: 0, clickCount: 1 }, sessionId);
}

// click the first visible element whose trimmed text or aria-label matches
async function clickByText(sessionId, patterns, { exact = false } = {}) {
  const p = await evaluate(sessionId, `(() => {
    const pats = ${JSON.stringify(patterns.map(String))};
    const exact = ${exact ? 'true' : 'false'};
    const els = Array.from(document.querySelectorAll('button,[role=button],[role=menuitem],[role=option],[role=menuitemradio],[role=radio],a,li,div,span'));
    const hits = [];
    for (const e of els) {
      if (e.offsetParent === null) continue;
      const t = ((e.innerText || '') + ' ' + (e.getAttribute('aria-label') || '')).trim();
      if (!t || t.length > 120) continue;
      const hit = pats.some((p) => exact ? t === p : t.toLowerCase().includes(p.toLowerCase()));
      if (hit) {
        const r = e.getBoundingClientRect();
        hits.push({ x: r.x + r.width / 2, y: r.y + r.height / 2, area: r.width * r.height, text: t.slice(0, 60) });
      }
    }
    hits.sort((a, b) => a.area - b.area);
    return hits[0] || null;
  })()`);
  if (!p || typeof p.x !== 'number') return null;
  await realClick(sessionId, p.x, p.y);
  return p.text.replace(/\s+/g, ' ');
}

async function typeInto(sessionId, selector, text) {
  const candidates = selector.split(',').map((x) => x.trim()).concat([
    'textarea', 'div[contenteditable="true"]', 'div[role="textbox"]', '[contenteditable="true"]',
  ]);
  let used = null;
  for (const cand of candidates) {
    const ok = await clickSelector(sessionId, cand);
    if (!ok) continue;
    await sleep(400);
    const focused = await evaluate(sessionId, `(() => {
      const a = document.activeElement;
      if (!a) return false;
      return a.tagName === 'TEXTAREA' || a.tagName === 'INPUT' || a.isContentEditable === true;
    })()`);
    if (focused) { used = cand; break; }
  }
  if (!used) throw new Error('no focusable editor found for: ' + selector);
  await send('Input.insertText', { text }, sessionId);
  await sleep(700);
  const typed = await evaluate(sessionId, `(() => {
    const a = document.activeElement;
    return a ? (a.value || a.innerText || '').trim().length : 0;
  })()`);
  if (!typed) throw new Error('editor did not accept text (' + used + ')');
  return used;
}

async function jsClick(sessionId, selector) {
  return evaluate(sessionId, `(() => { const e = document.querySelector(${JSON.stringify(selector)}); if (!e) return false; e.click(); return true; })()`);
}

async function jsClickSelText(sessionId, selector, re) {
  return evaluate(sessionId, `(() => {
    const e = Array.from(document.querySelectorAll(${JSON.stringify(selector)})).filter(x => x.offsetParent !== null).find(x => new RegExp(${JSON.stringify(re)}, 'i').test(x.innerText || ''));
    if (!e) return false; e.click(); return (e.innerText||'').replace(/\s+/g,' ').trim().slice(0,40);
  })()`);
}

async function clickSelText(sessionId, selector, re) {
  const row = await evaluate(sessionId, `(() => {
    const e = Array.from(document.querySelectorAll(${JSON.stringify(selector)})).filter(x => x.offsetParent !== null).find(x => new RegExp(${JSON.stringify(re)}, 'i').test(x.innerText || ''));
    if (!e) return null; e.scrollIntoView({block:'center'}); const b = e.getBoundingClientRect();
    return { x: b.x + b.width/2, y: b.y + b.height/2, t: (e.innerText||'').replace(/\s+/g,' ').trim().slice(0,40) };
  })()`);
  if (!row) return null;
  await realClick(sessionId, row.x, row.y);
  return row.t;
}

async function attachFiles(sessionId, files) {
  // 1) a plain multi-file input already in the DOM
  const direct = await evaluate(sessionId, `(() => {
    const ins = Array.from(document.querySelectorAll('input[type=file]'));
    if (!ins.length) return -1;
    let idx = ins.findIndex(i => !i.accept);
    if (idx < 0) idx = ins.findIndex(i => { const a = i.accept || ''; return a.indexOf('.txt') >= 0 || a.indexOf('*') >= 0; });
    if (idx < 0) idx = ins.length - 1;
    return idx;
  })()`);
  if (typeof direct === 'number' && direct >= 0) {
    const { root } = await send('DOM.getDocument', { depth: 0 }, sessionId);
    const { nodeIds } = await send('DOM.querySelectorAll', { nodeId: root.nodeId, selector: 'input[type=file]' }, sessionId);
    const nodeId = nodeIds[direct];
    if (nodeId) {
      await send('DOM.setFileInputFiles', { files, nodeId }, sessionId);
      await sleep(6000);
      return 'dom-input';
    }
  }
  throw new Error('no plain file input found');
}

async function attachViaChooser(sessionId, clickSelectorOrText, files) {
  await send('Page.setInterceptFileChooserDialog', { enabled: true }, sessionId);
  const opened = waitEvent('Page.fileChooserOpened', sessionId, 15000);
  if (clickSelectorOrText.startsWith('sel:')) await clickSelector(sessionId, clickSelectorOrText.slice(4));
  else await clickByText(sessionId, [clickSelectorOrText]);
  const ev = await opened;
  if (!ev) throw new Error('file chooser did not open');
  await send('DOM.setFileInputFiles', { files, backendNodeId: ev.backendNodeId }, sessionId);
  await send('Page.setInterceptFileChooserDialog', { enabled: false }, sessionId);
  await sleep(6000);
  return 'chooser';
}

async function pressEnter(sessionId) {
  await send('Input.dispatchKeyEvent', { type: 'keyDown', key: 'Enter', code: 'Enter', windowsVirtualKeyCode: 13 }, sessionId);
  await send('Input.dispatchKeyEvent', { type: 'keyUp', key: 'Enter', code: 'Enter', windowsVirtualKeyCode: 13 }, sessionId);
}

// submit: click the real send button, fall back to Enter only if there is no button
async function clickSend(sessionId) {
  const hit = await evaluate(sessionId, `(() => {
    const sels = ['[aria-label="Send message"]', '[aria-label="Send prompt"]', '[aria-label="Send"]',
      'button[aria-label*="Send" i]', 'button[data-testid*="send" i]', 'button[type="submit"]'];
    for (const s of sels) {
      const e = Array.from(document.querySelectorAll(s)).filter(x => x.offsetParent !== null && !x.disabled)[0];
      if (e) { const b = e.getBoundingClientRect(); return { x: b.x + b.width/2, y: b.y + b.height/2, s }; }
    }
    return null;
  })()`);
  if (hit && typeof hit.x === 'number') {
    await realClick(sessionId, hit.x, hit.y);
    await sleep(1200);
    return 'clicked:' + hit.s;
  }
  await pressEnter(sessionId);
  return 'enter';
}

function bodyLen(sessionId) {
  return evaluate(sessionId, `(document.body ? document.body.innerText.length : 0)`);
}

async function waitForAnswer(sessionId, baseLen, maxMs = 420000) {
  const start = Date.now();
  let last = baseLen;
  let stableSince = Date.now();
  let peak = baseLen;
  while (Date.now() - start < maxMs) {
    await sleep(4000);
    const len = await bodyLen(sessionId);
    if (len > peak) peak = len;
    if (len !== last) { last = len; stableSince = Date.now(); }
    const streaming = await evaluate(sessionId, `(() => {
      const t = (document.body.innerText || '');
      return /stop (generating|responding)|generating response|thinking\\.\\.\\./i.test(t.slice(-4000));
    })()`);
    if (len > baseLen + 300 && Date.now() - stableSince > 20000 && !streaming) return len;
  }
  return last;
}

// grab answer text: site selector first, else everything after the echoed prompt
async function grabAnswer(sessionId, selectors) {
  const viaSelector = await evaluate(sessionId, `(() => {
    const sels = ${JSON.stringify(selectors)};
    for (const s of sels) {
      const els = Array.from(document.querySelectorAll(s)).filter(e => e.offsetParent !== null);
      if (els.length) {
        const t = els[els.length - 1].innerText.trim();
        if (t.length > 200) return t;
      }
    }
    return '';
  })()`);
  if (viaSelector && viaSelector.length > 200) return viaSelector;
  const anchor = PROMPT.slice(0, 60);
  const fallback = await evaluate(sessionId, `(() => {
    const t = document.body.innerText || '';
    const i = t.lastIndexOf(${JSON.stringify(anchor)});
    if (i < 0) return t.slice(-12000).trim();
    return t.slice(i).trim();
  })()`);
  return typeof fallback === 'string' ? fallback : '';
}

async function pickerMenuState(sessionId) {
  return evaluate(sessionId, `(() => {
    const items = Array.from(document.querySelectorAll('[role=menuitem],[role=menuitemradio]')).filter(e => e.offsetParent !== null);
    const sel = items.filter(e => /(^| )(selected|active)( |$)/.test((e.className||'').toString()) && /selected/.test((e.className||'').toString()));
    return { count: items.length, selected: sel.map(e => (e.innerText||'').replace(/\s+/g,' ').trim().slice(0,40)),
      all: items.map(e => (e.innerText||'').replace(/\s+/g,' ').trim().slice(0,32)) };
  })()`);
}

async function clickMenuRow(sessionId, re) {
  const row = await evaluate(sessionId, `(() => {
    const e = Array.from(document.querySelectorAll('[role=menuitem],[role=menuitemradio],[role=option],[role=radio]')).filter(x => x.offsetParent !== null).find(x => new RegExp(${JSON.stringify(re)}, 'i').test(x.innerText || ''));
    if (!e) return null; const b = e.getBoundingClientRect();
    return { x: b.x + b.width/2, y: b.y + b.height/2, t: (e.innerText||'').replace(/\s+/g,' ').trim().slice(0,40) };
  })()`);
  if (!row) return null;
  await realClick(sessionId, row.x, row.y);
  await sleep(1400);
  return row.t;
}

// Click a menu entry matched on innerText OR aria-label. Gemini's "Upload & tools"
// menu moved its label into aria-label on 2026-11-19: the real button[role=menuitem]
// now has empty innerText and "Upload files" only in the aria-label, which made the
// old innerText-only lookup miss and throw "gemini chooser missing".
async function clickMenuItemByLabel(sessionId, re) {
  const row = await evaluate(sessionId, `(() => {
    const pats = new RegExp(${JSON.stringify(re)}, 'i');
    const els = Array.from(document.querySelectorAll('button[role=menuitem],[role=menuitem],gem-menu-item'));
    for (const e of els) {
      if (e.offsetParent === null) continue;
      const t = ((e.innerText || '') + ' ' + (e.getAttribute('aria-label') || '')).replace(/\\s+/g, ' ').trim();
      if (!pats.test(t)) continue;
      e.scrollIntoView({ block: 'center' });
      const b = e.getBoundingClientRect();
      return { x: b.x + b.width/2, y: b.y + b.height/2, t: t.slice(0, 60) };
    }
    return null;
  })()`);
  if (!row) return null;
  await realClick(sessionId, row.x, row.y);
  await sleep(1400);
  return row.t;
}

async function openGeminiPicker(sessionId) {
  const p = await evaluate(sessionId, `(() => { const b = document.querySelector('[aria-label^="Open mode picker"]'); if (!b) return null; b.click(); return true; })()`);
  await sleep(1800);
  return !!p;
}

// ---------- per-bot recipes ----------
const BOTS = [
  {
    name: 'gemini',
    url: 'https://gemini.google.com/app',
    setup: async (s) => 'default-mode',
    editor: 'div.ql-editor[contenteditable="true"]',
    attach: async (s) => {
      // 2026-12-01: the "Upload files" row is now <button role=menuitem aria-haspopup=dialog>
      // and clicking it no longer fires Page.fileChooserOpened (status read:
      // btn=true row=Upload files... , no chooser). Opening "Upload & tools" mounts
      // hidden input[type=file] elements, so set the .txt one directly.
      const upBtn = await clickSelector(s, '[aria-label^="Upload & tools"]') || await jsClick(s, '[aria-label^="Upload & tools"]');
      if (upBtn) {
        await sleep(2200);
        const idx = await evaluate(s, `(() => Array.from(document.querySelectorAll('input[type=file]')).findIndex(i => ((i.accept || '').indexOf('.txt') >= 0)))()`);
        if (typeof idx === 'number' && idx >= 0) {
          const { root } = await send('DOM.getDocument', { depth: 0 }, s);
          const { nodeIds } = await send('DOM.querySelectorAll', { nodeId: root.nodeId, selector: 'input[type=file]' }, s);
          if (nodeIds && nodeIds[idx]) {
            await send('DOM.setFileInputFiles', { files: outlines, nodeId: nodeIds[idx] }, s);
            await sleep(9000);
            const n = await evaluate(s, `(() => ((document.body.innerText || '').match(/outline\\d/gi) || []).length)()`);
            if (n < outlines.length) throw new Error('gemini upload incomplete (chips=' + n + ')');
            return 'dom-input (chips=' + n + ')';
          }
        }
      }
      // fallback: the pre-change chooser route
      await send('Page.setInterceptFileChooserDialog', { enabled: true }, s);
      const chooser = waitEvent('Page.fileChooserOpened', s, 25000);
      await sleep(2200);
      const row = await clickMenuItemByLabel(s, '^upload files?\\b');
      const ev = await chooser;
      await send('Page.setInterceptFileChooserDialog', { enabled: false }, s);
      if (!ev) throw new Error('gemini chooser missing (btn=' + upBtn + ' row=' + row + ')');
      if (ev.backendNodeId) {
        await send('DOM.setFileInputFiles', { files: outlines, backendNodeId: ev.backendNodeId }, s);
      } else {
        const { root } = await send('DOM.getDocument', { depth: 0 }, s);
        const { nodeIds } = await send('DOM.querySelectorAll', { nodeId: root.nodeId, selector: 'input[type=file]' }, s);
        if (!nodeIds.length) throw new Error('gemini chooser had no file input');
        await send('DOM.setFileInputFiles', { files: outlines, nodeId: nodeIds[nodeIds.length - 1] }, s);
      }
      await sleep(8000);
      const chips = await evaluate(s, `(() => ((document.body.innerText || '').match(/outline\\d/g) || []).length)()`);
      return 'chooser (chips=' + chips + ')';
    },
    answers: ['model-response', '.model-response-text', 'message-content'],
    post: async (s) => { await pressEnter(s); return 'enter'; },
  },
  {
    name: 'chatgpt',
    url: 'https://chatgpt.com/',
    setup: async (s) => {
      // Thinking must be ON. Read aria-pressed first: clicking blindly turns it OFF.
      const state = () => evaluate(s, `(() => {
        const b = Array.from(document.querySelectorAll('button')).filter(e => e.offsetParent !== null && (e.innerText || '').trim() === 'Think')[0];
        return b ? { pressed: b.getAttribute('aria-pressed'), disabled: !!b.disabled } : null;
      })()`);
      let cur = await state();
      if (!cur) return 'think:button-missing';
      let clicks = 0;
      while (cur && cur.pressed !== 'true' && clicks < 3) {
        await clickSelText(s, 'button', '^Think$');
        await sleep(1400);
        clicks++;
        cur = await state();
      }
      if (!cur || cur.pressed !== 'true') throw new Error('chatgpt thinking not enabled: aria-pressed=' + (cur && cur.pressed));
      return 'think:on (clicks=' + clicks + ')';
    },
    editor: 'div.ProseMirror[contenteditable="true"]',
    attach: async (s) => attachFiles(s, outlines).catch(async () => {
      await clickByText(s, ['Add files and more']);
      await sleep(1500);
      await clickByText(s, ['Add photos & files', 'Upload from computer', 'Add files']);
      await sleep(1500);
      return attachFiles(s, outlines);
    }),
    attach: async (s) => attachFiles(s, outlines).catch(async () => {
      await clickByText(s, ['Add files and more']);
      await sleep(1200);
      await clickByText(s, ['Add photos & files', 'Upload from computer', 'Add files']);
      await sleep(1200);
      return attachFiles(s, outlines);
    }),
    answers: ['[data-message-author-role="assistant"]', 'article[data-testid^="conversation-turn"]'],
    post: async (s) => { await pressEnter(s); },
  },
  {
    name: 'grok',
    url: 'https://grok.com/',
    setup: async (s) => {
      await clickByText(s, ['Reject All', 'Dismiss cookie notice', 'Close']);
      await sleep(1000);
      return 'cookies-dismissed';
    },
    editor: 'div.tiptap[contenteditable="true"], div.ProseMirror[contenteditable="true"]',
    attach: async (s) => attachFiles(s, outlines).catch(async () => {
      await clickByText(s, ['Attach']);
      await sleep(1200);
      return attachFiles(s, outlines);
    }),
    answers: ['.response-content', 'div[class*="message"]'],
    post: async (s) => { await pressEnter(s); },
  },
  {
    name: 'muse',
    url: 'https://muse.ai/',
    setup: async (s) => {
      // The Muse session cookie expires every few weeks. When it does, muse.ai serves the
      // marketing page with an account card instead of the chat app, so 'New side chat' is
      // missing and attachFiles finds no file input (that is the 2026-12-01/02 failure).
      // The Facebook account behind the card stays signed in on this profile, so clicking
      // the card's own login button restores the session without a password. A synthetic
      // CDP mouse click does not fire that handler, the site's own click() does.
      const clickAccountCard = () => evaluate(s, `(() => {
        const b = Array.from(document.querySelectorAll('button')).find(e =>
          /^log in as .* using (facebook|google)/i.test(e.getAttribute('aria-label') || '') && e.offsetParent !== null);
        if (!b) return false;
        b.click();
        return true;
      })()`);
      const state = () => evaluate(s, `(() => {
        const app = !!document.querySelector('textarea[placeholder="Message"]') || /^Chat\s*-/.test(document.title || '');
        const card = Array.from(document.querySelectorAll('button')).some(e =>
          /^log in as .* using (facebook|google)/i.test(e.getAttribute('aria-label') || ''));
        const wall = !app && (card || /log into muse/i.test(document.body ? document.body.innerText : ''));
        return { app, card, wall };
      })()`);
      let st = await state();
      let login = 'session-ok';
      if (!st.app) {
        if (!(await clickAccountCard())) throw new Error('muse login wall: account card not found');
        login = 'relogin:pending';
        for (let i = 0; i < 20; i++) {
          await sleep(2000);
          st = await state();
          if (st.app) { login = 'relogin:saved-account'; break; }
          if (st.card) await clickAccountCard();
        }
        if (!st.app) throw new Error('muse login wall: account-card login did not reach the chat app');
        await sleep(3000);
      }
      const t = await clickByText(s, ['New side chat']);
      await sleep(4000);
      return 'side-chat:' + (t || 'button-not-found') + ' login:' + login;
    },
    editor: 'textarea[placeholder="Message"]',
    attach: async (s) => attachFiles(s, outlines).catch(async () => {
      await clickByText(s, ['Attach file']);
      await sleep(1200);
      return attachFiles(s, outlines);
    }),
    answers: ['[data-testid*="message"]', 'div[class*="prose"]'],
    post: async (s) => { await pressEnter(s); },
  },
  {
    name: 'deepseek',
    url: 'https://chat.deepseek.com/',
    optional: true,
    setup: async (s) => {
      const url = await evaluate(s, 'location.href');
      if (/sign_in|login/i.test(url)) throw new Error('not signed in: ' + url);
      // toggles are best-effort only: never fail the bot over them
      try { await clickByText(s, ['Search']); } catch {}
      await sleep(600);
      let t = null;
      try { t = await clickByText(s, ['DeepThink', 'Think']); } catch {}
      return 'think:' + (t || 'default');
    },
    editor: 'textarea#chat-input, div[contenteditable="true"]',
    attach: async (s) => attachFiles(s, outlines).catch(async () => {
      await send('Page.setInterceptFileChooserDialog', { enabled: true }, s);
      const opened = waitEvent('Page.fileChooserOpened', s, 12000);
      await clickByText(s, ['Upload file', 'Attach', 'Upload']);
      const ev = await opened;
      if (!ev) throw new Error('no file input and no chooser on deepseek');
      await send('DOM.setFileInputFiles', { files: outlines, backendNodeId: ev.backendNodeId }, s);
      await send('Page.setInterceptFileChooserDialog', { enabled: false }, s);
      await sleep(6000);
      return 'chooser';
    }),
    answers: ['div[class*="markdown"]'],
    post: async (s) => { await pressEnter(s); return 'enter'; },
  },
];

const ONLY = process.env.BOTS_ONLY ? process.env.BOTS_ONLY.split(',').map((s) => s.trim()) : null;


// submit and PROVE it was submitted: composer emptied or the page grew, else try the next method
async function submitVerified(sessionId, editorSelector) {
  const before = await bodyLen(sessionId);
  const methods = ['button', 'enter', 'force'];
  for (const m of methods) {
    if (m === 'button') {
      const hit = await evaluate(sessionId, `(() => {
        const sels = ['[aria-label="Send message"]','[aria-label="Send prompt"]','[aria-label="Send"]',
          'button[aria-label*="Send" i]','button[data-testid*="send" i]','button[type="submit"]'];
        for (const sel of sels) {
          const e = Array.from(document.querySelectorAll(sel)).filter(x => x.offsetParent !== null && !x.disabled)[0];
          if (e) { const b = e.getBoundingClientRect(); return { x: b.x + b.width/2, y: b.y + b.height/2, sel }; }
        }
        return null;
      })()`);
      if (!hit || typeof hit.x !== 'number') continue;
      await realClick(sessionId, hit.x, hit.y);
    } else if (m === 'enter') {
      await pressEnter(sessionId);
    } else {
      await evaluate(sessionId, `(() => {
        const e = Array.from(document.querySelectorAll('[aria-label*="Send" i], button[type="submit"]')).filter(x => x.offsetParent !== null)[0];
        if (e) e.click();
      })()`);
    }
    await sleep(4000);
    const after = await bodyLen(sessionId);
    const composer = await evaluate(sessionId, `(() => {
      const e = document.querySelector(${JSON.stringify(editorSelector)});
      return e ? (e.innerText || e.value || '').trim().length : 0;
    })()`);
    if (after > before + 40 || composer === 0) return m + ' (len ' + before + '->' + after + ', composer ' + composer + ')';
  }
  throw new Error('submit failed: no method sent the prompt');
}

// ---------- main ----------
const browser = await ensureChrome();
await connect();
status.chrome = browser;
status.tabs_closed_at_start = await closeRestoredTabs();
status.session_files_cleared_at_start = clearSessionStore();
setNoRestore();

function withTimeout(promise, ms, label) {
  let timer;
  const guard = new Promise((_, reject) => { timer = setTimeout(() => reject(new Error('timeout ' + ms + 'ms in ' + label)), ms); });
  return Promise.race([promise, guard]).finally(() => clearTimeout(timer));
}

async function blockedText(sessionId) {
  return evaluate(sessionId, `(() => {
    const t = (document.body ? document.body.innerText : '').slice(0, 4000);
    const m = /unusual traffic|not a robot|Verify you are human|checking to see if it's really you/i.exec(t);
    return m ? m[1] || m[0] : '';
  })()`);
}

// click the "I'm not a robot" box on a verification interstitial, then confirm the app loads.
// It only clicks the checkbox; an image grid is never solved, that gets reported instead.
async function clearHumanCheck(sessionId) {
  for (let attempt = 1; attempt <= 3; attempt++) {
    const frames = await evaluate(sessionId, `(() => {
      const out = [];
      for (const f of document.querySelectorAll('iframe')) {
        const src = f.src || '';
        if (!/recaptcha|hcaptcha|challenges\.cloudflare/i.test(src)) continue;
        const r = f.getBoundingClientRect();
        if (r.width < 40) continue;
        out.push({ x: r.x + 30, y: r.y + 32, w: Math.round(r.width), h: Math.round(r.height) });
      }
      return out;
    })()`);
    if (frames && frames.length && typeof frames[0].x === 'number') {
      await realClick(sessionId, frames[0].x, frames[0].y);
    } else {
      const b = await clickByText(sessionId, ['Verify you are human', 'I am human', "I'm not a robot", 'Press & Hold', 'Continue']);
      if (!b) return { cleared: false, reason: 'no checkbox on the interstitial' };
    }
    await sleep(6000);
    const still = await blockedText(sessionId);
    if (!still) return { cleared: true, attempts: attempt };
    const grid = await evaluate(sessionId, `/select all images|select all squares|press and hold/i.test(document.body.innerText||'')`);
    if (grid) return { cleared: false, reason: 'image challenge shown, not solved' };
  }
  return { cleared: false, reason: 'checkbox clicked 3x, interstitial still up' };
}

async function runBot(bot, rec) {
  const tab = await openTab(bot.url);
  rec.tab = tab.targetId;
  const s = tab.sessionId;
  if (bot.name === 'gemini') {
    // trap every chooser for this whole step so no native dialog can ever block the page
    await send('Page.setInterceptFileChooserDialog', { enabled: true }, s);
  }
  await navigate(s, bot.url, 9000);
  rec.url = await evaluate(s, 'location.href');
  const blocked = await blockedText(s);
  if (blocked) {
    const res = await clearHumanCheck(s);
    rec.human_check = res;
    if (!res.cleared) throw new Error('blocked-page: ' + blocked + ' (' + res.reason + ')');
    await navigate(s, bot.url, 8000);
    const again = await blockedText(s);
    if (again) throw new Error('blocked-page after checkbox: ' + again);
  }
  rec.setup = await bot.setup(s);
  writeStatus();
  rec.attach = await bot.attach(s);
  rec.pre_submit_chars = await bodyLen(s);
  rec.editor_used = await typeInto(s, bot.editor, PROMPT);
  await sleep(1500);
  rec.tab_chars_after_prompt = await bodyLen(s);
  rec.submit = await submitVerified(s, bot.editor);
  await sleep(6000);
  rec.final_chars = await waitForAnswer(s, rec.tab_chars_after_prompt);
  const answer = await grabAnswer(s, bot.answers);
  fs.writeFileSync(path.join(OUT, bot.name + '.md'), `# ${bot.name}\n\nURL: ${rec.url}\nSetup: ${rec.setup}\nAttach: ${rec.attach}\nAnswer chars: ${answer.length}\n\n---\n\n${answer}\n`);
  rec.file = path.join(OUT, bot.name + '.md');
  rec.answer_chars = answer.length;
  await screenshot(s, path.join(OUT, bot.name + '.png'));
  rec.screenshot = path.join(OUT, bot.name + '.png');
  rec.status = answer.length > 400 ? 'ok' : 'short-answer';
  return tab.targetId;
}

for (const bot of BOTS) {
  if (ONLY && !ONLY.includes(bot.name)) continue;
  const rec = { status: 'pending' };
  status.bots[bot.name] = rec;
  writeStatus();
  let targetId = null;
  try {
    targetId = await withTimeout(runBot(bot, rec), 660000, bot.name);
  } catch (e) {
    rec.status = bot.optional ? 'skipped' : 'failed';
    rec.error = String(e && e.message ? e.message : e).slice(0, 500);
  }
  if (targetId) {
    try { await withTimeout(send('Target.closeTarget', { targetId }), 10000, 'close'); } catch {}
  } else if (rec.tab) {
    try { await withTimeout(send('Target.closeTarget', { targetId: rec.tab }), 10000, 'close-failed-tab'); } catch {}
  }
  writeStatus();
}

writeStatus();
status.done = true;
writeStatus();
status.session_files_cleared_at_exit = await closeChrome();
const failed = Object.entries(status.bots).filter(([, r]) => r.status === 'failed' || r.status === 'short-answer');
console.log(JSON.stringify({ out: OUT, bots: Object.fromEntries(Object.entries(status.bots).map(([k, v]) => [k, v.status])) }));
process.exit(failed.length ? 1 : 0);
