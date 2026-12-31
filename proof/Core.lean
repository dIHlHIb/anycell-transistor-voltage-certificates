import Rows
import Mathlib.Topology.Instances.Real.Lemmas
import Mathlib.Topology.Order.IntermediateValue
import Mathlib.Topology.Order.Compact
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.NormNum

/- The reflected memory lemmas are adapted from an earlier, unpublished Lean
   development by the same author.
   The first-level and last-zero construction follows the same source.
   Here a row controls a whole excursion via a rational average velocity. -/
open Set
namespace AnyCell
structure Budget where
  U : ℝ → ℝ
  cont : Continuous U
  mono : Monotone U
  B : ℝ
  W : ℝ
  R : ℝ
  period : 0 < W
  nonneg : 0 ≤ R
  pays : B ≤ R*W
  window : ∀ s t, 0 ≤ s → s ≤ t → t-s ≤ W → U t - U s ≤ B

namespace Budget
variable (D : Budget)

theorem suffix {s t : ℝ} (hs : 0 ≤ s) (h : s ≤ t) :
    D.U t - D.U s ≤ D.B + D.R*(t-s) := by
  obtain ⟨n,hn⟩ := exists_nat_gt ((t-s)/D.W)
  have htime := (div_lt_iff₀ D.period).mp hn
  clear hn
  induction n generalizing t with
  | zero => simp only [Nat.cast_zero, zero_mul] at htime; linarith
  | succ n ih =>
    by_cases short : t-s ≤ D.W
    · exact (D.window s t hs h short).trans
        (le_add_of_nonneg_right (mul_nonneg D.nonneg (sub_nonneg.mpr h)))
    push_cast at htime
    have first := ih (t:=t-D.W) (by linarith) (by linarith)
    have last := D.window (t-D.W) t (by linarith) (by linarith [D.period]) (by linarith)
    linarith [D.pays]

def net (t : ℝ) := D.U t - D.R*t

theorem least (t : ℝ) (ht : 0 ≤ t) :
    ∃ s ∈ Icc 0 t, ∀ u ∈ Icc 0 t, D.net s ≤ D.net u := by
  have hc : Continuous D.net := D.cont.sub (continuous_const.mul continuous_id)
  obtain ⟨s,hs,h⟩ := isCompact_Icc.exists_isMinOn (nonempty_Icc.mpr ht) hc.continuousOn
  exact ⟨s,hs,fun _ hu => h hu⟩

noncomputable def stamp (t : ℝ) : ℝ := if ht : 0 ≤ t then
  Classical.choose (D.least t ht) else 0

theorem stamp_spec {t : ℝ} (ht : 0 ≤ t) :
    D.stamp t ∈ Icc 0 t ∧ ∀ u ∈ Icc 0 t, D.net (D.stamp t) ≤ D.net u := by
  simp only [stamp, dif_pos ht]
  exact Classical.choose_spec (D.least t ht)

noncomputable def A (t : ℝ) := D.net t - D.net (D.stamp t)

theorem cap {t : ℝ} (ht : 0 ≤ t) : 0 ≤ D.A t ∧ D.A t ≤ D.B := by
  obtain ⟨h,k⟩ := D.stamp_spec ht
  refine ⟨sub_nonneg.mpr (k t ⟨ht,le_rfl⟩), ?_⟩
  unfold A net
  linarith [D.suffix h.1 h.2]

theorem increments {s t : ℝ} (hs : 0 ≤ s) (h : s ≤ t) :
    D.U t-D.U s-D.R*(t-s) ≤ D.A t-D.A s ∧ D.A t-D.A s ≤ D.U t-D.U s := by
  obtain ⟨ms,ls⟩ := D.stamp_spec hs
  obtain ⟨mt,lt⟩ := D.stamp_spec (hs.trans h)
  constructor
  · have q := lt (D.stamp s) ⟨ms.1,ms.2.trans h⟩
    unfold A net
    unfold net at q
    linarith
  · rcases le_total (D.stamp t) s with h' | h'
    · have q := ls (D.stamp t) ⟨mt.1,h'⟩
      unfold A net
      unfold net at q
      linarith [mul_le_mul_of_nonneg_left h D.nonneg]
    · have q := (D.cap hs).1
      unfold A net at *
      linarith [D.mono h',mul_le_mul_of_nonneg_left mt.2 D.nonneg]

theorem variation {s t : ℝ} (hs : 0 ≤ s) (ht : 0 ≤ t) :
    |D.A t - D.A s| ≤ |D.U t - D.U s| + D.R * |t - s| := by
  have aux : ∀ x y, 0 ≤ x → x ≤ y →
      |D.A y - D.A x| ≤ |D.U y - D.U x| + D.R * |y - x| := by
    intro x y hx hxy
    obtain ⟨h₁,h₂⟩ := D.increments hx hxy
    have h₃ := sub_nonneg.mpr (D.mono hxy)
    have h₄ := sub_nonneg.mpr hxy
    rw [abs_of_nonneg h₃, abs_of_nonneg h₄]
    exact abs_le.mpr ⟨by linarith, by linarith [mul_nonneg D.nonneg h₄]⟩
  rcases le_total s t with h | h
  · exact aux s t hs h
  · rw [abs_sub_comm (D.A t), abs_sub_comm (D.U t), abs_sub_comm t]
    exact aux t s ht h

theorem memoryContinuous : ContinuousOn D.A (Ici 0) := by
  intro s hs
  have hc : Continuous (fun t => |D.U t - D.U s| + D.R * |t - s|) :=
    (D.cont.sub continuous_const).abs.add
      (continuous_const.mul (continuous_id.sub continuous_const).abs)
  rw [Metric.continuousWithinAt_iff]
  intro ε he
  obtain ⟨δ,hd,h⟩ := Metric.continuousAt_iff.mp (hc.continuousAt (x := s)) ε he
  refine ⟨δ,hd,?_⟩
  intro t ht hts
  have h' := h hts
  simp only [Real.dist_eq, sub_self, abs_zero, mul_zero, add_zero, sub_zero] at h'
  rw [Real.dist_eq]
  exact (D.variation hs ht).trans_lt ((le_abs_self _).trans_lt h')

#print axioms memoryContinuous


theorem origin : D.A 0 = 0 := by
  have h := (D.stamp_spec (t:=0) le_rfl).1
  have hz : D.stamp 0 = 0 := le_antisymm h.2 h.1
  simp [A,hz]

/-- Cancellation for a signed projection, already summed over its inputs. -/
theorem cancel {s t z₁ z₂ f a b : ℝ} (hs : 0 ≤ s) (h : s ≤ t)
    (flow : z₂-z₁ ≤ f + (D.U t-D.U s)) :
    (z₂-b-D.A t)-(z₁-a-D.A s) ≤ f+D.R*(t-s)-(b-a) := by
  linarith [(D.increments hs h).1]

end Budget

variable {blocks : List (List Row)}

theorem debit (cert : Valid blocks) {r : Row} (hr : Listed blocks r) :
    (r.a : ℝ) + (r.n : ℝ) / r.q ≤ r.b := by
  obtain ⟨xs,hx,hm⟩ := hr
  have h : r.ok = true := List.all_eq_true.mp (cert xs hx) r hm
  have h' : 0 < r.q ∧ r.a*r.q + r.n ≤ r.b*r.q := of_decide_eq_true h
  have hq : (0:ℝ) < r.q := by exact_mod_cast h'.1
  have hn : (r.a:ℝ)*r.q + r.n ≤ (r.b:ℝ)*r.q := by exact_mod_cast h'.2
  apply le_of_sub_nonpos
  have hn' : (r.n:ℝ) / r.q ≤ (r.b:ℝ) - r.a := by
    apply (div_le_iff₀ hq).mpr
    linarith
  linarith

/-- One face on one slab. Physical time starts at t₀ and duration is L.
    f bounds the signed integral excluding disturbances. The last premise
    describes the affine levels in the row, in microvolts. -/
theorem excursion (D : Budget) (cert : Valid blocks) {r : Row} (hr : Listed blocks r)
    {s t z₁ z₂ f k₁ k₂ h : ℝ} (hs : 0 ≤ s) (st : s ≤ t) (hh : 0 ≤ h)
    (bal : z₂-z₁ ≤ f + (D.U t-D.U s))
    (face : f + D.R*(t-s) ≤ h*((r.n:ℝ)/r.q))
    (level : k₂-k₁ = h*((r.b:ℝ)-r.a)) :
    z₂-k₂-D.A t ≤ z₁-k₁-D.A s := by
  have hx := D.cancel (a:=k₁) (b:=k₂) hs st bal
  have hd : (r.n:ℝ)/r.q ≤ (r.b:ℝ)-r.a := by linarith [debit cert hr]
  have hd' := mul_le_mul_of_nonneg_left hd hh
  linarith

variable {ι : Type} [Finite ι]

/-- For each face, the physical hypotheses supply an integral comparison
    for each excursion, using a row of the supplied table. -/
structure Slab (ι : Type) (blocks : List (List Row)) where
  T : ℝ
  dur : 0 ≤ T
  e : ℝ
  pos : 0 < e
  w : ι → ℝ → ℝ
  cont : ∀ i, Continuous (w i)
  balance : ∀ i s t, 0 ≤ s → s ≤ t → t ≤ T →
    (∀ x ∈ Icc s t, ∀ j, w j x ≤ e) → (∀ x ∈ Icc s t, 0 ≤ w i x) →
    ∃ (r : Row) (D : Budget) (a b z₁ z₂ f k₁ k₂ h : ℝ),
      Listed blocks r ∧ 0 ≤ a ∧ a ≤ b ∧ 0 ≤ h ∧
      z₂-z₁ ≤ f + (D.U b-D.U a) ∧ f + D.R*(b-a) ≤ h*((r.n:ℝ)/r.q) ∧
      k₂-k₁ = h*((r.b:ℝ)-r.a) ∧ w i s = z₁-k₁-D.A a ∧ w i t = z₂-k₂-D.A b

theorem safe (cert : Valid blocks) (P : Slab ι blocks) (start : ∀ i, P.w i 0 ≤ 0)
    {t : ℝ} (ht : t ∈ Icc 0 P.T) (i : ι) : P.w i t ≤ 0 := by
  by_contra! bad
  let d := min P.e (P.w i t)
  have dp : 0 < d := lt_min P.pos bad
  let D := ⋃ j, {x | d ≤ P.w j x}
  have cd : IsClosed D := isClosed_iUnion_of_finite fun j =>
    isClosed_le continuous_const (P.cont j)
  have ne : (Icc 0 t ∩ D).Nonempty :=
    ⟨t, ⟨ht.1,le_rfl⟩, mem_iUnion.mpr ⟨i,show d ≤ P.w i t from min_le_right _ _⟩⟩
  obtain ⟨u,hu⟩ := (isCompact_Icc.inter_right cd).exists_isLeast ne
  obtain ⟨⟨h0,h1⟩,h2⟩ := hu.1
  obtain ⟨j,hj⟩ := mem_iUnion.mp h2
  change d ≤ P.w j u at hj
  have upto : ∀ x ∈ Icc 0 u, ∀ k, P.w k x ≤ P.e := by
    intro x hx k
    apply le_trans _ (show d ≤ P.e from min_le_left _ _)
    by_contra! h
    obtain ⟨y,hy,he⟩ := intermediate_value_Icc hx.1 (P.cont k).continuousOn
      (show d ∈ Icc (P.w k 0) (P.w k x) from ⟨(start k).trans dp.le,h.le⟩)
    have hlt : y < x := lt_of_le_of_ne hy.2 (by intro e; subst y; linarith)
    have uy : u ≤ y := hu.2 ⟨⟨hy.1,(hy.2.trans hx.2).trans h1⟩,
      mem_iUnion.mpr ⟨k,he.ge⟩⟩
    exact (not_lt_of_ge (hx.2.trans uy)) hlt
  have nz : (Icc 0 u ∩ {s | P.w j s = 0}).Nonempty := by
    obtain ⟨y,hy,he⟩ := intermediate_value_Icc h0 (P.cont j).continuousOn
      (show (0:ℝ) ∈ Icc (P.w j 0) (P.w j u) from ⟨start j, dp.le.trans hj⟩)
    exact ⟨y,hy,he⟩
  obtain ⟨s,hs⟩ := (isCompact_Icc.inter_right
    (isClosed_eq (P.cont j) continuous_const)).exists_isGreatest nz
  have hz : P.w j s = 0 := hs.1.2
  have hit : ∀ x ∈ Icc s u, 0 ≤ P.w j x := by
    intro x hx
    by_contra! h
    obtain ⟨y,hy,he⟩ := intermediate_value_Icc hx.2 (P.cont j).continuousOn
      (show (0:ℝ) ∈ Icc (P.w j x) (P.w j u) from ⟨h.le, dp.le.trans hj⟩)
    have yx : x < y := lt_of_le_of_ne hy.1 (by intro e; subst y; linarith)
    have ys : y ≤ s := hs.2 ⟨⟨(hs.1.1.1.trans hx.1).trans hy.1,hy.2⟩,he⟩
    exact (not_lt_of_ge (ys.trans hx.1)) yx
  obtain ⟨r,D,a,b,z₁,z₂,f,k₁,k₂,c,hr,ha,hab,hc,hb,hf,hk,hs',hu'⟩ :=
    P.balance j s u hs.1.1.1 hs.1.1.2 (h1.trans ht.2)
      (fun x h => upto x ⟨hs.1.1.1.trans h.1,h.2⟩) hit
  have dec := excursion D cert hr ha hab hc hb hf hk
  linarith [hs.1.2]

theorem run (cert : Valid blocks) (P : ℕ → Slab ι blocks)
    (init : ∀ i, (P 0).w i 0 ≤ 0)
    (transfer : ∀ m, (∀ i, (P m).w i (P m).T ≤ 0) → ∀ i, (P (m+1)).w i 0 ≤ 0)
    (m : ℕ) {t : ℝ} (ht : t ∈ Icc 0 (P m).T) (i : ι) : (P m).w i t ≤ 0 := by
  have entry : ∀ k, ∀ j, (P k).w j 0 ≤ 0 := by
    intro k
    induction k with
    | zero => exact init
    | succ k ih =>
      exact transfer k (fun j => safe cert (P k) ih ⟨(P k).dur,le_rfl⟩ j)
  exact safe cert (P m) (entry m) ht i

theorem readout (D : Budget) {t z k bound : ℝ} (ht : 0 ≤ t)
    (safeGap : z-k-D.A t ≤ 0) (margin : k+D.B < bound) : z < bound := by
  linarith [(D.cap ht).2]

#print axioms Budget.cap
#print axioms Budget.origin
#print axioms excursion
#print axioms readout
#print axioms run
end AnyCell
