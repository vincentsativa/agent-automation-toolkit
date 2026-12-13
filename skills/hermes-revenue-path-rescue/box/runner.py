"""Batch runner: 3 workers, one browser process per worker, resume, DONE file.

Every finished row is appended (and flushed) before the next path starts, so a
run that is paused by InstaBox max-run or killed outright resumes with nothing
lost and nothing scanned twice.
"""
import argparse
import csv
import json
import multiprocessing as mp
import os
import sys
import time
import traceback
from datetime import datetime, timezone

import revenue_path_scan as rps

RESULT_ORDER = ["qualified", "defect_codes", "severity", "evidence_path", "measured_at", "notes"]
INPUT_ORDER = ["business_name", "website", "revenue_path_url", "platform", "contact",
               "expected", "cms", "contact_source", "slug", "osm_id"]
HEADER = RESULT_ORDER + INPUT_ORDER

BROWSER_RECYCLE = 10
PAUSE_BETWEEN = 2.0
PATH_BUDGET = 45.0


def log(msg):
    stamp = datetime.now(timezone.utc).strftime("%H:%M:%SZ")
    print("[%s] %s" % (stamp, msg), flush=True)


def read_rows(path):
    with open(path, "r", encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def done_slugs(results_path, input_path):
    done = set()
    if os.path.exists(results_path):
        for row in read_rows(results_path):
            if row.get("slug"):
                done.add(row["slug"])
    return done


def worker(worker_id, task_queue, result_queue, platforms_path, run_dir, limit_per_worker):
    try:
        from playwright.sync_api import sync_playwright
    except Exception as exc:
        result_queue.put({"worker": worker_id, "fatal": "playwright import failed: %s" % exc})
        return

    platforms = rps.load_platforms(platforms_path)
    handled = 0
    with sync_playwright() as pw:
        browser = None
        try:
            browser = rps.make_browser(pw)
        except Exception as exc:
            result_queue.put({"worker": worker_id, "fatal": "browser launch failed: %s" % exc})
            return
        while True:
            try:
                index, row = task_queue.get(timeout=5)
            except Exception:
                break
            if row is None:
                break
            if handled and handled % BROWSER_RECYCLE == 0:
                try:
                    browser.close()
                except Exception:
                    pass
                browser = rps.make_browser(pw)
            slug = row.get("slug") or "row%s" % index
            evidence_dir = os.path.join(run_dir, "evidence", slug)
            started = time.time()
            log("w%s start %s %s" % (worker_id, slug, row.get("revenue_path_url")))
            try:
                res = rps.scan_path(browser, row, platforms, evidence_dir)
            except Exception as exc:
                res = {"qualified": False, "defect_codes": "SCAN_FAILED", "severity": "",
                       "measured_at": rps.now_iso(),
                       "notes": "scanner raised: %s" % str(exc)[:300] + " | " + traceback.format_exc()[-300:]}
            elapsed = round(time.time() - started, 2)
            res["evidence_path"] = os.path.join("evidence", slug)
            res.setdefault("notes", "")
            res["notes"] = (res["notes"] + (" | " if res["notes"] else "") +
                            "runner_elapsed=%ss" % elapsed)[:1800]
            if elapsed > PATH_BUDGET + 5:
                res["notes"] += " | OVER_BUDGET"
            for key in INPUT_ORDER:
                res[key] = row.get(key, "")
            res["worker"] = worker_id
            result_queue.put(res)
            log("w%s done %s codes=%s elapsed=%ss" % (worker_id, slug, res["defect_codes"], elapsed))
            handled += 1
            time.sleep(PAUSE_BETWEEN)
            if limit_per_worker and handled >= limit_per_worker:
                break
        try:
            browser.close()
        except Exception:
            pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--input", default=None)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--limit", type=int, default=0, help="0 = every unscanned row")
    ap.add_argument("--platforms", default=None)
    args = ap.parse_args()

    here = os.path.dirname(os.path.abspath(__file__))
    run_dir = os.path.abspath(args.run_dir)
    input_path = args.input or os.path.join(run_dir, "input.csv")
    platforms_path = args.platforms or os.path.join(here, "..", "config", "platforms.json")
    results_path = os.path.join(run_dir, "results.csv")
    done_path = os.path.join(run_dir, "DONE")

    os.makedirs(run_dir, exist_ok=True)
    if os.path.exists(done_path):
        log("DONE already present; not starting another batch in this run dir")
        return 0

    rows = read_rows(input_path)
    done = done_slugs(results_path, input_path)
    todo = [r for r in rows if r.get("slug") not in done]
    if args.limit:
        todo = todo[:args.limit]
    log("rows=%d already_done=%d todo=%d" % (len(rows), len(done), len(todo)))

    if not os.path.exists(results_path):
        with open(results_path, "w", encoding="utf-8", newline="") as fh:
            csv.DictWriter(fh, fieldnames=HEADER).writeheader()

    if not todo:
        with open(done_path, "w", encoding="utf-8") as fh:
            json.dump({"reason": "nothing to scan", "rows_done": 0, "qualified": 0,
                       "finished_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}, fh)
        return 0

    task_queue = mp.Queue()
    result_queue = mp.Queue()
    for item in enumerate(todo):
        task_queue.put(item)
    workers = []
    for i in range(1, args.workers + 1):
        p = mp.Process(target=worker, args=(i, task_queue, result_queue, platforms_path, run_dir, 0))
        p.start()
        workers.append(p)

    written = 0
    qualified = 0
    consecutive_fail = 0
    stop_reason = "batch complete"
    t0 = time.time()

    with open(results_path, "a", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=HEADER, extrasaction="ignore")
        pending = len(todo)
        while pending > 0:
            try:
                res = result_queue.get(timeout=60)
            except Exception:
                if not any(p.is_alive() for p in workers):
                    stop_reason = "workers exited with %d rows unaccounted for" % pending
                    break
                continue
            if res.get("fatal"):
                log("worker fatal: %s" % res["fatal"])
                pending -= 1
                consecutive_fail += 1
                if consecutive_fail >= 3:
                    stop_reason = "3 consecutive SCAN_FAILED"
                    break
                continue
            writer.writerow({k: res.get(k, "") for k in HEADER})
            fh.flush()
            os.fsync(fh.fileno())
            written += 1
            pending -= 1
            if res.get("qualified"):
                qualified += 1
                consecutive_fail = 0
            elif res.get("defect_codes") == "SCAN_FAILED":
                consecutive_fail += 1
            else:
                consecutive_fail = 0
            if consecutive_fail >= 3:
                stop_reason = "3 consecutive SCAN_FAILED"
                log("stopping: 3 consecutive SCAN_FAILED")
                break

    for p in workers:
        try:
            p.terminate()
            p.join(timeout=10)
        except Exception:
            pass

    with open(done_path, "w", encoding="utf-8") as fh:
        json.dump({"reason": stop_reason, "rows_done": written, "qualified": qualified,
                   "seconds": round(time.time() - t0, 1),
                   "finished_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}, fh, indent=2)
    log("DONE reason=%s written=%d qualified=%d seconds=%.1f" % (stop_reason, written, qualified, time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
