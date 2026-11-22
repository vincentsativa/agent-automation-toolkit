# Troubleshooting Reference, Hermes Desktop App

## electronDist Not Found

```
⨯ The specified electronDist does not exist: C:\Users\<user>\AppData\Local\hermes\hermes-agent\node_modules\electron\dist
```

**Cause:** `apps/desktop/package.json` sets `"electronDist": "../../node_modules/electron/dist"` but Electron isn't installed in the repo root.

**Fix:**
```bash
cd /c/Users/<user>/AppData/Local/hermes/hermes-agent
npm install electron@40.10.2 --save-dev
```
Version must match `electronVersion` in `apps/desktop/package.json` (currently `40.10.2`).

---

## node-pty Native Build Fails

```
gyp ERR! stack Error: Can't find Python executable "python"
```

**Cause:** `node-pty` is a native module requiring Python 3.x and a C++ compiler.

**Fix (Windows):**
1. Install Python 3.11 from python.org or WinGet
2. Install "Desktop development with C++" in Visual Studio Installer
3. Or: `npm install --global windows-build-tools` (legacy, may need VS2019)

**Fix (WSL/Linux):**
```bash
sudo apt-get install python3 g++ make
```

---

## assert-root-install.cjs Fails

```
[assert-root-install] This script must be run from the repository root
```

**Cause:** Desktop scripts check for `../../package.json` to ensure they run from `apps/desktop/`.

**Fix:** Always `cd apps/desktop` before running npm scripts.

---

## White Flash on Window Open

**Cause:** Renderer theme loads after first paint. The fix is in `dist/index.html`, an inline script reads `localStorage.getItem('hermes-boot-background')` and `hermes-boot-color-scheme` and paints `documentElement.style.backgroundColor` before the bundle loads.

**Verify:** Check `dist/index.html` lines 12-33 contain the pre-paint script.

---

## Shortcut Created But App Won't Launch

**Symptom:** Clicking shortcut does nothing or flashes a window.

**Check:**
1. `win-unpacked/Hermes.exe` exists and runs from CLI
2. Shortcut target path is correct (no stale paths from old builds)
3. Working directory set to `HERMES_HOME` (for config/db access)
4. No antivirus blocking the unsigned executable

---

## "Could Not Connect" After Successful HTTP /api/status

**Root cause:** Gateway reports `auth_required: true` (OAuth mode) but desktop fails to mint a WS ticket (`POST /api/auth/ws-ticket` returns 401).

**Code path:** `electron/connection-config.cjs` → `resolveTestWsUrl()` throws with `needsOauthLogin: true` when ticket mint fails.

**Fix:** User must re-authenticate in Settings → Gateway. The desktop cannot recover automatically, the refresh token is expired/revoked.

---

## Packaged App Can't Find node-pty

**Cause:** `files:` in `package.json` excludes `node_modules` from asar. `node-pty` gets hoisted to repo root `node_modules`, out of reach.

**Fix (already implemented):** `scripts/stage-native-deps.cjs` copies `node-pty` to `build/native-deps/`, and `extraResources` in `electron-builder` config includes it. Main process `main.cjs` falls back to `process.resourcesPath + /native-deps/node-pty` when `require('node-pty')` fails.

**Verify:** Check `build/native-deps/node-pty` exists after `npm run build`.