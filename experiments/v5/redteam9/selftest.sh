#!/bin/bash
# bash selftest.sh WORKFOLDER A|procs|new|lean|sample|before : the tests of the two gates themselves; output in selftest/, work in a new folder under WORKFOLDER. At most 4 programs at a time.
cd "$(dirname "$0")"; export P=/d/Stock/sr/venv/Scripts/python.exe W=$1/run-$2-$(date +%s) PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1; mkdir -p selftest "$W"
one(){ g=$1; n=$2; f=$3; shift 3; $P $g $f "$W/$n" "$@" > selftest/$n.txt 2>&1; echo "$n: $(tail -n 1 selftest/$n.txt)"; }; export -f one
par(){ tr '\n' '\0' | xargs -0 -P "$1" -I{} bash -c '{}'; }
case $2 in
A) $P testA.py;;                                                                             # all wrong answers of part A, in one process
procs) one gateA.py A-real-good fakes/A_good.py --jobs 3; printf '%s\n' "one gateA.py A-real-slow fakes/A_slow.py --sample 9 --no-load --jobs 1" "one gateA.py A-real-crash fakes/A_crash.py --sample 9 --no-load --jobs 1" | par 2; one gateA.py A-real-busy fakes/A_busy.py --sample 9 --jobs 1;;
new) for m in good old_evidence rises_none rises_false drops_can keeps_warning short_counts held_only grows loses_refutation other_method verified other_condition trusts_proofs trusts_counts invents_condition; do echo "one gate4.py B-$m fakes/B_$m.py --new-only --sample 2 --jobs 1"; done | par 3;;
lean) for m in good trusts_notes refuses_notes keeps_note; do echo "one gate4.py L-$m fakes/B_$m.py \$P RULES.md --lean-only --jobs 1"; done | par 3;;      # the stand-ins do not start Lean
sample) one gate4.py B-sample-good fakes/B_good.py --sample 12 --jobs 3;;
before) one gateA.py A-before ../w50case/before.exe; one gate4.py B-before ../w50case/before.exe;;
esac
echo done
