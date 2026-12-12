"""Standalone keep-alive helper — runs independent of the AltGrid app so
clients stay alive without restarting anything. Nudges one due client per
pass on a round-robin, no input-lull guard (it starved nudges in the app).

Stop it by killing the pythonw process or deleting the .running sentinel.
"""

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import launcher
import store

# the live data is the exe's store next to it on the Desktop, not the repo copy
store.DATA_FILE = r"C:\Users\brady\OneDrive\Desktop\data.json"

SENTINEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_afk_helper.running")
open(SENTINEL, "w").write(str(os.getpid()))

_due: dict[str, float] = {}
INTERVAL = 300.0  # each client nudged at least this often


def targets():
    out = []
    clients = launcher.roblox_clients()
    btid_map = {c["btid"]: c for c in clients if c["btid"]}
    for acc in store.list_accounts():
        if not acc.get("keep_active"):
            continue
        c = btid_map.get(acc.get("btid") or "")
        if not c:
            continue
        hwnd = launcher.find_window_for_pid(c["pid"])
        if hwnd:
            out.append((acc.get("btid") or str(acc["user_id"]), hwnd,
                        acc.get("afk_key") or "W", bool(acc.get("afk_return", True))))
    return out


def main():
    import random
    while os.path.exists(SENTINEL):
        try:
            now = time.time()
            for tid, hwnd, key, go_back in targets():
                _due.setdefault(tid, now)  # first sighting: due soon
                if now >= _due[tid]:
                    launcher.inject_activity(hwnd, key=key, go_back=go_back)
                    _due[tid] = time.time() + INTERVAL - 60 + random.uniform(0, 90)
                    break  # one per pass — keeps flicker spread out
            time.sleep(20)
        except Exception:
            time.sleep(20)


try:
    main()
finally:
    try:
        os.remove(SENTINEL)
    except OSError:
        pass
