import json
import os
import re
import shutil
import subprocess

H = "/data/home/.hermes"
OUT = "/data/home/.hermes/cache/scratch/instabox-Hermes-agent"

if os.path.isdir(OUT):
    for name in os.listdir(OUT):
        if name == ".git":
            continue
        p = os.path.join(OUT, name)
        shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
os.makedirs(OUT, exist_ok=True)

# 1. skills tree, verbatim
shutil.copytree(os.path.join(H, "skills"), os.path.join(OUT, "skills"))

# 2. memories
os.makedirs(os.path.join(OUT, "memories"))
for f in ("MEMORY.md", "USER.md"):
    src = os.path.join(H, "memories", f)
    if os.path.exists(src):
        shutil.copy2(src, os.path.join(OUT, "memories", f))

# 3. machine docs and soul
for f in ("/data/home/MACHINE.md", "/data/home/AGENTS.md", os.path.join(H, "SOUL.md")):
    if os.path.exists(f):
        shutil.copy2(f, os.path.join(OUT, os.path.basename(f)))

# 4. config.yaml with secret values redacted
os.makedirs(os.path.join(OUT, "config"))
cfg = open(os.path.join(H, "config.yaml"), encoding="utf-8").read()
SECRET = re.compile(
    r"^(\s*[A-Za-z0-9_-]*(?:api_key|apikey|token|secret|password|credential)[A-Za-z0-9_-]*\s*:\s*)(.+)$",
    re.M | re.I,
)
redacted = []


def sub(m):
    val = m.group(2).strip()
    if val in ("", "null", "~") or val.lower() in ("true", "false"):
        return m.group(1) + m.group(2)
    redacted.append(m.group(1).strip().rstrip(":"))
    return m.group(1) + '"[REDACTED-BACKUP]"'


cfg_out = SECRET.sub(sub, cfg)
open(os.path.join(OUT, "config", "config.yaml"), "w", encoding="utf-8").write(
    "# Backed up from the instabox sandbox. Secret values are replaced with [REDACTED-BACKUP].\n"
    "# The live file is /data/home/.hermes/config.yaml on the machine.\n" + cfg_out
)

# 5. cron jobs, if any exist
if os.path.isdir(os.path.join(H, "cron")):
    os.makedirs(os.path.join(OUT, "cron"))
    for f in os.listdir(os.path.join(H, "cron")):
        p = os.path.join(H, "cron", f)
        if os.path.isfile(p) and f.endswith(".json"):
            shutil.copy2(p, os.path.join(OUT, "cron", f))

# 6. manifest
files = 0
size = 0
for dp, dirs, fs in os.walk(OUT):
    dirs[:] = [d for d in dirs if d != ".git"]  # .git is not part of the backup payload
    for f in fs:
        p = os.path.join(dp, f)
        files += 1
        size += os.path.getsize(p)

skill_mds = []
for dp, _, fs in os.walk(os.path.join(OUT, "skills")):
    if "SKILL.md" in fs:
        rel = os.path.relpath(dp, os.path.join(OUT, "skills"))
        skill_mds.append(rel)

manifest = {
    "host": "instabox sandbox (Linux 6.18.54-instabox)",
    "hermes_home": H,
    "files": files,
    "bytes": size,
    "skills": sorted(skill_mds),
    "included": ["skills/", "memories/MEMORY.md", "memories/USER.md", "MACHINE.md", "AGENTS.md", "SOUL.md", "config/config.yaml (secrets redacted)", "cron/*.json"],
    "excluded": ["hermes-agent/ (2.7 GB upstream source, reinstallable)", "cache/", "logs/", "sessions/", "state.db and other sqlite databases", ".env (live secrets)", "auth.json", "mcp-tokens/", "gateway sockets and locks"],
    "redacted_config_keys": sorted(set(redacted)),
}
open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8").write(json.dumps(manifest, indent=2))


# 7. scrub live secret values that appear anywhere in the copied tree (for example a skill body that quotes a password)
live = []
for src in (os.path.join(H, "config.yaml"), os.path.join(H, ".env")):
    if not os.path.exists(src):
        continue
    for line in open(src, encoding="utf-8", errors="replace"):
        m = re.match(r"\s*([A-Za-z0-9_-]+)\s*[:=]\s*(.+)$", line)
        if not m:
            continue
        k, v = m.group(1), m.group(2).strip().strip('"').strip("'")
        if re.search(r"api_key|token|secret|password|key", k, re.I) and len(v) >= 16 and not re.search(r"^(true|false|default)$", v, re.I):
            live.append(v)
scrubbed = []
for dp, _, fs in os.walk(OUT):
    for f in fs:
        p = os.path.join(dp, f)
        try:
            t = open(p, encoding="utf-8", errors="replace").read()
        except Exception:
            continue
        orig = t
        for v in live:
            if v in t:
                t = t.replace(v, "[REDACTED-BACKUP]")
        if t != orig:
            open(p, "w", encoding="utf-8").write(t)
            scrubbed.append(os.path.relpath(p, OUT))
manifest["scrubbed_files"] = scrubbed
open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8").write(json.dumps(manifest, indent=2))
print("scrubbed:", scrubbed)

print("files:", files, "bytes:", size, "skills:", len(skill_mds), "redacted:", sorted(set(redacted)))

# 7. keep .gitignore: the clear above removes it, which would commit a deletion
gi = os.path.join(OUT, ".gitignore")
if not os.path.exists(gi):
    try:
        txt = subprocess.run(["git", "-C", OUT, "show", "HEAD:.gitignore"],
                             capture_output=True, text=True, check=True).stdout
    except Exception:
        txt = ""
    if txt.strip():
        open(gi, "w", encoding="utf-8").write(txt)
