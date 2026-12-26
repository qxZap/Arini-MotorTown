"""Button and regression harness for the vehicle workbench (headless Chromium via Playwright).

    python workbench/test_ui.py [--port 18765] [--car KEY] [--boat KEY] [--quick]

Starts its own serve.py on --port (never touches 8765), loads one car and one boat, visits every tab and, per tab:
clicks every non-destructive button (class "danger" and the remove crosses are skipped, confirm() dialogs are accepted),
changes every number input and select, and after EACH action checks that the active tab did not change (unless the button
carries data-nav="<tab>": an explicit navigation), and that there were no console errors and no page errors.
In the Scene tab it also selects one item per group and runs the same pass over the selected item's fields.
Then the extra checks: WASD camera, G/R gizmo keys, the dashboard designer (add, drag, undo/redo), mirror create + frame.
Nothing is saved: the page is never sent Ctrl+S and the top bar's Save is never clicked.
Exit code 0 = all pass.
"""
import argparse, os, subprocess, sys, time, urllib.request
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
CONTROLS = "button, input[type=number], select, input[type=checkbox]"


def wait_server(url, t=20):
    end = time.time() + t
    while time.time() < end:
        try: urllib.request.urlopen(url + "/api/vehicles", timeout=2).read(); return
        except Exception: time.sleep(0.3)
    raise SystemExit("server did not start")


class Run:
    def __init__(s, page):
        s.page, s.errors, s.rows, s.fails = page, [], {}, []
        page.on("console", lambda m: m.type == "error" and "favicon" not in m.text and s.errors.append("console: " + m.text[:200]))
        page.on("pageerror", lambda e: s.errors.append("pageerror: " + str(e)[:200]))
        page.on("dialog", lambda d: d.accept())

    def tab(s): return s.page.evaluate("document.querySelector('#tabs button.on')?.dataset.t")

    def check(s, veh, where, what, expect):
        s.page.wait_for_timeout(40)
        got, errs = s.tab(), s.errors[:]; s.errors.clear()
        r = s.rows.setdefault((veh, where), [0, 0])
        r[0] += 1
        if got != expect or errs:
            r[1] += 1; s.fails.append(f"{veh} / {where} / {what}: tab {expect} -> {got}" + (f"; {errs}" if errs else ""))
            if got != expect and expect: s.goto(expect)      # count each jump once, not every control after it

    def describe(s, el):
        return el.evaluate("e => (e.tagName + ' ' + (e.textContent || '').trim().slice(0, 24) + ' ' + (e.closest('.row')?.querySelector('label')?.textContent || '')).trim()")

    def exercise(s, veh, where, root, expect):
        """every control under root, by index (the pane re-renders after most actions, so handles go stale)"""
        i, added, n = 0, set(), 0
        while n < 400:         # cap: a pass that keeps finding new controls is a harness bug, not coverage
            loc = s.page.locator(root).locator(CONTROLS)
            if i >= loc.count(): break
            el = loc.nth(i); i += 1; n += 1; what = "?"
            try:
                if not el.is_visible(): continue
                info = el.evaluate("e => ({tag: e.tagName, type: e.type, cls: e.className, txt: (e.textContent||'').trim(), nav: e.dataset.nav || '', dis: e.disabled, n: e.options ? e.options.length : 0, v: e.value, step: e.step})")
                if info["dis"]: continue
                what = s.describe(el)
                if info["tag"] == "BUTTON":
                    if "danger" in info["cls"] or info["txt"] in ("✕", "clear", "remove", "delete"): continue
                    if info["txt"].startswith("+"):        # an adder inserts rows above itself: click each one once per pass
                        if info["txt"] in added: continue
                        added.add(info["txt"])
                    el.click(timeout=2000)
                    s.check(veh, where, what, info["nav"] or expect)
                    if info["nav"] and info["nav"] != expect: s.goto(expect)
                elif info["tag"] == "SELECT":
                    if info["n"] < 2: continue
                    idx = el.evaluate("e => (e.selectedIndex + 1) % e.options.length")
                    el.select_option(index=idx, timeout=2000); s.check(veh, where, "select " + what, expect)
                elif info["type"] == "checkbox":
                    el.click(timeout=2000); s.check(veh, where, "checkbox " + what, expect)
                    loc2 = s.page.locator(root).locator(CONTROLS)
                    if i - 1 < loc2.count() and loc2.nth(i - 1).is_visible():      # put it back
                        loc2.nth(i - 1).click(timeout=2000); s.check(veh, where, "checkbox back " + what, expect)
                else:
                    v = float(info["v"]) if info["v"] not in ("", None) else 1.0
                    el.fill(str(round(v + (float(info["step"]) if info["step"] not in ("", "any") else 1), 3)), timeout=2000)
                    s.check(veh, where, "number " + what, expect)
            except Exception as e:
                r = s.rows.setdefault((veh, where), [0, 0]); r[0] += 1; r[1] += 1
                s.fails.append(f"{veh} / {where} / control {i - 1} ({what}): {str(e).splitlines()[0][:160]}")
                s.goto(expect)

    def goto(s, t):
        s.page.click(f"#tabs button[data-t='{t}']"); s.page.wait_for_timeout(30)

    def open(s, key):
        s.page.click(f"#svlist li[data-k='{key}']")
        s.page.wait_for_function("document.querySelector('#status').className === 'ok' || document.querySelector('#status').className === 'err'", timeout=60000)
        s.page.wait_for_timeout(200)

    def extra(s, veh, name, fn):
        r = s.rows.setdefault((veh, name), [0, 0]); r[0] += 1
        try:
            msg = fn()
            if msg: raise AssertionError(msg)
            if s.errors: raise AssertionError(str(s.errors))
        except Exception as e:
            r[1] += 1; s.fails.append(f"{veh} / {name}: {str(e).splitlines()[0][:200]}")
        s.errors.clear()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--port", type=int, default=18765)
    ap.add_argument("--car", default=None); ap.add_argument("--boat", default="TenderBoat"); ap.add_argument("--ref", default="ref:Lomax"); ap.add_argument("--quick", action="store_true")
    ap.add_argument("--headed", action="store_true")
    ap.add_argument("--software", action="store_true", help="old SwiftShader software GL (headless); default is the GPU, window parked off screen")
    a = ap.parse_args()
    url = f"http://127.0.0.1:{a.port}"
    srv = subprocess.Popen([sys.executable, os.path.join(HERE, "serve.py"), "--port", str(a.port)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        wait_server(url)
        with sync_playwright() as p:
            # WebGL: headless falls back to SwiftShader, which can make the 3D view slow, blank or wrong; so the GPU by default
            if a.software: b = p.chromium.launch(headless=not a.headed, args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
            else: b = p.chromium.launch(headless=False, args=["--ignore-gpu-blocklist", "--enable-gpu-rasterization", "--use-angle=d3d11", "--enable-webgl", "--window-position=-2400,0"])
            ctx = b.new_context(viewport={"width": 1440, "height": 860}); ctx.grant_permissions(["clipboard-read", "clipboard-write"], origin=url)
            page = ctx.new_page(); R = Run(page)
            page.goto(url); page.wait_for_selector("#svlist li")
            car = a.car or page.evaluate("[...document.querySelectorAll('#svlist li')].find(l => !l.dataset.k.startsWith('kit:') && l.querySelector('.k').textContent === '')?.dataset.k")
            for veh in [car, a.boat, a.ref]:
                R.open(veh); R.errors.clear()
                tabs = page.evaluate("[...document.querySelectorAll('#tabs button')].map(b => b.dataset.t)")
                for t in tabs:
                    print(f"... {veh} / {t}", flush=True)
                    R.goto(t); R.check(veh, t, "visit", t)
                    if t == "dash" and page.locator("#pane button", has_text="twin round").count():      # a dashboard to edit
                        page.locator("#pane button", has_text="twin round").first.click(); R.check(veh, t, "create twin round", t)
                    if not a.quick: R.exercise(veh, t, "#pane", t)
                    if t == "dash" and page.locator("#designer").count(): R.exercise(veh, "dash designer", "#designer", t)
                    if t == "scene":
                        seen = set()
                        n = page.locator(".tree .it").count()
                        for k in range(n):
                            it = page.locator(".tree .it").nth(k)
                            if k >= page.locator(".tree .it").count(): break
                            iid = it.get_attribute("data-id") or ""
                            grp = iid.split(":")[0]
                            if grp in seen: continue
                            seen.add(grp)
                            it.click(); R.check(veh, "scene items", "select " + iid, "scene")
                            if not a.quick: R.exercise(veh, "scene fields", "#fields", "scene")
                extras(R, veh)
            for veh in ("SuperYacht", "CarFerry"):       # lamp folders: the light carries its fixture meshes
                R.open(veh); R.errors.clear(); R.goto("scene")
                R.extra(veh, "lamp folder", lambda: lamp_folder(R))
            b.close()
    finally:
        srv.terminate()
    w = max(len(f"{v} / {t}") for v, t in R.rows) + 2
    print(f"\n{'vehicle / area':<{w}} {'actions':>7} {'fail':>5}  result")
    for (v, t), (n, f) in R.rows.items(): print(f"{v + ' / ' + t:<{w}} {n:>7} {f:>5}  {'PASS' if not f else 'FAIL'}")
    print(f"\n{sum(n for n, _ in R.rows.values())} actions, {len(R.fails)} failures")
    for f in R.fails[:60]: print("  FAIL", f)
    sys.exit(1 if R.fails else 0)


def lamp_folder(R):
    """a lamp with fixture meshes is a folder: clicking its mesh in the 3D view selects the lamp, G / R moves and turns
    every member rigidly (offsets kept), ▸ opens it and a member moves alone"""
    page = R.page
    i = page.evaluate("wb.doc().spotlights.findIndex(l => l.members?.length)")
    if i < 0: return "no lamp with fixture members"
    page.click(f".tree .it[data-id='spot:{i}']"); page.keyboard.press("f")
    # the member's mesh (an FBX, loaded async) must carry the FOLDER's id: wait for it, then click it on screen
    page.wait_for_function(f"wb.items().some(it => it.id === 'lampm:{i}:0' && (() => {{ let ok = false; it.handle.traverse(o => {{ if (o.isMesh && o.userData.itemId === 'spot:{i}') ok = true; }}); return ok; }})())", timeout=30000)
    page.keyboard.press("Escape")
    xy = page.evaluate(f"""(() => {{ const it = wb.items().find(x => x.id === 'lampm:{i}:0'); let m = null;
        it.handle.traverse(o => {{ if (!m && o.isMesh && o.userData.itemId === 'spot:{i}') m = o; }});
        m.geometry.computeBoundingBox(); const v = m.geometry.boundingBox.getCenter(wb.camera.position.clone()).applyMatrix4(m.matrixWorld).project(wb.camera);
        const r = document.querySelector('#view > canvas').getBoundingClientRect();
        return [r.left + (v.x + 1) / 2 * r.width, r.top + (1 - v.y) / 2 * r.height]; }})()""")
    page.mouse.click(xy[0], xy[1]); page.wait_for_timeout(100)
    got = page.evaluate("wb.selected()")
    if got != f"spot:{i}": return f"clicking the fixture mesh selected {got}, wanted the lamp spot:{i}"
    # move + turn the folder (what the gizmo does): +100 cm X, +30 deg yaw; every member keeps its offset and its relative
    # turn in the light's frame (checked as quaternions: Euler angles alias at pitch -90)
    r = page.evaluate(f"""(() => {{ const l = wb.doc().spotlights[{i}], it = wb.items().find(x => x.id === 'spot:{i}');
        const D = Math.PI / 180, E = wb.camera.rotation.clone(), Q = () => wb.camera.quaternion.clone();
        const rq = r => Q().setFromEuler(E.clone().set((r[2] || 0) * D, -(r[0] || 0) * D, -(r[1] || 0) * D, 'ZYX'));
        const rel = (lr, mr) => rq(lr).invert().multiply(rq(mr));
        const loc = v => wb.camera.position.clone().set(v[0], -v[1], v[2]);
        const off = (lp, lr, mp) => loc(mp).sub(loc(lp)).applyQuaternion(rq(lr).invert());
        const b = l.members.map(m => ({{ q: rel(l.rot, m.rot), o: off(l.loc, l.rot, m.loc), p: [...m.loc] }}));
        it.handle.position.x += 100; it.handle.rotateOnWorldAxis(wb.camera.up.clone().set(0, 0, 1), -Math.PI / 6); it.fromHandle();
        return l.members.map((m, k) => ({{ turn: rel(l.rot, m.rot).angleTo(b[k].q), off: off(l.loc, l.rot, m.loc).distanceTo(b[k].o),
                                           moved: loc(m.loc).distanceTo(loc(b[k].p)) }})); }})()""")
    for m in r:
        if m["turn"] > 0.002 or m["off"] > 0.1: return f"a member did not move rigidly with its lamp: {r}"
        if m["moved"] < 50: return f"a member did not move with its lamp: {r}"
    # open the folder, select the member alone, move it: the lamp stays
    page.locator(f".tree .it[data-id='spot:{i}'] .fold").click()
    if not page.locator(f".tree .it[data-id='lampm:{i}:0']").count(): return "the folder did not open"
    page.click(f".tree .it[data-id='lampm:{i}:0']")
    r2 = page.evaluate(f"""(() => {{ const l = wb.doc().spotlights[{i}], it = wb.items().find(x => x.id === 'lampm:{i}:0'), l0 = [...l.loc];
        it.handle.position.z += 30; it.fromHandle(); return {{ sel: wb.selected(), l0, l1: l.loc }}; }})()""")
    if r2["sel"] != f"lampm:{i}:0" or r2["l0"] != r2["l1"]: return f"moving the member alone: {r2}"


def extras(R, veh):
    page = R.page
    if veh.startswith("ref:"):          # a reference vehicle: read-only, its meshes and cargo box shown, never saved
        def ref():
            d = page.evaluate("({ro: !!wb.doc().readonly, cargo: wb.items().filter(i => i.group === 'cargo_spaces').length, tabs: [...document.querySelectorAll('#tabs button')].map(b => b.dataset.t)})")
            if not d["ro"] or not d["cargo"]: return f"reference not read-only or no cargo box: {d}"
            if d["tabs"] != ["scene", "view", "json"]: return f"reference tabs {d['tabs']}"
            page.keyboard.press("Control+s"); page.wait_for_timeout(300)
            if "read-only" not in page.evaluate("document.querySelector('#status').textContent"): return "Ctrl+S on a reference did not refuse"
        R.extra(veh, "reference read-only", ref)
        return
    def wasd():
        R.goto("mirrors")
        box = page.locator("#view > canvas").bounding_box()
        page.mouse.move(box["x"] + box["width"] * 0.6, box["y"] + box["height"] / 2)
        p0 = page.evaluate("wb.camera.position.toArray()")
        page.keyboard.down("w"); page.wait_for_timeout(400); page.keyboard.up("w")
        p1 = page.evaluate("wb.camera.position.toArray()")
        if sum((x - y) ** 2 for x, y in zip(p0, p1)) < 1: return "W did not move the camera"
        page.keyboard.down("e"); page.wait_for_timeout(250); page.keyboard.up("e")
        p2 = page.evaluate("wb.camera.position.toArray()")
        if p2[2] <= p1[2]: return "E did not raise the camera"
        if R.tab() != "mirrors": return "WASD changed the tab"
    R.extra(veh, "WASD camera", wasd)
    def gizmo():
        page.keyboard.press("r")
        if "on" not in page.get_attribute("#bRot", "class"): return "R did not select rotate"
        page.keyboard.press("g")
        if "on" not in page.get_attribute("#bMove", "class"): return "G did not select move"
    R.extra(veh, "G/R gizmo keys", gizmo)
    def mirrors():
        R.goto("mirrors")
        btn = page.locator("#pane button", has_text="create mirrors")
        if not btn.count(): return "no 'create mirrors' button"
        btn.click()
        d = page.evaluate("({r: !!wb.doc().room_mirror, l: !!wb.doc().side_mirrors.L, rr: !!wb.doc().side_mirrors.R})")
        if not all(d.values()): return f"create mirrors left one missing {d}"
        page.fill("#pane input[data-k='extra-name']", "TruckWide_L"); page.locator("#pane button", has_text="+ extra mirror").click()
        if not page.evaluate("wb.doc().extra_mirrors?.some(m => m.name === 'TruckWide_L')"): return "extra mirror not added"
        if page.evaluate("!wb.items().some(i => i.group === 'extra_mirrors')"): return "extra mirror not a scene item"
        if R.tab() != "mirrors": return "tab changed"
    R.extra(veh, "mirror create", mirrors)
    def designer():
        R.goto("dash")
        if not page.evaluate("!!wb.doc().dashboard?.car_dash"): page.locator("#pane button", has_text="twin round").first.click()
        if not page.locator("#designer canvas").count(): return "no designer canvas"
        n0 = page.evaluate("wb.designer.elements().length")
        page.locator("#designer button", has_text="+ rect pod").click()
        if page.evaluate("wb.designer.elements().length") != n0 + 1: return "add did not add"
        page.locator("#designer button[title^='undo']").click()
        if page.evaluate("wb.designer.elements().length") != n0: return "undo did not remove"
        page.locator("#designer button[title^='redo']").click()
        if page.evaluate("wb.designer.elements().length") != n0 + 1: return "redo did not re-add"
        # drag the selected element 2 cm to the right (snapping off: it would legitimately pull the result)
        page.evaluate("for (const k of ['grid', 'snap']) document.querySelector(`#designer [data-k=${k}]`).checked = false")
        e = page.evaluate("(() => { const d = wb.designer; const el = d.elements().at(-1); const p = d.toPx(el.y, el.z); const r = document.querySelector('#designer canvas').getBoundingClientRect(); return {x: r.left + p[0], y: r.top + p[1], y0: el.y, k: d.pxPerCm(), id: el.id}; })()")
        page.mouse.move(e["x"], e["y"]); page.mouse.down(); page.mouse.move(e["x"] + 2 * e["k"], e["y"], steps=4); page.mouse.up()
        y1 = page.evaluate(f"wb.designer.elements().find(e => e.id === '{e['id']}').y")
        if abs(y1 - e["y0"] - 2) > 0.6: return f"drag moved {y1 - e['y0']} cm, wanted ~2"
        if R.tab() != "dash": return "tab changed"
    R.extra(veh, "dash designer", designer)


if __name__ == "__main__":
    main()
