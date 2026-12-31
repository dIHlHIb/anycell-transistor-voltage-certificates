"""Untrusted box search. All answers other than UNDECIDED go through check.py."""
import json, random, sys, time
from pathlib import Path
from net import Circuit, Q, require, read_json
from physics import System, ceil, U
from check import check, summary, margin

def advance(s,a,t,u):
    s.slab(t,u)
    b=a.copy()
    for _ in range(512 if u is None else 24):
        if max(map(abs,b))>50*U: break
        trial=[]
        for j in range(len(a)):
            if u is None:
                r=s.speed(b,b,j)
                x=b[j]+(max(1000,min(20000,ceil(2*r))) if r>0 else 0)
            else:
                x=a[j]+ceil((u-t)*s.speed(a,b,j))
                if _: x=max(x,b[j])
            trial.append(x)
        if b==trial: return b
        b=trial
    start=b if u is None else a
    slack,j=min(((b[j]-start[j])-(1 if u is None else u-t)*s.speed(start,b,j),j)
                for j in range(len(a)))
    raise ValueError(f'{s.c.nodes[j//2]} at {t} ps: iteration limit, face {j} slack {float(slack):.5g} uV')

def universal(c):
    s=System(c)
    rows=[s.initial]
    for t,u in zip(c.times,c.times[1:]):
        try: rows.append(advance(s,rows[-1],t,u))
        except ValueError as e: raise ValueError(f'slab from {t} ps: {e}') from e
    return dict(verdict='PROVED',levels=rows,binding=c.binding)

def points(c):
    yield {k:(a+b)/2 for k,(a,b) in c.ranges.items()}
    for i in (0,1): yield {k:v[i] for k,v in c.ranges.items()}
    rng=random.Random(461)
    for _ in range(9):
        yield {k:rng.choice(v) for k,v in c.ranges.items()}

def adverse(c):
    # Try to disprove a strict assertion, with extra strict slack on the other side.
    for pt in points(c):
        s=System(c,pt)
        rows=[s.initial]
        a=0
        for count in range(300):
            if count+1<len(c.times) and c.times[count+1] is not None:
                t=c.times[count+1]
            elif c.times[-1] is None: t=a+c.step
            else: break
            try: rows.append(advance(s,rows[-1],a,t))
            except ValueError: break
            for j,test in enumerate(c.claims):
                l,h=test[-2:]
                if l<=t and (h is None or t<=h) and margin(s,test,rows[-1],True)>0:
                    yield dict(verdict='REFUTED',levels=rows,binding=c.binding,
                               point={k:str(v) for k,v in pt.items()},index=j,time=t)
            a=t

def solve(c):
    def verify(cert):
        wire=json.dumps(cert,separators=(',',':'))+'\n'
        return wire,summary(check(c,read_json(wire)))
    System(c)  # reject out-of-scope models before beginning search
    try: return verify(universal(c))
    except ValueError as e: stuck=str(e)
    if c.law=='alpha':
        for candidate in adverse(c):
            try: return verify(candidate)
            except ValueError: continue
    return None,stuck

def run(sp,claim,out):
    start=time.perf_counter()
    c=Circuit(sp,claim)
    wire,reason=solve(c)
    verdict='UNDECIDED'
    if wire:
        cert=read_json(wire)
        verdict=cert['verdict']
        if verdict=='REFUTED':
            from deck import export
            export(c,cert,Path(out).with_suffix('.cir'))
        Path(out).write_text(wire)
    print(verdict,'under the',c.law,'law,',reason,'%.3f s'%(time.perf_counter()-start),flush=True)
    return verdict

if __name__=='__main__':
    if len(sys.argv)!=4: raise SystemExit('usage: python3 solve.py input.sp claim.json output.json')
    try:
        require(Path(sys.argv[3]).suffix=='.json','choose a .json certificate path')
        require(not any(Path(sys.argv[3]).with_suffix(s).exists() for s in ('.json','.cir')),
                'output exists, choose a fresh path')
        run(*sys.argv[1:])
    except (ValueError,OSError) as e:
        raise SystemExit(f'REFUSED {e}')
