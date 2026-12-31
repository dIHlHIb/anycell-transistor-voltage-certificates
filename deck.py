"""Flatten a checked alpha witness to an ordinary ngspice B-source deck."""
from net import Q, integer, require
from check import check, witness

def fmt(x): return format(float(x),'.17g')

def export(c,cert,path):
    check(c,cert)
    pt=witness(c,cert)
    require(pt is not None,'need a refutation')
    nodes=sorted(set(c.nodes)|set(c.dc)|set(c.waves))
    ids={n:('0' if n=='0' else 'n'+str(j)) for j,n in enumerate(nodes)}
    def volts(n): return '0' if n=='0' else 'v('+ids[n]+')'
    def wave(w,f):
        kind,pts,p=w
        if kind=='dc': return fmt(pts[0][1]*f)
        if p is None:
            return 'PWL('+' '.join(fmt(t/10**12)+' '+fmt(x*f) for t,x in pts)+')'
        (d,l),(r,h),(e,_),(a,_)=pts
        times=[d,r-d,a-e,e-r,p]
        return 'PULSE('+fmt(l*f)+' '+fmt(h*f)+' '+' '.join(fmt(t/10**12) for t in times)+')'
    lines=['* AnyCell exact model, decimal simulator replay. Positive margin here means violation.',
           '* '+str(ids)]
    for k,parts in c.parts.items():
        for j,(name,(args,val)) in enumerate(parts.items()):
            pair=' '.join(ids[n] for n in args[:2])
            if k=='m':
                d,g,s,b=args
                pol,w,l=val
                vd,vg,vs=['('+str(pol)+'*'+volts(n)+')' for n in (d,g,s)]
                off=pol*pt[name]-Q(3,10)+Q(6,10000)*(pt['T']-27)
                u=f'max(0,({vg}+({fmt(off)})-min({vd},{vs})))'
                beta=pol*w/l/(10000 if pol==1 else 20000)
                lines.append(f'B{j} {ids[d]} {ids[s]} I={fmt(beta)}*{u}*max(-{u},min({u},{vd}-{vs}))')
                for t,n in enumerate((d,g,s)):
                    if n in c.nodes:
                        lines.append(f'Cdev{j}t{t} {ids[n]} 0 {fmt(w*200000*(2 if t==1 else 1)/10**15)}')
                continue
            if k=='v': x=fmt(pt['@'+args[0]]) if val[0]=='dc' else wave(val,1)
            elif k=='i': x=wave(val,Q(1,1000))
            elif k=='r': x=fmt(val)
            else: x=fmt(pt[name]/10**15)
            lines.append(f'{k}{j} {pair} {x}')
    lines.append('.ic '+' '.join(volts(n)+'='+fmt(pt[':'+n]) for n in c.nodes))
    t=integer(cert['time'])
    lines.extend(['.options reltol=1e-8 abstol=1e-14 vntol=1e-10 method=gear',
                  f'.tran 0.01p {t+1}p 0 0.01p uic'])
    for i,n in enumerate(c.nodes):
        lines.append(f'.meas tran state{i} find {volts(n)} at={t}p')
    kind,ns,limit,_,_=c.claims[integer(cert['index'])]
    expr='-'.join('state'+str(c.nodes.index(n)) for n in ns)
    violation=expr+'-('+fmt(limit)+')' if kind=='below' else fmt(limit)+'-('+expr+')'
    lines.extend([f".meas tran violation param='{violation}'",'.end'])
    path.write_text('\n'.join(lines)+'\n')
