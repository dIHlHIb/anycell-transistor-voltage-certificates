"""Independent floating point path (shares input parser). Fixed-step explicit midpoint."""
import os
for var in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS','MKL_NUM_THREADS'):
    os.environ[var]='1'
import numpy as np
from pathlib import Path
import sys,time
from net import Circuit, sample, Q, require
from check import check,load
from emit import inputs

CASES=('level','latch','mux','keeper','follower','sram')
def experiment(c,proof,seed,n=10000,freq=4):
    require(c.law in ('alpha','table'),'Monte Carlo needs a single-valued simulator')
    check(c,proof)
    rng=np.random.default_rng(seed)
    def draw(span): return rng.uniform(float(span[0]),float(span[1]),n)
    val={k:draw(v) for k,v in c.ranges.items()}
    x={j:val[':'+j].copy() for j in c.nodes}
    pins={k:val['@'+k] for k in c.dc if k!='0'}
    pins['0']=0.
    C={j:np.zeros(n) for j in x}
    for name,((a,b),_) in c.parts['c'].items():
        require('0' in (a,b),'experiment expects shunt loads')
        C[b if a=='0' else a]+=val[name]
    mos=[]
    table=None
    if c.law=='table':
        table=np.loadtxt(Path(__file__).parent/'models/dc.txt')/2500
    for name,((d,g,s,_),(sign,w,l)) in c.parts['m'].items():
        for node,factor in ((d,1),(g,2),(s,1)):
            if node in x: C[node]+=float(w)*2e5*factor
        off=sign*val[name]-.3+.0006*(val['T']-27)
        err=rng.uniform(-1e-4,1e-4,n) if table is not None else 0
        mos.append((d,g,s,sign,off,err,float(w/l)*(.1 if sign>0 else -.05)))
    # Identical pulse every window for each draw. Random offset and signed area.
    require(c.window==10,'experiment expects a 10 ps window')
    pulse={k:(rng.integers(0,10,n),rng.uniform(-float(b)/2,float(b)/2,n))
           for k,b in zip(c.nodes,c.budget)}
    def speed(state,t,noise):
        v={**pins,**state,**{k:float(sample(w,t)) for k,w in c.waves.items()}}
        F={k:noise[k].copy() for k in x}
        def stamp(a,b,j):
            if a in F: F[a]-=j
            if b in F: F[b]+=j
        for d,g,s,p,off,err,beta in mos:
            delta=p*(v[d]-v[s])
            u=np.maximum(p*v[g]+off-np.minimum(p*v[d],p*v[s]),0.)
            if table is None:
                drive=u*np.clip(delta,-u,u)
            else:
                r,h=u*50,np.abs(delta)*50
                require(max(np.max(r),np.max(h))<=100,'simulation left grid')
                a,b=np.minimum(r.astype(int),99),np.minimum(h.astype(int),99)
                dx,dy=r-a,h-b
                # Independent barycentric weights for the two incident triangles.
                mag=(table[a,b]*(1-np.maximum(dx,dy))+table[a+1,b+1]*np.minimum(dx,dy)
                     +table[a+1,b]*np.maximum(dx-dy,0)+table[a,b+1]*np.maximum(dy-dx,0))
                drive=np.sign(delta)*mag+err
            stamp(d,s,beta*drive)
        for (a,b),r in c.parts['r'].values(): stamp(a,b,(v[a]-v[b])*1000/float(r))
        for (a,b),wave in c.parts['i'].values(): stamp(a,b,float(sample(wave,t)))
        return {k:F[k]/C[k] for k in x}
    best=np.full((len(c.claims),n),np.inf)
    stop=c.times[-1] or 150
    for i in range(stop*freq+1):
        t=Q(i,freq)
        for j,(kind,names,level,a,b) in enumerate(c.claims):
            if t<a or (b is not None and t>b): continue
            value=x[names[0]]
            if kind=='order': value=value-x[names[1]]
            slack=(float(level)-value if kind=='below' else value-float(level))
            if not np.isfinite(slack).all(): raise ArithmeticError('nonfinite simulation')
            if proof['verdict']=='PROVED' and np.any(slack<=0):
                raise ArithmeticError(f'FATAL {t} ps probe {j}, seed {seed}, draw {slack.argmin()}')
            np.minimum(best[j],slack,out=best[j])
        if i==stop*freq: break
        # Both stages use the right-hand pulse value for this integration step.
        if i%freq==0:
            noise={k:height*((i//freq-start)%10<2) for k,(start,height) in pulse.items()}
        a=speed(x,t,noise)
        mid={k:x[k]+a[k]/(2*freq) for k in x}
        b=speed(mid,t+Q(1,2*freq),noise)
        for k in x: x[k]+=b[k]/freq
    require(np.isfinite(best).all(),'unsampled observation')
    return int(np.count_nonzero(best.min(axis=0)<=0)),best.min(axis=1)*1000

def run(freq=4):
    print('10,000 draws each, dt = 1/%d ps, 150 ps cap on forever, minimum margins in mV'%freq,flush=True)
    for name in (*CASES,'level_late','keeper_late'):
        start=time.perf_counter()
        seed=40200+CASES.index(name.split('_')[0])
        c=Circuit(*inputs(name))
        proof=load('evidence/'+name+'.json')
        bad,margins=experiment(c,proof,seed,freq=freq)
        print(name,seed,proof['verdict'],'violations',bad,'minima',margins.round(6).tolist(),
              '%.3f s'%(time.perf_counter()-start),flush=True)

if __name__=='__main__': run(int(sys.argv[1]) if len(sys.argv)>1 else 4)
