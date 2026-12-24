// Minimal Chrome DevTools Protocol client for the article-outline chatbot panel.
const PORT = Number(process.env.PANEL_CDP_PORT || 9333);
let ws = null;
let nextId = 1;
const pending = new Map();
const listeners = new Map();

export function sleep(ms) { return new Promise((r) => setTimeout(r, ms)); }

export async function cdpInfo() {
  const r = await fetch(`http://127.0.0.1:${PORT}/json/version`);
  if (!r.ok) throw new Error('cdp http ' + r.status);
  return r.json();
}

export async function connect() {
  if (ws) return;
  const info = await cdpInfo();
  ws = new WebSocket(info.webSocketDebuggerUrl);
  await new Promise((res, rej) => {
    ws.addEventListener('open', res, { once: true });
    ws.addEventListener('error', () => rej(new Error('cdp websocket error')), { once: true });
  });
  ws.addEventListener('message', (ev) => {
    let msg;
    try { msg = JSON.parse(ev.data); } catch { return; }
    if (msg.id) {
      const p = pending.get(msg.id);
      if (!p) return;
      pending.delete(msg.id);
      clearTimeout(p.timer);
      if (msg.error) p.reject(new Error(msg.error.message || JSON.stringify(msg.error)));
      else p.resolve(msg.result || {});
      return;
    }
    if (msg.method) {
      const key = msg.method + '|' + (msg.sessionId || '');
      const arr = listeners.get(key);
      if (arr) for (const fn of arr.slice()) { try { fn(msg.params || {}); } catch {} }
    }
  });
}

export function send(method, params = {}, sessionId = null) {
  if (!ws) throw new Error('not connected');
  const id = nextId++;
  const msg = { id, method, params };
  if (sessionId) msg.sessionId = sessionId;
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => {
      if (pending.has(id)) { pending.delete(id); reject(new Error('CDP timeout ' + method)); }
    }, 180000);
    pending.set(id, { resolve, reject, timer });
    ws.send(JSON.stringify(msg));
  });
}

export function waitEvent(method, sessionId = null, timeoutMs = 30000) {
  return new Promise((resolve) => {
    const key = method + '|' + (sessionId || '');
    const arr = listeners.get(key) || [];
    let done = false;
    const fn = (params) => {
      if (done) return;
      done = true;
      clearTimeout(t);
      const a = listeners.get(key) || [];
      const i = a.indexOf(fn);
      if (i >= 0) a.splice(i, 1);
      resolve(params);
    };
    arr.push(fn);
    listeners.set(key, arr);
    const t = setTimeout(() => {
      if (done) return;
      done = true;
      const a = listeners.get(key) || [];
      const i = a.indexOf(fn);
      if (i >= 0) a.splice(i, 1);
      resolve(null);
    }, timeoutMs);
  });
}

export async function openTab(url) {
  const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
  const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
  await send('Page.enable', {}, sessionId);
  await send('Runtime.enable', {}, sessionId);
  return { targetId, sessionId };
}

export async function navigate(sessionId, url, timeoutMs = 9000) {
  const load = waitEvent('Page.loadEventFired', sessionId, timeoutMs);
  await send('Page.navigate', { url }, sessionId);
  await load;
  await sleep(1500);
}

export async function evaluate(sessionId, expression) {
  const res = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true }, sessionId);
  if (res.exceptionDetails) {
    const ex = res.exceptionDetails;
    throw new Error('eval: ' + ((ex.exception && ex.exception.description) || ex.text || 'exception'));
  }
  return res.result ? res.result.value : undefined;
}

export async function screenshot(sessionId, filePath) {
  const res = await send('Page.captureScreenshot', { format: 'png' }, sessionId);
  const fs = await import('node:fs');
  fs.writeFileSync(filePath, Buffer.from(res.data, 'base64'));
}
