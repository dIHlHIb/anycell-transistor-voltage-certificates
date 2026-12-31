namespace AnyCell
structure Row where
  a : Int
  n : Int
  q : Int
  b : Int

def Row.ok (r : Row) : Bool := decide (0 < r.q ∧ r.a*r.q + r.n ≤ r.b*r.q)
def Valid (blocks : List (List Row)) : Prop := ∀ xs ∈ blocks, xs.all Row.ok = true
def Listed (blocks : List (List Row)) (r : Row) : Prop := ∃ xs ∈ blocks, r ∈ xs

end AnyCell
