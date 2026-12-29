"""by hand in the open session: python hand.py "do ..." "key F" "hold W 1.5" "click x y" "shot tag" "chat #tp ..." "nap 3" "combo CTRL+SHIFT+L"; stops if another window is in front"""
import sys, time
A = sys.argv[1:]; sys.argv = ["sess.py", "hand"]; import sess as S
S.guard(); u = S.ab.u32
VK = dict(CTRL=0x11, SHIFT=0x10, SPACE=0x20, ESC=0x1B, ALT=0x12, TAB=9, PGUP=0x21, PGDN=0x22)
for a in A:
    c, _, r = a.partition(" ")
    if c == "do": S.do(r, ".")
    elif c == "nap": time.sleep(float(r))
    elif c == "shot": S.shot(r)
    elif c == "chat": S.chat_line(r)
    elif c == "click": x, y = map(int, r.split()); S.ab.click(x, y); time.sleep(.4)
    elif c in ("key", "hold", "combo"):
        w = r.split(); S.ab.focus(0); vs = [VK.get(k) or ord(k) for k in w[0].split("+")]
        for v in vs: u.keybd_event(v, u.MapVirtualKeyW(v, 0), 0, 0); time.sleep(.03)
        time.sleep(float(w[1]) if len(w) > 1 else .15)
        for v in reversed(vs): u.keybd_event(v, u.MapVirtualKeyW(v, 0), 2, 0)
        time.sleep(.3)
