"""Strict SPICE subset and exact specification. Units after parsing: V, mA, fF, ps."""
from fractions import Fraction as Q
from pathlib import Path
import hashlib, json, re

def require(test, why):
    if not test:
        raise ValueError(why)

def unique(pairs):
    out = {}
    for k,v in pairs:
        require(k not in out, f"duplicate key {k}")
        out[k] = v
    return out

def decimal(s):
    require(len(s)<=60 and abs(int(re.split('[eE]',s)[1] if 'e' in s.lower() else '0'))<=60,
            'decimal too long')
    return Q(s)

def read_json(raw):
    def invalid(x):
        raise ValueError("nonfinite number " + x)
    return json.loads(raw, object_pairs_hook=unique, parse_float=decimal,
                      parse_int=decimal, parse_constant=invalid)

def exact(x):
    require(type(x) in (Q,int), f"expected number, got {x!r}")
    return Q(x)

def span(pair):
    require(type(pair)==list and len(pair)==2, 'expected [lo,hi]')
    l,h = map(exact,pair)
    require(l<=h, f"reversed interval {pair}")
    return l,h

def fixed(x):
    return x,x

def integer(x):
    require(exact(x).denominator==1 and x>=0, 'expected nonnegative integer')
    return int(x)

def keys(d, allowed, desc, full=False):
    require(type(d)==dict, f'expected object for {desc}')
    require(set(d)<=set(allowed), f"unknown {desc}: {sorted(set(d)-set(allowed))}")
    if full:
        require(set(d)==set(allowed),f"missing {desc}: {set(allowed)-set(d)}")

suffix = {'':0,'f':-15,'p':-12,'n':-9,'u':-6,'m':-3,'k':3,'meg':6,'g':9}
def quantity(s, params):
    if s.startswith('{') and s.endswith('}') and s[1:-1] in params:
        return params[s[1:-1]]
    m = re.fullmatch(r'([+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?)([a-z]*)',s)
    require(m and m[2] in suffix,f'bad number, suffix or parameter {s}')
    return decimal(m[1])*Q(10)**suffix[m[2]]

def ident(s):
    require(re.fullmatch('[a-z0-9_]+',s),f"invalid identifier {s}")
    require(s!='gnd','gnd is ground in SPICE but not here, write 0 or rename')
    # In an ngspice R or C value these are simulator variables, even if .param defines them.
    require(s not in ('temper','time','hertz'),f'{s} is a live variable in ngspice, rename')
    return s

def assignments(fields, params, scope=None):
    for item in fields:
        require(item.count('=')==1,'expected name=value')
        name,val=item.split('=')
        require(ident(name) not in params,f'duplicate assignment {name}')
        require(name[0].isalpha(),f'parameter name must start with a letter: {name}')
        params[name]=quantity(val,params if scope is None else scope)
    return params

# A waveform is (kind, ((ps,value),...), period or None).
def source(spec,params,scale):
    if '(' not in spec:
        f=spec.split()
        if f[0]=='dc': f=f[1:]
        require(len(f)==1,'invalid DC source')
        return 'dc',((Q(0),quantity(f[0],params)*scale),),None
    m=re.fullmatch(r'(pwl|pulse)\s*\(([^()]+)\)',spec)
    require(m,'invalid source syntax')
    data=[quantity(x,params) for x in m[2].split()]
    if m[1]=='pwl':
        require(4<=len(data)<=2048 and len(data)%2==0,'PWL arity')
        pts=tuple((t*10**12,x*scale) for t,x in zip(data[::2],data[1::2]))
        require(pts[0][0]==0 and all(a[0]<b[0] for a,b in zip(pts,pts[1:])),
                'PWL must start at 0 and increase strictly in time')
        return 'pwl',pts,None
    require(len(data)==7,'PULSE needs seven arguments')
    l,h=[x*scale for x in data[:2]]
    d,r,f,w,p=[x*10**12 for x in data[2:]]
    require(d>=0 and min(r,f,w)>0 and r+w+f<=p,'invalid PULSE timing')
    return 'pulse',((d,l),(d+r,h),(d+r+w,h),(d+r+w+f,l)),p

def sample(w,t):
    _,pts,p=w
    a,x=pts[0]
    if t<=a: return x
    if p: t=a+(t-a)%p
    for b,y in pts[1:]:
        if t<=b: return x+(y-x)*(t-a)/(b-a)
        a,x=b,y
    return x

def envelope(w,a,b):
    # Over all future times if b is None.
    _,pts,p=w
    vs=[sample(w,a)]
    if b is not None: vs.append(sample(w,b))
    for t,x in pts:
        if p and t<a: t+=(-((t-a)//p))*p
        if a<=t and (b is None or t<=b): vs.append(x)
    return min(vs),max(vs)

def parse(raw):
    # str.splitlines also breaks at FF, VT, lone CR and 1C..1E, where SPICE does not.
    text=raw.decode('ascii').replace('\r\n','\n')
    require(all(c in '\t\n' or ' '<=c<='~' for c in text),
            'control character in deck (LF or CRLF lines, tabs and printable ASCII only)')
    lines=text.lower().split('\n')
    # ngspice executes a comment that starts with *# and treats *ng_script as a command file.
    require(not any(re.match(r'\s*\*(#|\s*ng_script)',l) for l in lines),
            'comment that ngspice would execute (*# or *ng_script)')
    require(lines and lines[0].lstrip().startswith('*'),'start deck with a * title')
    defs,params,top={},{},[]
    active=None
    ended=False
    for i,line in enumerate(lines,1):
        line=line.strip()
        if not line or line.startswith('*'): continue
        require(not ended,'input after .end')
        op,*args=line.split()
        if op=='.param':
            require(active is None and args,'global .param only')
            assignments(args,params)
        elif op=='.subckt':
            require(active is None and len(args)>1,'invalid .subckt')
            active=ident(args[0])
            ports=tuple(map(ident,args[1:]))
            require(active not in defs and len(set(ports))==len(ports) and '0' not in ports,
                    'duplicate subcircuit or illegal ports')
            defs[active]=(ports,[])
        elif op=='.ends':
            require(active and args in ([],[active]),'mismatched .ends')
            active=None
        elif op=='.end':
            require(not args and not active,'misplaced .end')
            ended=True
        else:
            require(ident(op)[0] in 'mcrvix',f'unsupported element {op} at {i}')
            (top if active is None else defs[active][1]).append((op,args))
    require(ended,'missing .end')
    seen=set()
    def expand(parts,prefix,bindings,stack):
        def node(n):
            return '0' if n=='0' else bindings.get(ident(n),prefix+n)
        for op,args in parts:
            k=op[0]
            name=prefix+op
            require(name not in seen, f'duplicate element {name}')
            seen.add(name)
            require(len(seen)<=256 and len(stack)<16,'expansion limit')
            if k=='x':
                require(args and args[-1] in defs, f'unknown subcircuit {name}')
                sub=args[-1]
                ports,body=defs[sub]
                require(len(ports)==len(args)-1 and body and sub not in stack,
                        f'arity, empty or recursive instance {name}')
                yield from expand(body,name+'.',dict(zip(ports,map(node,args[:-1]))),stack+[sub])
                continue
            count=4 if k=='m' else 2
            require(len(args)>count, f'missing value {name}')
            nodes=tuple(map(node,args[:count]))
            attr=args[count:]
            if k=='m':
                require(attr[0] in ('n','p'), f'unknown model {attr[0]}')
                geo=assignments(attr[1:],{},params)
                keys(geo,('w','l'),'geometry',True)
                require(min(geo.values())>0,'positive W and L required')
                value=(1 if attr[0]=='n' else -1,geo['w'],geo['l'])
            elif k in 'vi':
                value=source(' '.join(attr),params,1000 if k=='i' else 1)
            else:
                require(len(attr)==1,'extra component fields')
                value=quantity(attr[0],params)*(10**15 if k=='c' else 1)
                require(value>0,f'nonpositive {name}')
            require(k=='m' or nodes[0]!=nodes[1],f'shorted {name}')
            yield k,name,nodes,value
    return list(expand(top,'',{},[]))

class Circuit:
    def __init__(self,sp,claim):
        raw,spec=Path(sp).read_bytes(),Path(claim).read_bytes()
        require(max(len(raw),len(spec))<=65536,'deck or claim too large')
        self.binding=[hashlib.sha256(blob).hexdigest() for blob in (raw,spec)]
        elements=parse(raw)
        d=read_json(spec)
        keys(d,'law supply temperature mismatch loads initial window budget phases step claims'.split(),
             'claim field',True)
        self.law=d['law']
        require(self.law in ('alpha','table','legacy'),'unknown law')
        self.parts={k:{} for k in 'mvicr'}
        pins={'0'}
        allnodes=set()
        for k,name,n,v in elements:
            self.parts[k][name]=(n,v)
            allnodes.update(n)
            if k=='v':
                require(n[1]=='0' and n[0] not in pins, f'non-grounded or duplicate voltage driver {name}')
                pins.add(n[0])
        self.nodes=sorted(allnodes-pins)
        require(2<=len(self.nodes)<=5,'expected 2 to 5 dynamic nodes')
        self.ranges={}
        def put(k,r): self.ranges[k]=r
        put('T',span(d['temperature']))
        require(-100<=self.ranges['T'][0]<=self.ranges['T'][1]<=200,'temperature outside law')
        keys(d['supply'],self.parts['v'],'supply')
        self.dc={'0':fixed(Q(0))}
        self.waves={}
        for name,((n,_),w) in self.parts['v'].items():
            if w[0]=='dc':
                r=span(d['supply'][name]) if name in d['supply'] else fixed(sample(w,0))
                self.dc[n]=r
                put('@'+n,r)
            else:
                require(name not in d['supply'],'supply range needs DC')
                self.waves[n]=w
        keys(d['loads'],self.parts['c'],'capacitor')
        shunts=set()
        for name,((i,j),c) in self.parts['c'].items():
            require({i,j}<=set(self.nodes+['0']), 'capacitors require ground or state terminals')
            if '0' in (i,j): shunts.update((i,j))
            r=span(d['loads'][name]) if name in d['loads'] else fixed(c)
            require(r[0]>0,'nonpositive load')
            require(c/1000<=r[0] and r[1]<=c*1000,
                    f'load range of {name} is over 1000 times off the deck value (loads are in fF)')
            put(name,r)
        require(set(self.nodes)<=shunts,'need grounded shunt at each state')
        mm=d['mismatch']
        keys(mm,set(self.parts['m'])|{'*'},'mismatch')
        if '*' in mm: span(mm['*'])
        for name,((dr,g,s,b),geo) in self.parts['m'].items():
            require(b in self.dc, f'{name} needs DC bulk')
            require(name in mm or '*' in mm,f'missing gate shift {name}')
            put(name,span(mm.get(name,mm.get('*'))))
        for field in ('initial','budget'): keys(d[field],self.nodes,field,True)
        for n in self.nodes: put(':'+n,span(d['initial'][n]))
        self.window=exact(d['window'])
        self.budget=[exact(d['budget'][n]) for n in self.nodes]
        require(self.window>0 and min(self.budget)>=0,'invalid disturbance budget')
        require(all(b==0 or b>=Q(1,10**5) for b in self.budget),
                'positive budget below a tenth of an electron (budgets are in fC)')
        self.step=integer(d['step'])
        require(self.step>0,'zero step')
        def time(v): return None if v=='inf' else integer(v)
        require(type(d['phases'])==list and d['phases'],'missing phases')
        self.ends=list(map(time,d['phases']))
        self.times=[0]
        for j,t in enumerate(self.ends):
            a=self.times[-1]
            if t is None:
                require(j==len(self.ends)-1,'infinite phase must be last')
                self.times.append(None)
            else:
                require(a<t and t<=10**9 and (t-a)<=10000*self.step,'invalid phase end or too many steps')
                self.times.extend(range(a+self.step,t,self.step))
                self.times.append(t)
            require(len(self.times)<=10001,'step limit')
        self.claims=[]
        require(type(d['claims'])==list and d['claims'],'no claims')
        for test in d['claims']:
            require(type(test)==list and test and test[0] in ('above','below','order')
                    and len(test)==5+(test[0]=='order'),'bad predicate')
            kind,*names,value,l,h=test
            require(all(n in self.nodes for n in names) and len(set(names))==len(names),'bad probe')
            l,h=integer(l),time(h)
            require((h is None or l<=h) and (self.ends[-1] is None or
                    (h is not None and h<=self.ends[-1])),'observation outside phases')
            self.claims.append((kind,names,exact(value),l,h))
