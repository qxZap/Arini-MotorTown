"""MULTIPLAYER TESTS.md -> .txt, and a check: 34 cases in order, 10 marked, 3 lines each.  python mptxt.py ["next key" "wrong key"]"""
import re, sys, os
H = os.path.dirname(os.path.abspath(__file__)) + "/MULTIPLAYER TESTS"; s = open(H + ".md", encoding="utf8").read()
if len(sys.argv) == 3: s = s.replace("{NEXT KEY}", sys.argv[1]).replace("{WRONG KEY}", sys.argv[2]); open(H + ".md", "w", encoding="utf8", newline="\n").write(s)
c = re.findall(r"(?m)^\*\*(\d+)\. .*?\*\* \((TOP 10, )?(\d+) min\)\n(.*\n.*\n\[ \].*)", s)
assert [int(x[0]) for x in c] == list(range(1, 35)); assert sum(bool(x[1]) for x in c) == 10, sum(bool(x[1]) for x in c)
print("minutes: all", sum(int(x[2]) for x in c), "top 10", sum(int(x[2]) for x in c if x[1]), "| open placeholders:", re.findall(r"\{.*?\}", s))
t = re.sub(r"\|---.*\n", "", s); t = re.sub(r"(?m)^\| (.*?) \| (.*?) \|$", lambda m: f"  {m[1]}:  {m[2]}", t); t = re.sub(r"(?m)^#+ (.*)", lambda m: m[1].upper(), t).replace("**", "").replace("`", "").replace("  Place:  Line\n", "").replace("---\n", "-" * 60 + "\n")
open(H + ".txt", "w", encoding="utf8", newline="\r\n").write(t)
