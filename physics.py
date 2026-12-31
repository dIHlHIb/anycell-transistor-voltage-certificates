"""Map each face to an outward velocity interval. Search and checker share these semantics."""
from laws import Z, CHART, add, sub, mul, inv, neg, scale, enclose
from net import require, fixed, envelope, Q

U=10**6  # integer microvolt levels
JUNCTION=Q(3,10)  # V, largest forward bulk bias at which leaving out the diode is accepted
def ceil(q): return -(-q//1)

def inverse(A):
    # Interval Gauss-Jordan. The pivot column itself is exact after elimination.
    n=len(A)
    rows=[row[:] + [fixed(Q(i==j)) for j in range(n)] for i,row in enumerate(A)]
    for i in range(n):
        a=inv(rows[i][i])
        rows[i]=[mul(x,a) for x in rows[i]]
        rows[i][i]=fixed(Q(1))
        for j in range(n):
            if j!=i:
                rows[j]=[sub(x,mul(rows[j][i],y)) for x,y in zip(rows[j],rows[i])]
                rows[j][i]=Z
    return [row[n:] for row in rows]

class System:
    def __init__(self,c,point=None):
        self.c=c
        r=self.r=c.ranges.copy()
        budget=c.budget
        if point is not None:
            require(type(point)==dict and point.keys()==r.keys(),'witness parameter coverage')
            for name,v in point.items():
                require(type(v)==Q and r[name][0]<=v<=r[name][1],f'illegal witness {name}')
                r[name]=fixed(v)
            budget=[0]*len(c.nodes)
        self.initial=[ceil(U*x) for n in c.nodes for x in (r[':'+n][1],-r[':'+n][0])]
        self.dc={'0':Z,**{n:r['@'+n] for n in c.dc if n!='0'}}
        idx=self.index={n:i for i,n in enumerate(c.nodes)}
        self.mos=list(c.parts['m'].items())
        size=self.size=len(idx)
        A=[[Z]*size for _ in idx]
        self.nonlinear=c.law=='legacy'
        self.shunt=[Z]*size
        for k,((i,j),_) in c.parts['c'].items():
            for n,m in ((i,j),(j,i)):
                if n=='0': continue
                a=idx[n]
                A[a][a]=add(A[a][a],r[k])
                if m!='0':
                    require(not self.nonlinear,'legacy requires diagonal loads')
                    A[a][idx[m]]=sub(A[a][idx[m]],r[k])
                else: self.shunt[a]=add(self.shunt[a],r[k])
        for name,(nodes,m) in self.mos:
            if self.nonlinear:
                require(nodes[0] in idx and all(n in self.dc for n in nodes[1:]),'legacy needs fixed G,S,B')
                vs=[CHART]+[self.dc[n] for n in nodes[1:]]
            else:
                vs=[Z]*4  # slopes constant for these two laws
            for t,(_,_,slope) in enclose(c.law,m,vs,r['T'],r[name]).items():
                if nodes[t] in idx:
                    a=idx[nodes[t]]
                    A[a][a]=add(A[a][a],slope)
        self.J=inverse(A)
        # Round memory upward on a finer grid than the levels.
        self.cap=[Q(ceil(10**12*sum(max(abs(l),abs(h))*b for (l,h),b in zip(row,budget))),10**12)
                  for row in self.J]

    def slab(self,t,u):
        c=self.c
        self.time=t
        self.pins={**self.dc,**{n:envelope(w,t,u) for n,w in c.waves.items()}}
        self.independent=[(a,b,envelope(w,t,u)) for (a,b),w in c.parts['i'].values()]

    def box(self,a,b):
        return {n:(-Q(max(a[2*i+1],b[2*i+1])+1,U)-self.cap[i],
                    Q(max(a[2*i],b[2*i])+1,U)+self.cap[i]) for i,n in enumerate(self.c.nodes)}

    def domain(self,a,b):
        v={**self.pins,**self.box(a,b)}
        for name,(nodes,m) in self.mos:
            # No law here has a bulk diode, so none may be able to conduct.
            bulk=v[nodes[3]]
            for n in (nodes[0],nodes[2]):
                if n==nodes[3]: continue
                forward=bulk[1]-v[n][0] if m[0]==1 else v[n][1]-bulk[0]
                require(forward<=JUNCTION,f'{name} at {self.time} ps: bulk junction to {n} may be '
                        f'{float(forward)*1000:.4g} mV forward, outside every law here')
            if self.c.law!='alpha': self.terminal(name,nodes,m,v)

    def terminal(self,name,nodes,m,v):
        try:
            return enclose(self.c.law,m,[v[k] for k in nodes],self.r['T'],self.r[name])
        except ValueError as e:
            raise ValueError(f'{name} at {self.time} ps: {e}') from e

    def speed(self,a,b,f):
        """Signed undisturbed derivative plus reflected-memory rate, in microvolt/ps."""
        i=f//2
        v={**self.pins,**self.box(a,b)}
        n=self.c.nodes[i]
        l,h=v[n]
        edge=Q(min(a[f],b[f]),U)
        v[n]=(l,-edge) if f%2 else (edge,h)
        require(v[n][0]<=v[n][1],'inverted face')
        F=[Z]*self.size
        dep={k:j for k,j in self.index.items() if self.J[i][j]!=Z}
        C=self.shunt[i]
        def stamp(k,x):
            if k in dep:
                j=dep[k]
                F[j]=add(F[j],x)
        for name,(nodes,m) in self.mos:
            if not (nodes[0] in dep or nodes[2] in dep): continue
            terms=self.terminal(name,nodes,m,v)
            for t,(flow,_,slope) in terms.items():
                stamp(nodes[t],flow)
                if self.nonlinear and nodes[t]==n: C=add(C,slope)
        for (x,y),R in self.c.parts['r'].values():
            flow=scale(sub(v[x],v[y]),1000/R)
            stamp(x,neg(flow))
            stamp(y,flow)
        for x,y,flow in self.independent:
            stamp(x,neg(flow))
            stamp(y,flow)
        if self.nonlinear:
            dv=mul(F[i],inv(C))
        else:
            dv=Z
            for j in dep.values():
                dv=add(dv,mul(F[j],self.J[i][j]))
        return U*((-dv[0] if f%2 else dv[1])+self.cap[i]/self.c.window)
