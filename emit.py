"""Emit closed comparisons for Lean 4.19 + Mathlib, including all accepted refutations."""
from check import check,load
from net import Circuit,require
from pathlib import Path
import sys

CASES=['level','latch','mux','keeper','follower','sram']
EXTRA=['legacy','five','level_late','keeper_late']
def inputs(name):
    if name.endswith('_late'):
        return Path('cases',name[:-5]+'.sp'),Path('extra',name+'.json')
    root=Path('cases' if name in CASES else 'extra')
    return root/(name+'.sp'),root/(name+'.json')

def write(out,jobs):
    blocks=[]
    count=0
    put=lambda s:print(s,file=out)
    put('import Rows\nnamespace AnyCell\nset_option maxRecDepth 5000\nset_option maxHeartbeats 5000000')
    for i,(sp,claim,path) in enumerate(jobs):
        rows=[]
        check(Circuit(sp,claim),load(path),rows)
        print(sp,len(rows),'comparisons')
        count+=len(rows)
        for j in range(0,len(rows),48):
            name='part%d_%d'%(i,j)
            blocks.append(name)
            put('def '+name+' : List Row := [')
            put(',\n'.join('⟨%d,%d,%d,%d⟩'%r for r in rows[j:j+48])+']')
            put(f'theorem {name}_ok : {name}.all Row.ok = true := by decide +kernel')
    require(count>0,'empty ledger')
    print(count,'total comparisons')
    put('def evidence := ['+','.join(blocks)+']')
    put('theorem validated : Valid evidence := by\n  intro xs hx\n  unfold evidence at hx')
    for name in blocks:
        put('  rcases List.mem_cons.mp hx with e | hx\n  · rw [e]; exact '+name+'_ok')
    put('  exact False.elim (List.not_mem_nil hx)')
    put('''#print axioms validated
end AnyCell''')

if __name__=='__main__':
    require(len(sys.argv) in (2,5),'usage: emit.py Ledger.lean [deck claim certificate]')
    jobs=[sys.argv[2:]] if len(sys.argv)==5 else [(*inputs(n),'evidence/'+n+'.json') for n in CASES+EXTRA]
    with open(sys.argv[1],'x') as out: write(out,jobs)
