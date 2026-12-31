"""Second simulator, written from PROOF.md's equations. Imports nothing from AnyCell.
It has its own deck reader, integrates with classical RK4 on a grid that hits every source knot,
and tests (a) every claim at every step, (b) every face of the certificate at every knot of its grid.
Usage: second.py DECK CLAIM CERTIFICATE [draws]   (needs NumPy). Exit code 1 if a PROVED is contradicted."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS','MKL_NUM_THREADS'): os.environ[k]='1'
import json, math, re, sys
from pathlib import Path
import numpy as np

SI=dict(f=1e-15,p=1e-12,n=1e-9,u=1e-6,m=1e-3,k=1e3,meg=1e6,g=1e9)
def number(s,par):
    if s[0]=='{': return par[s[1:-1]]
    i=len(s)
    while s[i-1].isalpha(): i-=1
    return float(s[:i])*SI.get(s[i:],1.0) if i<len(s) else float(s)

def read(text):
    """Flat element list [(kind,name,nodes,value)]; value in SI."""
    par,sub,main,cur={},{},[],None
    for ln in text.lower().replace('\r\n','\n').split('\n'):
        w=ln.replace('(',' ').replace(')',' ').split()
        if not w or w[0][0]=='*': continue
        if w[0]=='.end': break
        if w[0]=='.param':
            for a in w[1:]:
                k,v=a.split('='); par[k]=number(v,par)
        elif w[0]=='.subckt': cur=(w[2:],[]); sub[w[1]]=cur
        elif w[0]=='.ends': cur=None
        else: (cur[1] if cur else main).append(w)
    out=[]
    def put(lines,pre,m):
        nd=lambda n:'0' if n=='0' else m.get(n,pre+n)
        for w in lines:
            nm,k=pre+w[0],w[0][0]
            if k=='x':
                ports,body=sub[w[-1]]; put(body,nm+'.',dict(zip(ports,map(nd,w[1:-1])))); continue
            c=4 if k=='m' else 2
            ns=[nd(x) for x in w[1:1+c]]; r=w[1+c:]
            if k=='m':
                g={a.split('=')[0]:number(a.split('=')[1],par) for a in r[1:]}
                v=(1 if r[0]=='n' else -1,g['w'],g['l'])
            elif k in 'rc': v=number(r[0],par)
            elif r[0] in ('pwl','pulse'): v=(r[0],[number(x,par) for x in r[1:]])
            else: v=('dc',number(r[-1],par))
            out.append((k,nm,ns,v))
    put(main,'',{}); return out

def value(w,t):            # t in ps
    kind,a=w
    if kind=='dc': return a
    if kind=='pwl': return float(np.interp(t,np.array(a[::2])*1e12,a[1::2]))
    lo,hi,td,tr,tf,pw,per=a; td,tr,tf,pw,per=(x*1e12 for x in (td,tr,tf,pw,per))
    if t<=td: return lo
    t=math.fmod(t-td,per)
    if t<tr: return lo+(hi-lo)*t/tr
    if t<tr+pw: return hi
    if t<tr+pw+tf: return hi+(lo-hi)*(t-tr-pw)/tf
    return lo
def knots(w,end):
    kind,a=w
    if kind=='dc': return []
    if kind=='pwl': return [t*1e12 for t in a[::2] if t*1e12<end]
    td,tr,tf,pw,per=(x*1e12 for x in a[2:]); o=[]
    j=0
    while td+j*per<end and j<4000:
        o+=[td+j*per+x for x in (0,tr,tr+pw,tr+pw+tf)]; j+=1
    return [x for x in o if x<end]

LEG=None
def legacy_table(tree):
    global LEG
    LEG={}
    for k,v in json.loads((Path(tree)/'models/legacy.json').read_text()):
        LEG[(k[0],k[4])]=LEG.get((k[0],k[4]),[])+[(k[2],v)]
    for k in LEG: LEG[k]=np.array([r for _,r in sorted(LEG[k])],float)*1e-9   # [280,3,2]

class Model:
    def __init__(s,deck,spec,cert=None,tree=None):
        s.el=read(deck); s.sp=spec; s.cert=cert; s.law=spec['law']
        if s.law=='legacy': legacy_table(tree)
        s.src={n[0]:v for k,_,n,v in s.el if k=='v'}
        s.nodes=sorted({n for _,_,ns,_ in s.el for n in ns}-set(s.src)-{'0'})
        r=s.rng={'T':spec['temperature']}
        for k,nm,n,v in s.el:
            if k=='v' and v[0]=='dc': r['v:'+n[0]]=spec['supply'].get(nm,[v[1]]*2)
            if k=='c': r[nm]=spec['loads'].get(nm,[v*1e15]*2)
            if k=='m':
                r[nm]=spec['mismatch'].get(nm,spec['mismatch'].get('*'))
                if s.law=='table': r['e:'+nm]=[-1e-4,1e-4]
                if s.law=='legacy': r['i:'+nm]=[0,1]; r['q:'+nm]=[0,1]
        for n in s.nodes: r['x:'+n]=spec['initial'][n]
        s.keys=[k for k in r if float(r[k][0])<float(r[k][1])]
        s.noisy=[n for n in s.nodes if float(spec['budget'][n])>0]
        s.W=float(spec['window'])
        e=[p for p in spec['phases']]
        s.inf=e[-1]=='inf'; last=[x for x in e if x!='inf']; s.fin=int(last[-1]) if last else 0
        hs=[c[-2] for c in spec['claims']]+[c[-1] for c in spec['claims'] if c[-1]!='inf']
        s.end=max([s.fin]+[int(h) for h in hs])+(150 if s.inf else 0)
        g=[0]; 
        for x in e:
            a=g[-1]
            if x=='inf': break
            g+=list(range(a+int(spec['step']),int(x),int(spec['step'])))+[int(x)]
        s.grid=g
        # bits: one per uncertain key; per noisy node: sign bit, polarity-alternation bit. Integers: phase.
        s.nb=len(s.keys)+2*len(s.noisy)
    def run(s,frac,sign,phase,h=0.25,faces=True):
        """frac [n,keys] in 0..1; sign [n,noisy,2] (size,alternate +1/-1); phase [n] in ps: a pulse ends there (mod W)."""
        n=len(frac); val={}
        for k,(a,b) in s.rng.items(): val[k]=float(a)
        for j,k in enumerate(s.keys):
            a,b=map(float,s.rng[k]); val[k]=a+(b-a)*frac[:,j]
        ix={m:i for i,m in enumerate(s.nodes)}; N=len(ix)
        C=np.zeros((n,N,N)); 
        for k,nm,ns,v in s.el:
            if k=='c':
                for p,q in (ns,ns[::-1]):
                    if p in ix:
                        C[:,ix[p],ix[p]]+=val[nm]
                        if q in ix: C[:,ix[p],ix[q]]-=val[nm]
            if k=='m' and s.law!='legacy':
                for t,m in ((0,1),(1,2),(2,1)):
                    if ns[t] in ix: C[:,ix[ns[t]],ix[ns[t]]]+=2e5*v[1]*m
        inv=np.linalg.inv(C)
        x=np.zeros((n,N))
        for m in s.nodes: x[:,ix[m]]=val['x:'+m]
        w=min(h,s.W/4)                       # width of a disturbance pulse
        per=s.W+w                            # so that a closed window never holds more than one pulse's worth
        def noise(t0,t1):                    # mean disturbance current on the step, mA
            u=np.zeros((n,N))
            if not s.noisy: return u
            c=(t0+t1)/2-phase; c1=np.floor(c/per); on=(c-c1*per)>=per-w   # pulse on [phase-w,phase] mod per
            for j,m in enumerate(s.noisy):
                alt=np.where((c1%2==0)|(sign[:,j,1]>0),1.,-1.)
                u[:,ix[m]]=on*sign[:,j,0]*alt*float(s.sp['budget'][m])/w
            return u
        def f(x,t,u):
            V={'0':0.,**{m:x[:,i] for m,i in ix.items()}}
            for p,wv in s.src.items(): V[p]=val['v:'+p] if wv[0]=='dc' else value(wv,t)
            F=u.copy(); D=None
            def flow(a,b,i):
                if a in ix: F[:,ix[a]]-=i
                if b in ix: F[:,ix[b]]+=i
            for k,nm,ns,v in s.el:
                if k=='r': flow(*ns,(V[ns[0]]-V[ns[1]])/v*1e3)
                elif k=='i': flow(*ns,value(v,t)*1e3)
                elif k=='m':
                    d,g,q=(V[a] for a in ns[:3]); pol,W,L=v
                    if s.law=='legacy':
                        if D is None: D=np.zeros((n,N))
                        gm=g+val[nm]; band=960 if np.max(gm)>.5 else -30
                        T=LEG[(int(pol<0),band)]; i=np.clip(np.floor((d+.2)*200).astype(int),0,279)
                        if np.min(d)<-.2 or np.max(d)>1.2: raise ArithmeticError('chart exit')
                        F[:,ix[ns[0]]]+=T[i,1,0]+(T[i,1,1]-T[i,1,0])*val['i:'+nm]
                        D[:,ix[ns[0]]]+=T[i,2,0]+(T[i,2,1]-T[i,2,0])*val['q:'+nm]
                        continue
                    lo=np.minimum(pol*d,pol*q); u_=np.maximum(pol*(g+val[nm])-lo-.3+6e-4*(val['T']-27),0)
                    dr=np.abs(d-q); mag=u_*np.minimum(u_,dr)
                    if s.law=='table':
                        a=u_*50; b=dr*50; i0=np.floor(a); j0=np.floor(b); a=a-i0; b=b-j0
                        H=lambda i,j:i*np.minimum(i,j)
                        mag=(np.minimum(a,b)*H(i0+1,j0+1)+(1-np.maximum(a,b))*H(i0,j0)
                             +np.maximum(a-b,0)*H(i0+1,j0)+np.maximum(b-a,0)*H(i0,j0+1))/2500
                    r=np.sign(pol*(d-q))*mag
                    if s.law=='table': r=r+val['e:'+nm]
                    flow(ns[0],ns[2],pol*W/L*(.1 if pol>0 else .05)*r)
            if D is not None: return F/(np.einsum('nii->ni',C)+D)
            return np.einsum('nij,nj->ni',inv,F)
        ts={round(i*h,9) for i in range(int(round(s.end/h))+1)}
        for w_ in [v for k,_,_,v in s.el if k in 'vi']: ts|={round(t,9) for t in knots(w_,s.end)}
        ts=sorted(ts); 
        worst=np.full((len(s.sp['claims']),n),np.inf); face=np.full(n,np.inf); where=[None]*n
        lev=None; cap=None
        if faces and s.cert is not None:
            lev=np.array(s.cert['levels'],float)*1e-6
            if s.law=='legacy' and 'caps' not in s.__dict__: cap=None
            else: cap=s.caps(C)
        gi={t:i for i,t in enumerate(s.grid)}
        for a,t in enumerate(ts):
            for j,(kind,*nm,lim,l,hh) in enumerate(s.sp['claims']):
                if t<l or (hh!='inf' and t>hh): continue
                y=x[:,ix[nm[0]]]-(x[:,ix[nm[1]]] if kind=='order' else 0)
                worst[j]=np.minimum(worst[j],(float(lim)-y) if kind=='below' else y-float(lim))
            if lev is not None and cap is not None:
                if t<=s.fin:
                    k=np.searchsorted(s.grid,t,side='right')-1
                    row=lev[k] if s.grid[k]==t else lev[k]+(lev[k+1]-lev[k])*(t-s.grid[k])/(s.grid[k+1]-s.grid[k])
                else: row=lev[-1]
                if s.inf and t==s.fin: row=lev[len(s.grid)-1]
                g=np.concatenate([row[::2]+cap-x,row[1::2]+cap+x],1).min(1)
                face=np.minimum(face,g)
            if a+1==len(ts): break
            t1=ts[a+1]; dt=t1-t; u=noise(t,t1)
            # evaluate stages strictly inside the step's closure: sources are continuous
            k1=f(x,t,u); k2=f(x+dt/2*k1,t+dt/2,u); k3=f(x+dt/2*k2,t+dt/2,u); k4=f(x+dt*k3,t1,u)
            x=x+dt/6*(k1+2*k2+2*k3+k4)
        if not np.isfinite(x).all(): raise ArithmeticError('blow-up')
        return worst,face
    def caps(s,C):
        """largest |C^-1| over the corners of the capacitor box, times the budgets (a LOWER estimate of the checker's cap)."""
        import itertools
        ks=[k for k,nm,_,_ in s.el if k=='c']; nm=[nm for k,nm,_,_ in s.el if k=='c']; N=len(s.nodes); ix={m:i for i,m in enumerate(s.nodes)}
        best=np.zeros((N,N))
        for c in itertools.islice(itertools.product((0,1),repeat=len(nm)),1024):
            A=np.zeros((N,N)); v={a:float(s.rng[a][b]) for a,b in zip(nm,c)}
            for k,m,ns,z in s.el:
                if k=='c':
                    for p,q in (ns,ns[::-1]):
                        if p in ix:
                            A[ix[p],ix[p]]+=v[m]
                            if q in ix: A[ix[p],ix[q]]-=v[m]
                if k=='m':
                    for t,mu in ((0,1),(1,2),(2,1)):
                        if ns[t] in ix: A[ix[ns[t]],ix[ns[t]]]+=2e5*z[1]*mu
            best=np.maximum(best,abs(np.linalg.inv(A)))
        return best@np.array([float(s.sp['budget'][m]) for m in s.nodes])*(1+1e-9)

def phases(m,rng,n):
    """instants just at which a pulse ends: claim starts/ends and random ones"""
    c=[t for q in m.sp['claims'] for t in q[-2:] if t!='inf']+[m.end]
    return np.where(rng.random(n)<.7,rng.choice(np.array(c,float),n),rng.uniform(0,max(m.end,1),n))

def search(m,draws,seed,h=.25,climb=True,log=print):
    rng=np.random.default_rng(seed); K,B=len(m.keys),len(m.noisy)
    rec=np.full(len(m.sp['claims']),np.inf); face=np.inf; total=0; miss=0
    def go(fr,sg,ph,hh=h):
        nonlocal face,total,miss
        w,f=m.run(fr,sg,ph,hh); total+=len(fr); miss+=int((w.min(0)<=0).sum())
        np.minimum(rec,w.min(1),out=rec); face=min(face,f.min()); return w,f
    def signs(n): return rng.choice([-1.,1.],(n,B,2))
    nc=min(2**(K+2*B),draws) if K+2*B<14 else draws      # corners first
    if K+2*B<14:
        i=np.arange(2**(K+2*B))[:nc]; bits=((i[:,None]>>np.arange(K+2*B))&1).astype(float)
    else: bits=rng.integers(0,2,(nc,K+2*B)).astype(float)
    fr=bits[:,:K]; sg=(2*bits[:,K:]-1).reshape(nc,B,2); ph=phases(m,rng,nc)
    out=[]
    for a in range(0,nc,2500): out.append(go(fr[a:a+2500],sg[a:a+2500],ph[a:a+2500]))
    W=np.concatenate([o[0] for o in out],1); Fc=np.concatenate([o[1] for o in out]); first=(rec*1e3).copy(); c_miss=miss
    if climb:                                                  # flip one coordinate at a time from the worst corner
        for obj in list(range(len(W)))+['face']:
            v=W[obj] if obj!='face' else Fc
            if not np.isfinite(v).any(): continue
            b=v.argmin(); cur=(fr[b].copy(),sg[b].copy(),ph[b]); best=v[b]
            for _ in range(12):
                n=K+2*B+3; F=np.repeat(cur[0][None],n,0); S=np.repeat(cur[1][None],n,0); P=np.full(n,cur[2])
                for j in range(K): F[j,j]=1-F[j,j]
                for j in range(2*B): S[K+j,j//2,j%2]*=-1
                P[-3:]=phases(m,rng,3)
                w,f=go(F,S,P); z=w[obj] if obj!='face' else f
                if z.min()>=best-1e-9: break
                q=z.argmin(); best=z[q]; cur=(F[q].copy(),S[q].copy(),P[q])
    for a in range(0,draws,2500):                              # then uniform
        n=min(2500,draws-a); go(rng.random((n,K)),signs(n)*rng.random((n,B,1)) if B else signs(n),phases(m,rng,n))
    return dict(runs=total,corner_runs=nc,misses=miss,corner_mV=first.round(4).tolist(),worst_mV=(rec*1e3).round(4).tolist(),
                face_uV=None if not np.isfinite(face) else round(face*1e6,2))

if __name__=='__main__':
    d,c,p=map(Path,sys.argv[1:4]); n=int(sys.argv[4]) if len(sys.argv)>4 else 10000
    cert=json.loads(p.read_text())
    m=Model(d.read_text(),json.loads(c.read_text()),cert if cert['verdict']=='PROVED' else None,tree=os.environ.get('TREE','.'))
    out=search(m,n,7)
    print(d.stem,cert['verdict'],json.dumps(out,default=float))
    if cert['verdict']=='PROVED' and (out['misses'] or (out['face_uV'] or 0)<-.5): raise SystemExit('CONTRADICTION')
