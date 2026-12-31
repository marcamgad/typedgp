#!/bin/bash
# bash selftest.sh WORKFOLDER A|procs|good|new|entries|refusal|five|certify|lean|old : the tests of the two gates themselves; output in selftest/, work in a new folder under WORKFOLDER. At most 3 programs at a time.
cd "$(dirname "$0")"; export P=/d/Stock/sr/venv/Scripts/python.exe W=$1/run-$2-$(date +%s) PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1; mkdir -p selftest "$W"
one(){ g=$1; n=$2; f=$3; shift 3; $P $g $f "$W/$n" "$@" > selftest/$n.txt 2>&1; [ -f "$W/$n/failures.jsonl" ] && cp "$W/$n/failures.jsonl" selftest/$n.fails; echo "$n: $(tail -n 1 selftest/$n.txt)"; }; export -f one
par(){ tr '\n' '\0' | xargs -0 -P "$1" -I{} bash -c '{}'; }
case $2 in
A) $P testA6.py | tee testA6.txt;;                                                            # all wrong answers of part A, in one process
procs) one gateA6.py A-real-good fakes/A_good.py --jobs ${N:-3}; printf '%s\n' "one gateA6.py A-real-slow fakes/A_slow.py --sample 9 --no-load --jobs 1" "one gateA6.py A-real-crash fakes/A_crash.py --sample 9 --no-load --jobs 1" | par 2; one gateA6.py A-real-busy fakes/A_busy.py --sample 9 --jobs 1;;
good) one gate6.py B-good fakes/B_good.py --new-only --jobs ${N:-3};;
new) for m in ${3:-overlooks_formalisation overlooks_warnings overlooks_symbols overlooks_search overlooks_counterexample overlooks_proof overlooks_tool overlooks_steps overlooks_events repairs_unseen formalise_repairs refuses_all refuses_mixed wrong_seed investigates_once one_everywhere shows_status shows_history quiet_zero writes_bad second_entry says_nothing refuses_honest mends drops_honest no_new_event}; do echo "one gate6.py N-$m fakes/B_$m.py --part new --sample 7 --jobs 1"; done | par ${N:-3};;
entries) for m in blind_audit refresh_rewrites shows_arrow drops_can; do echo "one gate6.py E-$m fakes/B_$m.py --new-only --sample 3 --jobs 1"; done | par ${N:-3};;
certify) for m in good certify_trusts certify_twice; do echo "one gate6.py C-$m fakes/B_$m.py \$P $W --part certify --jobs 1"; done | par ${N:-3};;       # the stand-ins do not start Lean
lean) for m in good trusts_lean_record recheck_ignored lean_warnings; do echo "one gate6.py LC-$m fakes/B_$m.py \$P $W --part leancommands --jobs 1"; done | par ${N:-3}; for m in good trusts_notes refuses_notes keeps_note lean_warnings; do echo "one gate6.py L-$m fakes/B_$m.py \$P $W --part lean --jobs 1"; done | par ${N:-3}; for m in good one_file; do one gate6.py LP-$m fakes/B_$m.py $P $W --part parallel --jobs 2; done;;
old) one gate6.py O-good fakes/B_good.py --part entries --sample 12 --jobs ${N:-3}; for m in good shows_status mends; do echo "one gate6.py OC-$m fakes/B_$m.py --part commands --sample 6 --jobs 1"; done | par ${N:-3};;
refusal) for m in refusal_plain refusal_shows refusal_changes refusal_zero; do echo "one gate6.py R-$m fakes/B_$m.py --new-only --part entries --jobs 1"; done | par ${N:-3};;
five) for m in keeps_forged keeps_warning other_condition trusts_proofs invents_condition forgets_product; do echo "one gate6.py O-$m fakes/B_$m.py --part entries --sample 5 --jobs 1"; done | par ${N:-3};;
esac
echo done
