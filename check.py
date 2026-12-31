"""Independent of the search. Reconstruct every slab, face, range and readout."""
from net import Circuit, Q, integer, keys, read_json, require
from physics import System, U
from pathlib import Path
import sys

def witness(c,cert):
    if cert['verdict']=='PROVED': return None
    require(cert['verdict']=='REFUTED' and c.law=='alpha','wrong verdict or unsupported existence law')
    pt=cert['point']
    keys(pt,c.ranges,'witness parameter',True)
    require(all(type(v)==str and len(v)<150 and 'e' not in v.lower() for v in pt.values()),
            'expected rational witness strings')
    return {k:Q(v) for k,v in pt.items()}

def comparison(sys,claim,row,reverse=False):
    kind,names,x,_,_=claim
    def upper(n,negative=False):
        j=sys.index[n]
        return row[2*j+int(negative)]/Q(U)+sys.cap[j]
    if kind=='order':
        p,q=names
        return (upper(p)+upper(q,True),x) if reverse else (upper(p,True)+upper(q),-x)
    n=names[0]
    return (upper(n,True),-x) if (kind=='above')!=reverse else (upper(n),x)

def margin(sys,claim,row,reverse=False):
    left,right=comparison(sys,claim,row,reverse)
    return right-left

def check(c,cert,ledger=None):
    require(type(cert)==dict and 'verdict' in cert,'missing verdict')
    ref=cert['verdict']=='REFUTED'
    keys(cert,['binding','verdict','levels']+(['point','index','time'] if ref else []),'certificate field',True)
    require(cert['binding']==c.binding,'SPICE or claim digest mismatch')
    S=System(c,witness(c,cert))
    N=2*S.size
    times=c.times
    tests=list(enumerate(c.claims))
    if ref:
        j,t=integer(cert['index']),integer(cert['time'])
        require(j<len(tests),'bad witness probe')
        l,h=c.claims[j][-2:]
        require(l<=t and (h is None or t<=h),'witness outside observation')
        tests=[(j,(*c.claims[j][:-2],t,t))]
        times=[u for u in times if u is not None and u<t]
        if c.ends[-1] is None and len(times)==len(c.times)-1 and times[-1]<t:
            require(t-times[-1]<=10000*c.step,'witness tail too long')
            times.extend(range(times[-1]+c.step,t,c.step))
        times.append(t)
        require(t>0,'need positive trace time')
    rows=cert['levels']
    require(type(rows)==list and len(rows)==len(times),'time coverage mismatch')
    def le(a,d,b,why):
        # d can be rational. Serialize the undiminished numerator and denominator.
        q=Q(d)
        if a+q>b:
            raise ValueError(f'{why}: {float(b-a-q):.9g} scaled units slack')
        if ledger is not None: ledger.append((a,q.numerator,q.denominator,b))
    levels=[]
    for t,row in zip(times,rows):
        require(type(row)==list and len(row)==N,'wrong face count')
        require(all(type(x) in (int,Q) and int(x)==x and abs(x)<=10**9 for x in row),
                'levels must be bounded integer microvolts')
        a=list(map(int,row))
        levels.append(a)
        for i in range(0,N,2): le(-a[i],0,a[i+1],f'empty interval at {t} ps')
    for i,x in enumerate(S.initial): le(x,0,levels[0][i],f'entry face {i}')
    worst={}
    for a,b,t,u in zip(levels,levels[1:],times,times[1:]):
        if u is None:
            for f in range(N): le(a[f],0,b[f],f'tail transfer face {f}')
            a=b
        dt=1 if u is None else u-t
        S.slab(t,u)
        S.domain(a,b)
        for f in range(N):
            le(a[f],dt*S.speed(a,b,f),b[f],f'drift at {t} ps {c.nodes[f//2]} face {f}')
        for j,test in tests:
            l,h=test[-2:]
            if (u is not None and u<l) or (h is not None and h<t): continue
            ends=[z for z in (h,u) if z is not None]
            for time in sorted({max(l,t),min(ends) if ends else max(l,t)}):
                row=[x+(y-x)*Q(time-t,dt) for x,y in zip(a,b)]
                left,right=comparison(S,test,row,ref)
                slack=right-left
                require(slack>0,f'probe {j} {test[1]} at {time} ps: {float(slack)*1000:.8g} mV slack')
                le(left.numerator*right.denominator,1,right.numerator*left.denominator,'strict readout')
                if j not in worst or slack<worst[j][0]: worst[j]=slack,time
    require(len(worst)==len(tests),'uncovered observation')
    return worst

def summary(worst):
    return ', '.join(f'probe {j} {float(x)*1000:.6g} mV spare at {t} ps' for j,(x,t) in worst.items())

def load(path):
    p=Path(path)
    require(p.stat().st_size<8*1024**2,'certificate too large')
    return read_json(p.read_bytes())

if __name__=='__main__':
    if len(sys.argv)!=4: raise SystemExit('usage: python3 check.py input.sp claim.json proof.json')
    try:
        c=Circuit(*sys.argv[1:3])
        cert=load(sys.argv[3])
        result=check(c,cert)
    except Exception as err:
        raise SystemExit('REFUSED '+str(err))
    print(cert['verdict'],'under the',c.law,'law,',summary(result))
