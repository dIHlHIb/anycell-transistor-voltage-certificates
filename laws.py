"""Device interface. enclose returns terminal -> (injected mA, fC, own dQ/dV in fF).
Only dynamic terminals need be returned. Charges must be separable with fixed references.
All endpoints are rational. No interpolation of legacy data.
"""
import hashlib, json
from functools import lru_cache
from pathlib import Path
from net import Q, fixed, require

Z=fixed(Q(0))
def neg(x): return -x[1],-x[0]
def add(x,y): return x[0]+y[0],x[1]+y[1]
def sub(x,y): return x[0]-y[1],x[1]-y[0]
def mul(x,y):
    p=(x[0]*y[0],x[0]*y[1],x[1]*y[0],x[1]*y[1])
    return min(p),max(p)
def scale(x,s): return (x[0]*s,x[1]*s) if s>=0 else (x[1]*s,x[0]*s)
def inv(x):
    require(x[0]>0,'nonpositive capacitance pivot')
    return Q(1)/x[1],Q(1)/x[0]

def pinned(file,digest):
    raw=(Path(__file__).parent/'models'/file).read_bytes()
    require(hashlib.sha256(raw).hexdigest()==digest,'unrecognized device data '+file)
    return raw

@lru_cache(None)
def grid():
    raw=pinned('dc.txt','a1904813f0f812484c3a48fc4189848fb22fc94f520d27c0d7c3655b1724b733')
    return [list(map(int,line.split())) for line in raw.splitlines()]

def lookup(u,d):
    require(0<=u<=2 and 0<=d<=2,'DC table domain exceeded')
    x,y=u*50,d*50
    i,j=min(99,int(x)),min(99,int(y))
    a,b=x-i,y-j
    t=grid()
    # Triangles split along the positive diagonal.
    edge=t[i+1][j] if a>=b else t[i][j+1]
    return ((1-max(a,b))*t[i][j]+abs(a-b)*edge+min(a,b)*t[i+1][j+1])/Q(2500)

def value_gradient(u,d):
    """Magnitude and exact partial derivatives wrt raw overdrive and nonnegative drop.
    At a seam the formula gives one incident branch."""
    if u<=0: return 0,0,0
    if d>=u: return u*u,2*u,0
    return u*d,d,u

def drive(law,d,g,s):
    if d<s: return -drive(law,s,g,d)
    u=max(0,g-s)
    if law=='alpha': return value_gradient(u,d-s)[0]
    return lookup(u,d-s)

@lru_cache(None)
def archive():
    rows=json.loads(pinned('legacy.json','d8bbcce2806fe820c0c570dc5f4e54aba5dba942d02a465f8659a02bb9382c81'))
    return {tuple(k):r for k,r in rows}

CHART=Q(-1,5),Q(6,5)
def in_chart(slack,desc):
    if slack<0:
        raise ValueError(f'{desc} domain: {float(slack)*1000:.7g} mV slack')

def legacy(m,vs,temp,shift):
    pol,w,l=m
    d,g,s,b=vs
    require((w,l)==(Q(1,10**6),Q(45,10**9)) and temp==fixed(27) and
            s==b==fixed(int(pol<0)),'legacy geometry, rail or temperature')
    g=scale(add(g,shift),1000)
    band=next(((a,h) for a,h in ((-30,40),(960,1030)) if a<=g[0]<=g[1]<=h),None)
    require(band is not None,'legacy gate not in covered DC band')
    in_chart(min(d[0]-CHART[0],CHART[1]-d[1]),'legacy drain')
    def index(x): return min(239,int(x*200//1))
    rows=[archive()[int(pol<0),1000,i*5,i*5+5,*band] for i in range(index(d[0]),index(d[1])+1)]
    def hull(j):
        return Q(min(r[j][0] for r in rows),10**9),Q(max(r[j][1] for r in rows),10**9)
    return {0:(hull(1),hull(0),hull(2))}

def enclose(law,m,vs,temp,shift):
    if law=='legacy': return legacy(m,vs,temp,shift)
    require(law in ('alpha','table'),'unknown transistor law')
    pol,w,l=m
    d,g,s,b=vs
    # Gate shift before polarity normalization. Subtract Vt(T).
    x,y=scale(d,pol),scale(s,pol)
    gate=add(scale(add(g,shift),pol),scale(sub(temp,fixed(27)),Q(6,10000)))
    gate=sub(gate,fixed(Q(3,10)))
    # Check the whole chart, including large overdrive at zero current.
    if law=='table':
        in_chart(2-max(gate[1]-min(x[0],y[0]),x[1]-y[0],y[1]-x[0]),'DC table')
    # In each exchange half +drive increases in d, decreases in s.
    low=drive(law,x[0],gate[0] if x[0]>=y[1] else gate[1],y[1])
    high=drive(law,x[1],gate[1] if x[1]>=y[0] else gate[0],y[0])
    err=Q(1,10000) if law=='table' else 0
    ids=scale((low-err,high+err),pol*w/l*(Q(1,10) if pol==1 else Q(1,20)))
    cd=w*200000
    return {j:(i,scale(sub(vs[j],b),c),fixed(c))
            for j,(i,c) in enumerate(((neg(ids),cd),(Z,2*cd),(ids,cd)))}
