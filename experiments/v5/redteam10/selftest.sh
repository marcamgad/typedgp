#!/bin/bash
# bash selftest.sh WORKFOLDER A|procs|new|commands|lean|sample : the tests of the two gates themselves; output in selftest/, work in a new folder under WORKFOLDER. At most 3 programs at a time.
cd "$(dirname "$0")"; export P=/d/Stock/sr/venv/Scripts/python.exe W=$1/run-$2-$(date +%s) PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1; mkdir -p selftest "$W"
one(){ g=$1; n=$2; f=$3; shift 3; $P $g $f "$W/$n" "$@" > selftest/$n.txt 2>&1; echo "$n: $(tail -n 1 selftest/$n.txt)"; }; export -f one
par(){ tr '\n' '\0' | xargs -0 -P "$1" -I{} bash -c '{}'; }
case $2 in
A) $P testA5.py;;                                                                             # all wrong answers of part A, in one process
procs) one gateA5.py A-real-good fakes/A_good.py --jobs 3; printf '%s\n' "one gateA5.py A-real-slow fakes/A_slow.py --sample 9 --no-load --jobs 1" "one gateA5.py A-real-crash fakes/A_crash.py --sample 9 --no-load --jobs 1" | par 2; one gateA5.py A-real-busy fakes/A_busy.py --sample 9 --jobs 1;;
new) for m in good drops_can keeps_warning other_condition trusts_proofs invents_condition forgets_product keeps_forged shows_arrow; do echo "one gate5.py B-$m fakes/B_$m.py --new-only --part entries --jobs 1"; done | par 3;;
commands) for m in ${3:-good shows_status shows_history quiet_zero writes_bad second_entry says_nothing refuses_honest trusts_lean_record mends drops_honest no_new_event}; do echo "one gate5.py M-$m fakes/B_$m.py --part commands --sample 6 --jobs 1"; done | par 3;;
lean) for m in good trusts_notes refuses_notes keeps_note lean_warnings; do echo "one gate5.py L-$m fakes/B_$m.py \$P $W --part lean --jobs 1"; done | par 3                       # the stand-ins do not start Lean
  for m in good trusts_lean_record recheck_ignored one_file; do echo "one gate5.py LC-$m fakes/B_$m.py \$P $W --part leancommands --jobs 1"; echo "one gate5.py LP-$m fakes/B_$m.py \$P $W --part parallel --jobs 1"; done | par 3;;
sample) one gate5.py B-sample-good fakes/B_good.py --sample 12 --part entries --jobs 3;;
esac
echo done
