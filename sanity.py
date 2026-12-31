"""Point and component checks complement the rejection tests. No sampling in check.py."""
from fractions import Fraction as Q
from itertools import product
from random import Random
from net import source, sample, envelope, require, fixed, Circuit
from laws import enclose, lookup, value_gradient, archive
from physics import inverse
from solve import solve
from check import check
from pathlib import Path
from tempfile import TemporaryDirectory

def run():
    rng=Random(901)
    def draw(a,b): return Q(rng.randint(a,b),100)
    def pair(a,b): return tuple(sorted((draw(a,b),draw(a,b))))
    # Independent direct point formula at random interval points.
    for i in range(500):
        pol=1 if i%2 else -1
        w,l=Q(1,10**6),Q(1,10**7)
        vs=[pair(-10,110) for _ in range(3)]+[fixed(Q(int(pol<0)))]
        shift=pair(-3,3)
        temp=pair(0,7000)
        vals=[(a+b)/2 if i%3==0 else rng.choice((a,b)) for a,b in vs+[shift,temp]]
        d,g,s,b,m,t=vals
        dr=pol*(d-s)
        u=max(0,pol*(g+m)-min(pol*d,pol*s)-Q(3,10)+(t-27)*Q(3,5000))
        current=(1 if pol==1 else Q(-1,2))*u*min(max(dr,-u),u)
        for law in ('alpha','table'):
            z=enclose(law,(pol,w,l),vs,temp,shift)
            for term,v,I,C in [(0,d,-current,Q(1,5)),(1,g,0,Q(2,5)),(2,s,current,Q(1,5))]:
                for (a,h),x in zip(z[term],(I,C*(v-b),C)):
                    require(a<=x<=h,'point not enclosed')
    # Every grid square, including those cut by the saturation seam.
    for i,j in product(range(100),repeat=2):
        u,d=Q(2*i+1,100),Q(2*j+1,100)
        require(0<=lookup(u,d)-u*min(u,d)<=Q(1,10000),'grid error')
    for u,d in [(Q(-1),Q(1)),(Q(1),Q(2)),(Q(1),Q(1,2))]:
        f,a,b=value_gradient(u,d)
        h=Q(1,10000)
        F=lambda v,x:max(0,v)*min(max(0,v),x)
        require((F(u+h,d)-F(u-h,d))/(2*h)==a and (F(u,d+h)-F(u,d-h))/(2*h)==b
                and f==F(u,d),'exact derivative')
    require(len(archive())==1120,'legacy coverage')
    for p in (0,1):
        for g in (-30,960):
            for i in range(-40,240):
                cell=archive()[p,1000,5*i,5*i+5,g,g+70]
                require(all(a<=b for a,b in cell) and cell[2][0]>0,'legacy interval or slope')
    w=source('pulse(0 2 3p 2p 1p 4p 8p)',{},1)
    require(envelope(w,20,21)==(1,2) and envelope(w,12,None)==(0,2),'PULSE period')
    w=source('pwl(0 0 1p -1 1.1p 4 5p 0)',{},1)
    require(envelope(w,0,2)==(-1,4) and sample(w,Q(21,20))==Q(3,2),'PWL internal peak')
    A=inverse([[fixed(Q(3)),fixed(Q(-1))],[fixed(Q(-1)),fixed(Q(4))]])
    require(A==[[fixed(Q(4,11)),fixed(Q(1,11))],[fixed(Q(1,11)),fixed(Q(3,11))]],'matrix inverse')
    c=Circuit('cases/latch.sp','extra/tight.json')
    wire,reason=solve(c)
    require(wire is None and 'at 0 ps' in reason and 'mV slack' in reason,'expected inconclusive')
    print('UNDECIDED control:',reason)
    # Exercise hierarchical local nodes, three and four states, off-grid observation,
    # and an instantaneous probe on the right side of a phase boundary.
    import json
    from net import read_json
    with TemporaryDirectory(dir='.') as path:
        p,q=Path(path)/'test.sp',Path(path)/'claim.json'
        for count in (3,4):
            deck='* local\n.subckt sub a\nC1 a 0 5f\nC2 b 0 5f\nR1 a b 10k\n.ends\nX1 x sub\n'
            ns=['x','x1.b']
            for j in range(2,count):
                ns.append('v'+str(j))
                deck+=f'C{j} {ns[-1]} 0 5f\n'
            p.write_text(deck+'.end\n')
            spec=dict(law='alpha',supply={},temperature=[27,27],mismatch={},loads={},
                      initial={n:[0,.05] for n in ns},budget={n:0 for n in ns},window=5,
                      phases=[5,8],step=3,claims=[['below','x1.b',.08,1,2],['below','x',.08,5,5]])
            q.write_text(json.dumps(spec))
            c=Circuit(p,q)
            cert,msg=solve(c)
            require(cert and check(c,read_json(cert)),'hierarchy or readout')
    print('Component, derivative, grid, pulse, tail, matrix and 3/4-state checks passed.')

if __name__=='__main__': run()
