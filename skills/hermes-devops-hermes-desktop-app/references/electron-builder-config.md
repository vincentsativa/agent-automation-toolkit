# electron-builder Config Reference, Hermes Desktop App

Source: `apps/desktop/package.json` → `"build"` section (lines 136-252)

## Key Settings

| Field | Value | Notes |
|-------|-------|-------|
| `electronVersion` | `40.10.2` | Must match `electron` in devDependencies |
| `electronDist` | `../../node_modules/electron/dist` | Repo root, **critical**, see troubleshooting |
| `appId` | `com.nousresearch.hermes` | Cross-platform identifier |
| `productName` | `Hermes` | Display name |
| `executableName` | `Hermes` | Output binary name |
| `icon` | `assets/icon` | Resolves to `icon.ico` (Windows), `icon.icns` (mac), `icon.png` (Linux) |
| `asar` | `true` | Packages app source into archive |
| `asarUnpack` | `**/*.node`, `**/prebuilds/**`, `dist/**` | Native modules + renderer assets stay unpacked |

## extraResources (copied to app root at runtime)

```json
"extraResources": [
  { "from": "build/install-stamp.json", "to": "install-stamp.json" },
  { "from": "build/native-deps", "to": "native-deps" },
  { "from": "assets/icon.ico", "to": "icon.ico" }
]
```

- `install-stamp.json`, git commit hash for version display / debugging
- `native-deps/node-pty`, fallback for packaged app (see `main.cjs` fallback logic)
- `icon.ico`, used by `set-exe-identity.cjs` to stamp `.exe` metadata

## Hooks

| Hook | Script | Purpose |
|------|--------|---------|
| `beforeBuild` | `scripts/before-build.cjs` | Pre-build validation |
| `beforePack` | `scripts/before-pack.cjs` | Runs before electron-builder packs |
| `afterPack` | `scripts/after-pack.cjs` | Copies `icon.ico` to resources for rcedit |
| `afterSign` | `scripts/notarize.cjs` | macOS notarization (skipped on Windows) |

## Windows Targets (NSIS + MSI)

```json
"win": {
  "target": ["nsis", "msi"],
  "signAndEditExecutable": false
},
"nsis": {
  "oneClick": false,
  "allowToChangeInstallationDirectory": true,
  "perMachine": false,
  "shortcutName": "Hermes",
  "uninstallDisplayName": "Hermes",
  "warningsAsErrors": false
}
```

- `oneClick: false` → shows wizard with directory chooser
- `perMachine: false` → per-user install (no UAC)
- Creates Start Menu shortcut automatically via NSIS

## macOS Targets

```json
"mac": {
  "target": ["dmg", "zip"],
  "hardenedRuntime": true,
  "gatekeeperAssess": false,
  "entitlements": "electron/entitlements.mac.plist"
}
```

## Linux Targets

```json
"linux": {
  "target": ["AppImage", "deb", "rpm"],
  "category": "Development",
  "maintainer": "Nous Research <[REDACTED_EMAIL]>"
}
```

## File Patterns (what gets packaged)

```json
"files": [
  "dist/**",      # Vite build output (renderer)
  "assets/**",    # Icons, fonts
  "electron/**",  # Main + preload + session-windows
  "public/**",    # Static assets copied to dist root
  "package.json"  # Needed for version / metadata at runtime
]
```

## Version Pinning

The `write-build-stamp.cjs` script writes `build/install-stamp.json` with the current git commit (short SHA). This is embedded via `extraResources` and read by `main.cjs` at startup:

```
[hermes] install stamp: ee41aa0c1a0a (main) [DIRTY] from local
```

`[DIRTY]` suffix appears when working tree has uncommitted changes, reminder to commit before release builds.