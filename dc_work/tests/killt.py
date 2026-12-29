import psutil
for p in psutil.process_iter(["cmdline","name"]):
    c=p.info["cmdline"] or []
    if p.info["name"].lower().startswith("python") and c[-2:]==["sess.py","T"]: p.kill(); print("killed",p.pid)
