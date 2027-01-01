#!/usr/bin/env bash
# Repeats TypedGP's checkable results on a clean machine and compares them with the expected numbers.
#   bash experiments/v5/reproduce.sh          about 10 to 15 minutes on 8 threads, after the first build
#   bash experiments/v5/reproduce.sh quick    without the tests and the two zeta runs, about 1 minute
# Needs GHC (9.6 to 9.10) and cabal on the PATH, nothing else. Changes no file outside dist-newstyle.
cd "$(dirname "$0")/../.." || exit 1
out=dist-newstyle/reproduce; mkdir -p "$out"; bad=0
say() { printf '%-6s %s\n' "$1" "$2"; }
want() { # name, file, text that must be in it (runs of spaces count as one)
  if tr -d '\r' < "$out/$2" | tr -s ' ' | grep -qF -- "$3"; then say ok "$1"; else say FAIL "$1   (expected: $3; see $out/$2)"; bad=$((bad+1)); fi; }
{ echo "date:   $(date -u +%FT%TZ)"; echo "commit: $(git rev-parse --short HEAD 2>/dev/null || echo unknown)$(git diff --quiet 2>/dev/null || echo ' (changed files)')"
  echo "ghc:    $(ghc --numeric-version)"; echo "cabal:  $(cabal --numeric-version)"; echo "system: $(uname -sm)"; } | tee "$out/machine.txt"
echo; cabal build all --enable-tests -v1 > "$out/build.txt" 2>&1 || { say FAIL "build, see $out/build.txt"; exit 1; }; say ok build
cli="$(cabal list-bin typedgp)"; bench="$(cabal list-bin typedgp-bench)"; tests="$(cabal list-bin --enable-tests typedgp-test)"
"$bench" --exact > "$out/exact.txt" 2>&1 &
"$bench" --conjectures > "$out/conjectures.txt" 2>&1 &
"$bench" --proofs acceptance > "$out/proofs.txt" 2>&1 &
"$bench" --sequences acceptance > "$out/sequences.txt" 2>&1 & wait
want "exact layer: 9,952 identities proved"         exact.txt "2ab + b^2 proved 9952"
want "exact layer: 981,484 enclosures hold"         exact.txt "holding the exact value 981484"
want "registry: 1,194 forged records caught"        conjectures.txt "caught by the audit 1194 of 1194"
want "proof search: 96 of 100"                      proofs.txt "true claims proved 96 of 100"
want "exact layer: no near-identity accepted"      exact.txt "instead of 2, accepted 0 "
want "proof search: 0 of 20 false claims"         proofs.txt "false claims proved 0 of 20"
"$cli" --check "log(1e400) > 1000" > "$out/huge.txt" 2>&1
want "a false claim with a huge number is refuted" huge.txt "False ("
want "sequences: 40 recurrences"                    sequences.txt "recurrence found 40 of 40"
"$cli" --data examples/kinetic.txt --vars m,v --holdout 0.25 --quiet > "$out/kinetic.txt" 2>&1
want "kinetic energy example, as in the README"     kinetic.txt "0.4949 * (m * (v * v)) + 0.2937"
"$cli" --ode --vars t,prey,pred --data examples/population.txt > "$out/population.txt" 2>&1
want "equations of motion example, as in the README" population.txt "0.9897 * prey + (-0.4952) * (prey * pred)"
for n in 1 4; do "$cli" --data examples/kinetic.txt --vars m,v --quiet --seed 3 +RTS -N$n 2>&1 | grep '^Best formula' > "$out/cores$n.txt"; done
if [ -s "$out/cores1.txt" ] && cmp -s "$out/cores1.txt" "$out/cores4.txt"; then say ok "same answer on 1 and 4 cores"; else say FAIL "same answer on 1 and 4 cores"; bad=$((bad+1)); fi
if [ "$1" != quick ]; then
  for k in 1 2 3 4; do "$tests" $k 4 +RTS -N2 > "$out/test$k.txt" 2>&1 & done; wait
  passed=$(awk '/assertions passed/{p+=$1} END{print p+0}' "$out"/test?.txt); total=$(awk '/assertions passed/{t+=$3} END{print t+0}' "$out"/test?.txt)
  if [ "$passed" = 2427 ] && [ "$total" = 2427 ]; then say ok "tests: 2427 of 2427"; else say FAIL "tests: $passed of $total, expected 2427 of 2427"; bad=$((bad+1)); fi
  "$bench" --zeros-check > "$out/zeros.txt" 2>&1 & "$bench" --riemann > "$out/riemann.txt" 2>&1 & wait
  want "zeta: 100 zeros, count complete"            zeros.txt "complete (count equals enclosures): True"
  want "known results: 18 of 18"                    riemann.txt "checked in full: 18 of 18"
fi
"$cli" --audit --registry experiments/v5/forged.json > "$out/forged.txt" 2>&1
want "a forged Lean record is refused"            forged.txt "C-0001: a Lean proof was not checked again"
"$cli" --audit --registry experiments/discoveries.json > "$out/discoveries.txt" 2>&1
want "the 128 discoveries without Lean confirmed" discoveries.txt "149 of 277 entries are not confirmed"
printf '{"entries": [], "note": "caf\351"}' > "$out/damaged.json"; cp "$out/damaged.json" "$out/damaged-copy.json"
"$cli" --conjecture "1 = 1" --registry "$out/damaged.json" > "$out/damaged.txt" 2>&1
if [ $? = 1 ] && cmp -s "$out/damaged.json" "$out/damaged-copy.json"; then say ok "a damaged registry is left as it is"; else say FAIL "a damaged registry is left as it is"; bad=$((bad+1)); fi
f="$out/altered.json"; rm -f "$f"; "$cli" --conjecture "1 + 1 = 2" --registry "$f" > /dev/null 2>&1; sed 's/1 + 1 = 2/1 + 1 = 3/' "$f" > "$out/altered2.json"; cp "$out/altered2.json" "$f"; silent=0
for how in --conjecture --investigate --formalise; do
  if [ $how = --conjecture ]; then "$cli" $how "1 + 1 = 3" --registry "$f"; else "$cli" $how --registry "$f"; fi > "$out/altered$how.txt" 2>&1
  if [ $? = 1 ] && cmp -s "$f" "$out/altered2.json" && ! grep -q "symbolically derived" "$out/altered$how.txt"; then :; else silent=1; fi
done
if [ $silent = 0 ]; then say ok "an altered entry is not shown as proved"; else say FAIL "an altered entry is not shown as proved"; bad=$((bad+1)); fi
f="$out/detail.json"; rm -f "$f"; "$cli" --conjecture "forall x : real. x^2 >= x" --registry "$f" > /dev/null 2>&1; sed 's/"not formalised"/"proved in Lean"/' "$f" > "$out/detail2.json"; silent=0
for how in --conjecture --investigate; do
  cp "$out/detail2.json" "$f"
  if [ $how = --conjecture ]; then "$cli" $how "forall x : real. x^2 >= x" --registry "$f"; else "$cli" $how --registry "$f"; fi > "$out/detail$how.txt" 2>&1
  if [ $? = 1 ] && cmp -s "$f" "$out/detail2.json" && grep -q "NOT CONFIRMED" "$out/detail$how.txt"; then :; else silent=1; fi
done
if [ $silent = 0 ]; then say ok "an altered detail is not repaired in silence"; else say FAIL "an altered detail is not repaired in silence"; bad=$((bad+1)); fi
"$cli" --prove "forall n : nat. 2 * sum(k = 0 .. n, 1/k) = sum(k = 0 .. n, 1/k) + sum(k = 0 .. n, 1/k)" > "$out/undefined.txt" 2>&1
want "sums that are never defined: not proved"     undefined.txt "Not decided:"
"$cli" --prove "forall x : real. x > 1, x < 0 => x^2 < 0" > "$out/impossible.txt" 2>&1
want "impossible assumptions: not proved"          impossible.txt "Not decided:"
"$cli" --prove "forall n : nat. sum(k = 1 .. n, k) = n * (n + 1) / 2" > "$out/empty.txt" 2>&1
want "a sum that may have no terms: a warning"     empty.txt "Proved, with a warning"
echo; echo "$bad unexpected result(s). Outputs are in $out/."
[ "$bad" = 0 ]
