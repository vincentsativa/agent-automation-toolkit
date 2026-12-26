#!/usr/bin/env python3
"""Pull the Pinterest analytics export via InstaBox Chromium (port 9223) and copy the CSV to the local Downloads dirs.

Resumes the InstaBox machine when suspended, ensures the signed-in Chromium is listening on
9223, runs pinterest_export_box.py inside the box, then fetches the CSV back over the files API.
"""
import json, os, shutil, sys, time, urllib.parse, urllib.request, uuid

API = "https://api.instabox.sh"
MACHINE = "m_agqyslvrg433nydcum6oqxyadm"
BOX_PORT = "9223"
BOX_SCRIPT = "/data/home/pinterest_export_box.py"
BOX_STAGE = "/data/home/pin-dl"
HERE = os.path.dirname(os.path.abspath(__file__))
LOCAL_BOX_SCRIPT = os.path.join(HERE, "pinterest_export_box.py")
DL_DIRS = [".../<user>/Downloads", os.path.expanduser("~/Downloads")]


def api_key():
    key = os.environ.get("INSTABOX_API_KEY")
    if key:
        return key
    try:
        for line in open(os.path.expanduser("~/.bashrc"), errors="ignore"):
            line = line.strip()
            if line.startswith("export INSTABOX_API_KEY=") or line.startswith("INSTABOX_API_KEY="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    except OSError:
        pass
    return None


def request(method, path, key, body=None, raw=False, idem=False, ctype="application/json"):
    headers = {"X-API-Key": key}
    data = None
    if body is not None:
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        headers["Content-Type"] = ctype
    if idem:
        headers["Idempotency-Key"] = str(uuid.uuid4())
    req = urllib.request.Request(API + path, data=data, method=method, headers=headers)
    with urllib.request.urlopen(req, timeout=120) as r:
        payload = r.read()
    return payload if raw else json.loads(payload.decode())


def ensure_running(key):
    m = request("GET", "/v1/machines/" + MACHINE, key)
    if m.get("state") == "running":
        return
    op = request("POST", "/v1/machines/%s/resume" % MACHINE, key, body={}, idem=True)
    op_id = op.get("id")
    deadline = time.time() + 180
    while time.time() < deadline:
        st = request("GET", "/v1/operations/" + op_id, key)
        if st.get("state") == "succeeded":
            return
        if st.get("state") == "failed":
            raise RuntimeError("resume failed: %s" % json.dumps(st.get("error")))
        time.sleep(3)
    raise RuntimeError("resume timed out")


def exec_box(key, cmd, timeout=300):
    r = request("POST", "/v1/machines/%s/exec" % MACHINE, key,
                body={"cmd": cmd, "cwd": "/data/home", "timeoutSeconds": timeout})
    return r


def ensure_chrome(key):
    cmd = ("curl -sf http://127.0.0.1:%s/json/version >/dev/null || "
           "(export DISPLAY=:1; nohup /usr/bin/chromium --remote-debugging-port=%s "
           "--user-data-dir=/data/home/.config/chromium-pin --no-sandbox --no-first-run "
           "--no-default-browser-check --window-size=1200,800 about:blank "
           "> /data/home/chromium-9223.log 2>&1 &); "
           "for i in $(seq 1 25); do curl -sf http://127.0.0.1:%s/json/version >/dev/null && break; sleep 1; done; "
           "curl -sf http://127.0.0.1:%s/json/version >/dev/null && echo READY || echo NO_CHROME") % (
               BOX_PORT, BOX_PORT, BOX_PORT, BOX_PORT)
    r = exec_box(key, cmd, timeout=90)
    if "READY" not in (r.get("stdout") or ""):
        raise RuntimeError("box chromium not ready: %s %s" % (r.get("stdout"), r.get("stderr")))


def upload_box_script(key):
    with open(LOCAL_BOX_SCRIPT, "rb") as f:
        data = f.read()
    q = urllib.parse.urlencode({"path": BOX_SCRIPT})
    request("PUT", "/v1/machines/%s/files?%s" % (MACHINE, q), key, body=data,
            ctype="application/octet-stream")


def main():
    key = api_key()
    if not key:
        print("NO_INSTABOX_KEY")
        return 1
    try:
        ensure_running(key)
        ensure_chrome(key)
        upload_box_script(key)
        r = exec_box(key, "python3 %s %s %s" % (BOX_SCRIPT, BOX_PORT, BOX_STAGE), timeout=300)
    except Exception as exc:
        print("INSTABOX_PULL_ERROR %s" % exc)
        return 1
    out = (r.get("stdout") or "").strip()
    if r.get("exitCode") != 0 or "CSV:" not in out:
        print("INSTABOX_PULL_ERROR exit=%s out=%s err=%s" % (
            r.get("exitCode"), out[-400:], (r.get("stderr") or "")[-400:]))
        return 1
    csv_path = out.split("CSV:", 1)[1].strip().splitlines()[0].strip()
    q = urllib.parse.urlencode({"path": csv_path})
    data = request("GET", "/v1/machines/%s/files/content?%s" % (MACHINE, q), key, raw=True)
    if not data:
        print("DOWNLOAD_FAILED empty csv from box")
        return 1
    name = os.path.basename(csv_path)
    for d in DL_DIRS:
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, name), "wb") as f:
            f.write(data)
    print("CSV: %s" % os.path.join(DL_DIRS[0], name))
    print("COPIED: %s" % ", ".join(DL_DIRS))
    return 0


if __name__ == "__main__":
    sys.exit(main())
