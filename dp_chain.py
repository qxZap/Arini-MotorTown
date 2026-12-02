#!/usr/bin/env python3
"""dp_chain.py -- every delivery point on one page: where it is, what it takes, what it gives, and what looks wrong
(18 Nov 2026, user: "simply see the chain ... perhaps that way we could see issues as well").

    python dp_chain.py [-o dp_chain.html]

Reads the same config the builds do: delivery_points.json (Arini, positions from the editor shards / "world" / "beside")
and boat_dps.POINTS (Boater Town). A cargo is "taken" by a point that has it as a recipe input or in its demand list.
"""
import argparse
import base64
import html
import io
import json
import math
from pathlib import Path

REPO = Path(__file__).resolve().parent


def arini():
    import economy_report as er
    d, _cat, _custom, dps = er.load()
    co = er.coords(dps)
    for k, v in dps.items():                     # "beside": [key, dx, dy] (import_meshes places these the same way)
        b = v.get("beside")
        if b and k not in co and b[0] in co:
            co[k] = (co[b[0]][0] + float(b[1]), co[b[0]][1] + float(b[2]))
    out = []
    for k, v in dps.items():
        rec = v.get("recipes") or []
        out.append({"key": k, "name": v.get("label", k.replace("_", " ")), "mod": "Arini", "pos": co.get(k),
                    "takes": sorted({c for r in rec for c in (r.get("inputs") or {})} | set(v.get("demand") or {})),
                    "gives": sorted({c for r in rec for c in (r.get("outputs") or {})}),
                    "share": list(v.get("inventory_share") or []), "test": False})
    return out


def boater():
    import boat_dps as bd
    out = []
    for k, p in bd.POINTS.items():
        rec = p.get("recipes") or []
        takes = {c for r in rec for c in (r.get("inputs") or {})}
        gives = {c for r in rec for c in (r.get("outputs") or {})}
        if p.get("give_all"): gives |= set(bd.CARGO)
        if p.get("take_all"): takes |= set(bd.CARGO)
        x, y, _z = p["at"]
        ox, oy = p.get("point_offset", (0.0, 0.0))
        out.append({"key": k, "name": p["name"], "mod": "Boater Town", "pos": (x + ox, y + oy),
                    "takes": sorted(takes), "gives": sorted(gives), "share": [],
                    "test": bool(p.get("give_all") or p.get("take_all"))})
    return out


def issues(pts):
    """plain-English problems; the give-all / take-all test points are left out, or they would hide every gap"""
    real = [p for p in pts if not p["test"]]
    made = {c for p in real for c in p["gives"]}
    taken = {c for p in real for c in p["takes"]}
    out = []
    for c in sorted(made - taken):
        out.append(f"<b>{c}</b> is made at {', '.join(p['name'] for p in real if c in p['gives'])} but nothing takes it")
    for c in sorted(taken - made):
        out.append(f"<b>{c}</b> is taken at {', '.join(p['name'] for p in real if c in p['takes'])} but nothing on the map makes it"
                   " (fine if it comes from a vanilla point)")
    keys = {p["key"]: p for p in pts}
    for p in pts:
        if p["pos"] is None:
            out.append(f"<b>{p['name']}</b> ({p['key']}) has no position: no editor marker and no \"world\"")
        if not p["takes"] and not p["gives"]:
            out.append(f"<b>{p['name']}</b> ({p['key']}) neither takes nor gives anything")
        for s in p["share"]:
            if s not in keys:
                out.append(f"<b>{p['name']}</b> shares stock with <b>{s}</b>, which does not exist")
        seen, k = [], p["key"]                   # a share loop crashes every world load (18 Nov)
        while k in keys and keys[k]["share"]:
            if k in seen:
                out.append(f"SHARE LOOP (crashes the game on load): {' -> '.join(seen[seen.index(k):] + [k])}")
                break
            seen.append(k); k = keys[k]["share"][0]
    return sorted(set(out), key=lambda s: (not s.startswith("SHARE"), s))


def background(b):
    """the shipped world map, shrunk to 1600 px, as a data URI (None when the image is not there)"""
    src = REPO / b.get("image", "T_WorldMap_Jeju.png")
    if not src.is_file():
        return None
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    im = Image.open(src).convert("RGB"); im.thumbnail((1600, 1600))
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=78)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-o", "--out", default=str(REPO / "dp_chain.html"))
    a = ap.parse_args()
    pts = arini() + boater()
    b = json.loads((REPO / "worldmap_bounds.json").read_text(encoding="utf-8"))
    x0, x1, y0, y1 = b["min_x"], b["max_x"], b["min_y"], b["max_y"]
    S = 1000.0                                   # svg units across the map
    def xy(p):
        return ((p[0] - x0) / (x1 - x0) * S, (p[1] - y0) / (y1 - y0) * S)
    for p in pts:
        p["xy"] = [round(v, 1) for v in xy(p["pos"])] if p["pos"] else None
        p["off"] = bool(p["xy"]) and not (0 <= p["xy"][0] <= S and 0 <= p["xy"][1] <= S)
    iss = issues(pts) + [f"<b>{p['name']}</b> sits outside the map image" for p in pts if p["off"]]
    cargos = sorted({c for p in pts for c in p["takes"] + p["gives"]})
    e = html.escape
    data = json.dumps([{k: p[k] for k in ("key", "name", "mod", "takes", "gives", "share", "test", "xy")} for p in pts])
    bg = background(b)
    rows = "".join(
        f"<tr data-k='{e(p['key'])}'><td><b>{e(p['name'])}</b><br><small>{e(p['key'])} &middot; {p['mod']}"
        f"{' &middot; TEST' if p['test'] else ''}</small></td>"
        f"<td>{'%.0f, %.0f' % p['pos'] if p['pos'] else '<i>none</i>'}</td>"
        f"<td>{'all cargo' if p['test'] and len(p['takes']) > 40 else e(', '.join(p['takes'])) or '-'}</td>"
        f"<td>{'all cargo' if p['test'] and len(p['gives']) > 40 else e(', '.join(p['gives'])) or '-'}</td>"
        f"<td>{e(', '.join(p['share'])) or ''}</td></tr>" for p in sorted(pts, key=lambda p: p["name"]))
    page = f"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Delivery Chain</title><style>
:root{{--bg:#f4f5f3;--card:#fff;--ink:#16191a;--mut:#5d6663;--line:#d6dad6;--give:#1f8a4c;--take:#c4561c;--both:#6b4fc4;--dot:#28323a}}
@media (prefers-color-scheme:dark){{:root{{--bg:#111416;--card:#1a1f21;--ink:#e3e8e5;--mut:#8f9a96;--line:#2c3437;--give:#4fc283;--take:#ee8a55;--both:#a48cf0;--dot:#c9d2ce}}}}
body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,Segoe UI,sans-serif}}
.w{{max-width:1200px;margin:0 auto;padding:24px 16px 60px}} h1{{margin:0 0 4px}} .m{{color:var(--mut)}}
.top{{display:flex;gap:12px;flex-wrap:wrap;align-items:center;margin:16px 0}}
select,input{{font:inherit;padding:6px 8px;border:1px solid var(--line);border-radius:6px;background:var(--card);color:var(--ink)}}
.map{{position:relative;background:var(--card);border:1px solid var(--line);border-radius:8px;overflow:hidden}}
svg{{display:block;width:100%;height:auto}} circle{{cursor:pointer}}
.lg span{{display:inline-block;width:10px;height:10px;border-radius:50%;margin:0 4px 0 12px;vertical-align:middle}}
table{{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);margin-top:16px;font-size:14px}}
td,th{{padding:7px 9px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}} th{{color:var(--mut);font-weight:600}}
tr.hi{{background:color-mix(in srgb,var(--both) 14%,transparent)}} .iss li{{margin:3px 0}} .card{{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:10px 18px;margin-top:16px}}
#tip{{position:absolute;pointer-events:none;background:var(--card);border:1px solid var(--line);border-radius:6px;padding:6px 9px;font-size:13px;display:none;max-width:320px}}
.tw{{overflow-x:auto}}
</style></head><body><div class="w">
<h1>Delivery Chain</h1><div class="m">{len(pts)} delivery points &middot; {len(cargos)} cargos &middot; from delivery_points.json + boat_dps.py</div>
<div class="card iss"><b>Possible issues ({len(iss)})</b><ul>{''.join(f'<li>{i}</li>' for i in iss) or '<li>none found</li>'}</ul>
<small class="m">Give-all / take-all test points are left out of these checks.</small></div>
<div class="top"><label>Cargo <select id="cg"><option value="">(all points)</option>{''.join(f'<option>{e(c)}</option>' for c in cargos)}</select></label>
<label>Find <input id="q" placeholder="point name"></label>
<span class="lg"><span style="background:var(--give)"></span>gives<span style="background:var(--take)"></span>takes<span style="background:var(--both)"></span>both</span></div>
<div class="map"><svg viewBox="0 0 {S:.0f} {S:.0f}" id="s">{f'<image href="{bg}" x="0" y="0" width="{S:.0f}" height="{S:.0f}" opacity=".85"/>' if bg else ''}<g id="ln"></g><g id="dt"></g></svg><div id="tip"></div></div>
<div class="tw"><table><thead><tr><th>Point</th><th>World X, Y</th><th>Takes</th><th>Gives</th><th>Draws stock from</th></tr></thead><tbody id="tb">{rows}</tbody></table></div>
</div><script>
const P={data}, by=Object.fromEntries(P.map(p=>[p.key,p]));
const dt=document.getElementById('dt'), ln=document.getElementById('ln'), tip=document.getElementById('tip'), cg=document.getElementById('cg'), q=document.getElementById('q');
const NS='http://www.w3.org/2000/svg';
function draw(){{
  const c=cg.value, f=q.value.toLowerCase(); dt.innerHTML=''; ln.innerHTML='';
  const css=getComputedStyle(document.documentElement), col=k=>css.getPropertyValue(k).trim();
  if(c){{ // lines from every giver to every taker of the chosen cargo
    const G=P.filter(p=>p.xy&&p.gives.includes(c)), T=P.filter(p=>p.xy&&p.takes.includes(c));
    for(const g of G) for(const t of T) if(g!==t){{const l=document.createElementNS(NS,'line');
      l.setAttribute('x1',g.xy[0]);l.setAttribute('y1',g.xy[1]);l.setAttribute('x2',t.xy[0]);l.setAttribute('y2',t.xy[1]);
      l.setAttribute('stroke',col('--both'));l.setAttribute('stroke-opacity','.45');l.setAttribute('stroke-width','1.2');ln.appendChild(l);}}
  }}
  for(const p of P){{ for(const s of p.share){{const o=by[s]; if(!o||!p.xy||!o.xy) continue; const l=document.createElementNS(NS,'line');
      l.setAttribute('x1',p.xy[0]);l.setAttribute('y1',p.xy[1]);l.setAttribute('x2',o.xy[0]);l.setAttribute('y2',o.xy[1]);
      l.setAttribute('stroke',col('--dot'));l.setAttribute('stroke-dasharray','3 2');l.setAttribute('stroke-width','1');ln.appendChild(l);}} }}
  for(const p of P){{ if(!p.xy) continue;
    const g=c&&p.gives.includes(c), t=c&&p.takes.includes(c), dim=(c&&!g&&!t)||(f&&!p.name.toLowerCase().includes(f));
    const e=document.createElementNS(NS,'circle'); e.setAttribute('cx',p.xy[0]); e.setAttribute('cy',p.xy[1]); e.setAttribute('r',dim?3:5.5);
    e.setAttribute('fill',g&&t?col('--both'):g?col('--give'):t?col('--take'):col('--dot')); e.setAttribute('stroke','#fff'); e.setAttribute('stroke-width','1');
    e.setAttribute('opacity',dim?.25:1);
    e.onmousemove=ev=>{{const r=e.closest('.map').getBoundingClientRect(); tip.style.display='block';
      tip.style.left=Math.min(ev.clientX-r.left+12,r.width-330)+'px'; tip.style.top=(ev.clientY-r.top+12)+'px';
      const L=a=>a.length>40?'all cargo':(a.join(', ')||'-');
      tip.innerHTML='<b>'+p.name+'</b><br><small>'+p.key+' &middot; '+p.mod+'</small><br>takes: '+L(p.takes)+'<br>gives: '+L(p.gives)+(p.share.length?'<br>draws from: '+p.share.join(', '):'');}};
    e.onmouseleave=()=>tip.style.display='none';
    e.onclick=()=>{{document.querySelectorAll('tr.hi').forEach(r=>r.classList.remove('hi')); const r=document.querySelector(`tr[data-k="${{p.key}}"]`); if(r){{r.classList.add('hi'); r.scrollIntoView({{block:'center',behavior:'smooth'}});}}}};
    dt.appendChild(e);
  }}
  document.querySelectorAll('#tb tr').forEach(r=>{{const p=by[r.dataset.k];
    r.style.display=((!c||p.takes.includes(c)||p.gives.includes(c))&&(!f||p.name.toLowerCase().includes(f)))?'':'none';}});
}}
cg.onchange=draw; q.oninput=draw; draw();
</script></body></html>"""
    Path(a.out).write_text(page, encoding="utf-8")
    print(f"  chain report -> {a.out} ({len(pts)} points, {len(iss)} possible issues)")


if __name__ == "__main__":
    main()
