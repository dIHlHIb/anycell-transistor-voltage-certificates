import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith

/- Endpoint rule for the analytic law before applying geometry and polarity.
   x,y are normalized drain and source, g includes threshold and mismatch. -/
namespace AnyCell.Drive
noncomputable section
def pos (x y g : ℝ) := max (g-y) 0 * min (max (g-y) 0) (max (x-y) 0)
def current (x y g : ℝ) := pos x y g - pos y x g

lemma off {x y : ℝ} (h : x ≤ y) (g : ℝ) : pos x y g = 0 := by
  unfold pos
  rw [max_eq_right (sub_nonpos.mpr h), min_eq_right (le_max_right _ _), mul_zero]

lemma mono {x y g X Y G : ℝ} (hd : x ≤ X) (hs : Y ≤ y) (hg : g ≤ G) :
    pos x y g ≤ pos X Y G := by
  have h := max_le_max (sub_le_sub hg hs) (le_refl (0:ℝ))
  exact mul_le_mul h (min_le_min h (max_le_max (sub_le_sub hd hs) le_rfl))
    (le_min (le_max_right _ _) (le_max_right _ _)) (le_max_right _ _)

lemma upper {x y g X Y l h : ℝ} (hd : x ≤ X) (hs : Y ≤ y)
    (hl : l ≤ g) (hh : g ≤ h) :
    current x y g ≤ current X Y (if Y ≤ X then h else l) := by
  have a : current x y g ≤ current X Y g :=
    sub_le_sub (mono hd hs le_rfl) (mono hs hd le_rfl)
  apply a.trans
  unfold current
  split
  · rename_i hy
    rw [off hy g, off hy h]
    exact sub_le_sub (mono le_rfl le_rfl hh) le_rfl
  · rename_i hy
    rw [off (le_of_not_ge hy) g, off (le_of_not_ge hy) l]
    exact sub_le_sub le_rfl (mono le_rfl le_rfl hl)

theorem box {x y g xl xh yl yh gl gh : ℝ} (a : xl ≤ x) (b : x ≤ xh)
    (c : yl ≤ y) (d : y ≤ yh) (e : gl ≤ g) (f : g ≤ gh) :
    current xl yh (if yh ≤ xl then gl else gh) ≤ current x y g ∧
    current x y g ≤ current xh yl (if yl ≤ xh then gh else gl) := by
  refine ⟨?_,upper b c e f⟩
  have z := upper d a e f
  unfold current at *
  rcases lt_trichotomy yh xl with h|h|h
  · rw [if_pos h.le]
    rw [if_neg (not_le.mpr h)] at z
    linarith
  · subst yh
    simp only [off le_rfl, sub_self] at z ⊢
    linarith
  · rw [if_neg (not_le.mpr h)]
    rw [if_pos h.le] at z
    linarith

/-- Normalized interpolation error. The saturation triangle uses a=b.
    On the linear triangle a,b are the two fractional coordinates. -/
theorem interpolation {a b : ℝ} (ha : 0 ≤ a) (hb : b ≤ 1) (hab : a ≤ b) :
    0 ≤ a-a*b ∧ a-a*b ≤ 1/4 := by
  constructor
  · linarith [mul_nonneg ha (sub_nonneg.mpr hb)]
  · linarith [mul_le_mul_of_nonneg_left hab ha, sq_nonneg (2*a-1)]

#print axioms box
#print axioms interpolation
end
end AnyCell.Drive
