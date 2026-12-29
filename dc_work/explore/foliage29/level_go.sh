#!/bin/bash
# level_go.sh: takes the plants at the mine doors out of /Game/testeziarna and saves it. Game and editor CLOSED. ~10 min. Undo: copy the .bak back.
cd /d/MTLiveMap; L=dc_work/explore/foliage29/level; U="/c/Users/Milea/Documents/Unreal Projects/MTMapAddon/Content/testeziarna.umap"; B="$U.bak_2026-12-29_minefol"
for f in dc_work/GAME_LOCK dc_work/BUILD_LOCK; do [ -e $f ] && { echo "$f: $(cat $f)"; exit 1; }; done
tasklist | grep -qiE "motortown|UnrealEditor|MTBPInjector" && { echo "the game, the editor or a build is running"; exit 1; }
unset LEVEL_MERGE_JSON LEVEL_MERGE_DISTRICT LEVEL_MERGE_DRY MTMI_PARTS_DIR UE_LEVEL_WORKER_LEVEL MTMI_FOLIAGE_EXCLUDE MSYS_NO_PATHCONV
(set -C; echo "minefol | $(date +%H:%M)" > dc_work/UE_LOCK) || { echo "UE_LOCK: $(cat dc_work/UE_LOCK)"; exit 1; }
trap 'rm -f dc_work/UE_LOCK' EXIT
python - <<'P' || exit 1
import json
d = json.load(open("dc_work/racetrack/foliage_exclusion.json")); c = [q for q in d["chains"] if q["name"].startswith("Entrance ")]; assert c
json.dump(dict(chains=c, rasters=[]), open("dc_work/explore/foliage29/level/excl/foliage_exclusion.json", "w")); print(sum(len(q["pts"]) for q in c), "plants to clear")
P
cp "$U" "$B.new" && cmp "$U" "$B.new" && { [ -e "$B" ] && rm "$B.new" || mv "$B.new" "$B"; } || { echo "NO BACKUP"; exit 1; }      # a second run keeps the first backup
rm -f $L/report_*.json*; export UE_LEVEL_WORKER_NULLRHI=1 UE_LEVEL_WORKER_TIMEOUT=1800
python dc_work/editor/ue_level_worker.py $L/w_apply_save.py > $L/apply.log 2>&1      # its exit code is 1 after a save, by design: the report and the second run decide
[ -s $L/report_apply_save.json ] || { echo "NOT APPLIED"; tail -5 $L/apply.log; exit 1; }
python dc_work/editor/ue_level_worker.py $L/w_verify.py > $L/verify.log 2>&1 || { echo "VERIFY FAILED, undo with: cp \"$B\" \"$U\""; tail -5 $L/verify.log; exit 1; }
python - <<'P' || { echo "undo with: cp \"$B\" \"$U\""; exit 1; }
import json
L = "dc_work/explore/foliage29/level/report_"; a, v = json.load(open(L + "apply_save.json")), json.load(open(L + "verify.json"))
print("plants found", a["targets"], a["targets_per_type"]); assert a.get("saved") or not a["targets"], "not saved"
assert v["targets"] == 0 and v["total"] == a["total"] - a["targets"], (v["targets"], v["total"], a["total"])
assert v["counts"] == {k: n - a["targets_per_type"].get(k, 0) for k, n in a["counts"].items()}
print("LEVEL OK: reloaded,", v["total"], "plants left, 0 at the doors;", sum(v["kept_digest"][k] == q for k, q in a["kept_digest"].items()), "of", len(a["kept_digest"]), "kinds identical to the last digit")
P
echo "next: python from_editor.py (before the next full build)"
