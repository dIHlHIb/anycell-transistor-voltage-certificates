import Core
import Ledger
namespace AnyCell
theorem applied {ι : Type} [Finite ι] (P : ℕ → Slab ι evidence)
    (init : ∀ i, (P 0).w i 0 ≤ 0)
    (transfer : ∀ m, (∀ i, (P m).w i (P m).T ≤ 0) → ∀ i, (P (m+1)).w i 0 ≤ 0)
    (m : ℕ) {t : ℝ} (ht : t ∈ Set.Icc 0 (P m).T) (i : ι) : (P m).w i t ≤ 0 :=
  run validated P init transfer m ht i
#print axioms validated
#print axioms applied
end AnyCell
