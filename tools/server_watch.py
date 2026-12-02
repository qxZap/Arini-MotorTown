"""Server Watch: who is on the dedicated server, everything they do that the server reports, and who may stay.

Runs beside the server (python server_watch.py). Two sources, both the server's own:
  * the server log (Saved\\ServerLog\\motortown.log): every line copied to log.txt; logins, logouts, level changes,
    chat, kicks and bans parsed into events.jsonl
  * the Host Web API (bEnableHostWebAPIServer in DedicatedServerConfig.json): /player/list every POLL seconds ->
    players.jsonl (name, Steam id, character, location, vehicle, AFK) and roster.json (every player ever seen: names
    used, first/last seen, sessions, minutes played)
Control, in this folder:
  blocklist.txt  one Steam id (or exact name) per line, "# reason" after it: banned for good the moment they join
  allowlist.txt  if it has any id in it, only those players may stay: everyone else is kicked on join
Output: D:\\MTLiveMap\\server_watch\\<date>\\ ; blocklist/allowlist live in D:\\MTLiveMap\\server_watch\\.
The game connects over Steam P2P, so there are no IP addresses: the Steam id is the identity.
"""
import json, os, re, sys, time, urllib.parse, urllib.request, datetime

SERVER = r"D:\SteamLibrary\steamapps\common\Motor Town Behind The Wheel - Dedicated Server"
CONFIG = os.path.join(SERVER, "DedicatedServerConfig.json")
LOG = os.path.join(SERVER, r"MotorTown\Saved\ServerLog\motortown.log")
HOME = r"D:\MTLiveMap\server_watch"
POLL = 5

LOGIN = re.compile(r"Player Login: (.*) \((\d+)\)\s*$")
LOGOUT = re.compile(r"Player Logout: (.*?)(?: \((\d+)\))?\s*$")
LEVEL = re.compile(r"Player level changed\. Player=(.*) \((\d+)\) Level=(\w+)\((\d+)\)")
STAMP = re.compile(r"^\[(\d{4}\.\d\d\.\d\d-\d\d\.\d\d\.\d\d)\]\s?(.*)$")


def parse(line):
    """A server log line -> event dict (kind 'line' when nothing more specific matches)."""
    m = STAMP.match(line)
    at, text = (m.group(1), m.group(2)) if m else ("", line)
    for kind, rx in (("login", LOGIN), ("level", LEVEL), ("logout", LOGOUT)):
        g = rx.search(text)
        if g:
            e = {"at": at, "kind": kind, "name": g.group(1), "id": g.group(2) or ""}
            if kind == "level":
                e.update(level=g.group(3), value=int(g.group(4)))
            return e
    low = text.lower()
    kind = "chat" if "chat" in low else "kick" if "kick" in low else "ban" if " ban" in low or low.startswith("ban") else "line"
    return {"at": at, "kind": kind, "text": text}


def read_list(path):
    """ids/names from a list file: one per line, '#' starts a comment (kept as the reason)."""
    out = {}
    if os.path.exists(path):
        for raw in open(path, encoding="utf-8", errors="replace"):
            key, _, why = raw.partition("#")
            if key.strip():
                out[key.strip()] = why.strip()
    return out


class Api:
    def __init__(self):
        c = json.load(open(CONFIG, encoding="utf-8-sig"))
        self.on = bool(c.get("bEnableHostWebAPIServer"))
        self.base = f"http://127.0.0.1:{c.get('HostWebAPIServerPort', 8080)}"
        self.pw = c.get("HostWebAPIServerPassword", "")

    def call(self, method, path, **params):
        q = urllib.parse.urlencode(dict(password=self.pw, **params))
        req = urllib.request.Request(f"{self.base}{path}/?{q}", method=method, data=b"" if method == "POST" else None)
        with urllib.request.urlopen(req, timeout=5) as r:
            return json.loads(r.read().decode("utf-8", "replace"))


def main():
    day = os.path.join(HOME, datetime.date.today().isoformat())
    os.makedirs(day, exist_ok=True)
    for f in ("blocklist.txt", "allowlist.txt"):
        p = os.path.join(HOME, f)
        if not os.path.exists(p):
            open(p, "w", encoding="utf-8").write(f"# {f}: one Steam id (or exact player name) per line, '# reason' after it\n")
    roster_path = os.path.join(HOME, "roster.json")
    roster = json.load(open(roster_path, encoding="utf-8")) if os.path.exists(roster_path) else {}
    api = Api()
    print("server watch:", day, "| web api", "on" if api.on else "OFF (set bEnableHostWebAPIServer: player list, kicks and bans need it)")
    out = lambda name: open(os.path.join(day, name), "a", encoding="utf-8")
    pos, size, online, acted = 0, -1, {}, set()

    def act(pid, name, why, ban):
        if not api.on or (pid, ban) in acted:
            return
        acted.add((pid, ban))
        try:
            r = api.call("POST", "/player/ban" if ban else "/player/kick", unique_id=pid, reason=why, **({"hours": 0} if ban else {}))
            msg = r.get("message")
        except Exception as ex:
            msg = f"failed: {ex}"
        with out("events.jsonl") as f:
            f.write(json.dumps({"at": time.strftime("%Y.%m.%d-%H.%M.%S"), "kind": "watch-ban" if ban else "watch-kick", "id": pid, "name": name, "reason": why, "result": msg}) + "\n")
        print("ban" if ban else "kick", name, pid, why, "->", msg)

    def judge(pid, name):
        block, allow = read_list(os.path.join(HOME, "blocklist.txt")), read_list(os.path.join(HOME, "allowlist.txt"))
        if pid in block or name in block:
            act(pid, name, block.get(pid) or block.get(name) or "blocklist", True)
        elif allow and pid not in allow and name not in allow:
            act(pid, name, "not on this server's allow list", False)

    last_poll = 0
    while True:
        # the log: copy new lines, parse them (the file is rewritten when the server restarts)
        if os.path.exists(LOG):
            s = os.path.getsize(LOG)
            if s < size:
                pos = 0
            size = s
            with open(LOG, "rb") as f:
                f.seek(pos)
                chunk = f.read()
                pos = f.tell()
            if chunk:
                with out("log.txt") as raw, out("events.jsonl") as ev:
                    for line in chunk.decode("utf-8", "replace").splitlines():
                        raw.write(line + "\n")
                        e = parse(line)
                        if e["kind"] != "line":
                            ev.write(json.dumps(e) + "\n")
                        if e["kind"] == "login":
                            r = roster.setdefault(e["id"], {"names": [], "first": e["at"], "sessions": 0, "minutes": 0})
                            if e["name"] not in r["names"]:
                                r["names"].append(e["name"])
                            r["last"] = e["at"]; r["sessions"] += 1
                            judge(e["id"], e["name"])
        # the player list: who is on, where, in what
        if api.on and time.time() - last_poll >= POLL:
            last_poll = time.time()
            try:
                r = api.call("GET", "/player/list")
                if not r.get("succeeded"):
                    raise RuntimeError(r.get("message"))
                data = r.get("data") or {}
                now = {p["unique_id"]: p for p in data.values()}
                with out("players.jsonl") as f:
                    f.write(json.dumps({"at": time.strftime("%Y.%m.%d-%H.%M.%S"), "players": list(now.values())}) + "\n")
                for pid, p in now.items():
                    r = roster.setdefault(pid, {"names": [], "first": time.strftime("%Y.%m.%d-%H.%M.%S"), "sessions": 0, "minutes": 0})
                    if p.get("name") and p["name"] not in r["names"]:
                        r["names"].append(p["name"])
                    r["minutes"] = round(r.get("minutes", 0) + POLL / 60, 2)
                    r["last"] = time.strftime("%Y.%m.%d-%H.%M.%S")
                    r["character_guid"] = p.get("character_guid", r.get("character_guid"))
                    judge(pid, p.get("name", ""))
                acted = {a for a in acted if a[0] in now}  # someone who left and comes back is judged again
                online = now
            except Exception as ex:
                if online or not getattr(api, "told", False):
                    print("web api:", ex); api.told = True
                online = {}
            json.dump(roster, open(roster_path, "w", encoding="utf-8"), indent=1)
        time.sleep(1)


def demo():
    assert parse("[2025.03.21-15.31.55] Player Login: Pompiliu_LPD (76561198231558864)") == {"at": "2025.03.21-15.31.55", "kind": "login", "name": "Pompiliu_LPD", "id": "76561198231558864"}
    assert parse("[2025.03.21-15.32.22] Player Logout: Pompiliu_LPD")["kind"] == "logout"
    e = parse("[2025.08.25-13.46.59] Player level changed. Player=qxZap[SLE] (76561198231558864) Level=CL_Taxi(1533)")
    assert e["kind"] == "level" and e["name"] == "qxZap[SLE]" and e["value"] == 1533, e
    assert parse("[2025.08.25-13.46.59] Session created!")["kind"] == "line"
    import tempfile
    p = os.path.join(tempfile.mkdtemp(), "l.txt")
    open(p, "w").write("# header\n76561198000000001 # griefing\nSomeName\n")
    assert read_list(p) == {"76561198000000001": "griefing", "SomeName": ""}
    print("demo ok")


if __name__ == "__main__":
    demo() if sys.argv[1:] == ["demo"] else main()
