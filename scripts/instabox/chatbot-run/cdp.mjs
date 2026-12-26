// Minimal Chrome DevTools Protocol driver (no npm deps, Node 22+ global fetch/WebSocket)
// usage: node cdp.mjs <url> [waitMs] [screenshotPath]
const HOST = process.env.CDP_HOST || 'http://127.0.0.1:9222';

let nextId = 1;
const pending = new Map();
let ws;
const listeners = new Set();

export async function connect() {
  const v = await (await fetch(HOST + '/json/version')).json();
  ws = new WebSocket(v.webSocketDebuggerUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = (e) => rej(new Error('ws error ' + e.message)); });
  ws.onmessage = (ev) => {
    let msg; try { msg = JSON.parse(ev.data); } catch { return; }
    if (msg.id && pending.has(msg.id)) {
      const { resolve, reject } = pending.get(msg.id); pending.delete(msg.id);
      msg.error ? reject(new Error(JSON.stringify(msg.error))) : resolve(msg.result);
    } else if (msg.method) {
      for (const l of listeners) l(msg);
    }
  };
  return v;
}

export function send(method, params = {}, sessionId) {
  const id = nextId++;
  const payload = { id, method, params };
  if (sessionId) payload.sessionId = sessionId;
  return new Promise((resolve, reject) => {
    pending.set(id, { resolve, reject });
    ws.send(JSON.stringify(payload));
    setTimeout(() => { if (pending.has(id)) { pending.delete(id); reject(new Error('timeout ' + method)); } }, 180000);
  });
}

export async function openTab(url) {
  const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
  const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
  await send('Page.enable', {}, sessionId);
  await send('Runtime.enable', {}, sessionId);
  return { targetId, sessionId };
}

export function waitEvent(method, sessionId, timeoutMs = 60000) {
  return new Promise((resolve) => {
    let done = false;
    const handler = (msg) => {
      if (done) return;
      if (msg.method === method && (!sessionId || msg.sessionId === sessionId)) {
        done = true; listeners.delete(handler); resolve(msg.params);
      }
    };
    listeners.add(handler);
    setTimeout(() => { if (!done) { done = true; listeners.delete(handler); resolve(null); } }, timeoutMs);
  });
}

export async function navigate(sessionId, url, settleMs = 6000) {
  const loaded = waitEvent('Page.loadEventFired', sessionId, 90000);
  await send('Page.navigate', { url }, sessionId);
  await loaded;
  await sleep(settleMs);
}

export async function evaluate(sessionId, expression) {
  const r = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true }, sessionId);
  if (r.exceptionDetails) {
    const d = r.exceptionDetails.exception ? r.exceptionDetails.exception.description : JSON.stringify(r.exceptionDetails);
    throw new Error('page-eval: ' + String(d).slice(0, 200) + ' || EXPR: ' + expression.slice(0, 600));
  }
  return r.result ? r.result.value : null;
}

export async function screenshot(sessionId, path) {
  const { data } = await send('Page.captureScreenshot', { format: 'png' }, sessionId);
  const fs = await import('node:fs');
  fs.writeFileSync(path, Buffer.from(data, 'base64'));
  return path;
}

export async function closeTab(targetId) {
  try { await send('Target.closeTarget', { targetId }); } catch {}
}

export const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// --- CLI test mode -------------------------------------------------------
if (import.meta.url === 'file://' + process.argv[1]) {
  const url = process.argv[2];
  const settle = Number(process.argv[3] || 7000);
  const shot = process.argv[4];
  const info = await connect();
  const { targetId, sessionId } = await openTab(url);
  await navigate(sessionId, url, settle);
  const state = await evaluate(sessionId, `(() => {
    const t = document.body ? document.body.innerText : '';
    return { url: location.href, title: document.title, chars: t.length, text: t.slice(0, 1200),
             hasPasswordInput: !!document.querySelector('input[type=password]'),
             buttons: Array.from(document.querySelectorAll('button,[role=button]')).map(b=>(b.innerText||'').trim()).filter(Boolean).slice(0,40) };
  })()`);
  if (shot) await screenshot(sessionId, shot);
  console.log(JSON.stringify({ chrome: info.Browser, state }, null, 1));
  await closeTab(targetId);
  ws.close();
}
