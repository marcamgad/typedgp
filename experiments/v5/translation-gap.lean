import Mathlib

set_option maxHeartbeats 400000
set_option linter.unusedTactic false
set_option linter.unusedSimpArgs false

theorem attempt1 : ∀ (n : ℕ), (∑ k ∈ Finset.Icc (0 : ℕ) ((n : ℕ) - (1 : ℕ)), (1 : ℝ)) ≥ (1 : ℝ) := by
  intro n
  norm_num

theorem attempt2 : ∀ (n : ℕ), (∑ k ∈ Finset.Icc (0 : ℕ) ((n : ℕ) - (1 : ℕ)), (1 : ℝ)) ≥ (1 : ℝ) := by
  intro n
  ring

theorem attempt3 : ∀ (n : ℕ), (∑ k ∈ Finset.Icc (0 : ℕ) ((n : ℕ) - (1 : ℕ)), (1 : ℝ)) ≥ (1 : ℝ) := by
  intro n
  field_simp
  ring

theorem attempt4 : ∀ (n : ℕ), (∑ k ∈ Finset.Icc (0 : ℕ) ((n : ℕ) - (1 : ℕ)), (1 : ℝ)) ≥ (1 : ℝ) := by
  intro n
  rw [ge_iff_le, ← sub_nonneg]
  ring_nf
  positivity

theorem attempt5 : ∀ (n : ℕ), (∑ k ∈ Finset.Icc (0 : ℕ) ((n : ℕ) - (1 : ℕ)), (1 : ℝ)) ≥ (1 : ℝ) := by
  intro n
  nlinarith [sq_nonneg (n : ℝ), sq_nonneg ((n : ℝ) - 1), sq_nonneg ((n : ℝ) + 1)]

theorem attempt6 : ∀ (n : ℕ), (∑ k ∈ Finset.Icc (0 : ℕ) ((n : ℕ) - (1 : ℕ)), (1 : ℝ)) ≥ (1 : ℝ) := by
  intro n
  try simp only [Real.sin_sq_add_cos_sq, Real.cos_sq_add_sin_sq, Real.sin_neg, Real.cos_neg, Real.exp_zero, Real.log_one, Real.sin_zero, Real.cos_zero, sq_abs, abs_mul, abs_neg, Real.log_exp] at *
  try field_simp
  try ring_nf
  try nlinarith [sq_nonneg (n : ℝ), sq_nonneg ((n : ℝ) - 1), sq_nonneg ((n : ℝ) + 1)]

theorem attempt7 : ∀ (n : ℕ), (∑ k ∈ Finset.Icc (0 : ℕ) ((n : ℕ) - (1 : ℕ)), (1 : ℝ)) ≥ (1 : ℝ) := by
  intro n
  nlinarith [sq_nonneg (n : ℝ), sq_nonneg ((n : ℝ) - 1), sq_nonneg ((n : ℝ) + 1)]

theorem attempt8 : ∀ (n : ℕ), (∑ k ∈ Finset.Icc (0 : ℕ) ((n : ℕ) - (1 : ℕ)), (1 : ℝ)) ≥ (1 : ℝ) := by
  intro n
  try have f1 := Nat.cast_nonneg (α := ℝ) n
  first
    | linarith
    | nlinarith [sq_nonneg (n : ℝ), sq_nonneg ((n : ℝ) - 1), sq_nonneg ((n : ℝ) + 1)]
    | (norm_cast at *; nlinarith [sq_nonneg (2 * (n : ℤ) - 1), sq_nonneg ((n : ℤ) - 1), sq_nonneg (0 : ℤ)])
    | (field_simp; ring)
    | (simp_all; done)

#print axioms attempt1
#print axioms attempt2
#print axioms attempt3
#print axioms attempt4
#print axioms attempt5
#print axioms attempt6
#print axioms attempt7
#print axioms attempt8

theorem gap1 : ∀ (n : ℕ), (∑ k ∈ Finset.Icc (0 : ℕ) ((n : ℕ) - (1 : ℕ)), (1 : ℝ)) ≥ (1 : ℝ) := by
  intro n
  simp
theorem gap2 : ∀ (n : ℕ), (∑ k ∈ Finset.Icc (0 : ℕ) (n : ℕ), ((1 : ℝ) / (k : ℝ))) = (∑ k ∈ Finset.Icc (0 : ℕ) (n : ℕ), ((2 : ℝ) / (2 * (k : ℝ)))) := by
  intro n
  apply Finset.sum_congr rfl
  intro k _
  by_cases h : (k : ℝ) = 0
  · simp [h]
  · field_simp
#print axioms gap1
#print axioms gap2
