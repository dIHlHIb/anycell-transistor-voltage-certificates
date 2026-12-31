"""Corrupted inputs and certificates through the same file readers as check.py. Run in public/."""
from pathlib import Path
from tempfile import TemporaryDirectory
from net import Circuit, require
from check import check, load
from emit import inputs
import json

def replace(s,old,new):
    require(old in s,'invalid mutation setup: '+old)
    return s.replace(old,new,1)

def corruptions(root):
    count=0
    def refuse(case,label,contains,*,net=None,spec=None,edit=None,raw=None,rebind=False):
        nonlocal count
        sp,cl=inputs(case)
        a,b,p=root/'bad.sp',root/'bad.claim',root/'bad.json'
        a.write_text(replace(sp.read_text(),*net) if net else sp.read_text(),newline='')
        b.write_text(replace(cl.read_text(),*spec) if spec else cl.read_text())
        text=Path('evidence',case+'.json').read_text()
        if edit:
            d=json.loads(text)
            edit(d)
            text=json.dumps(d)
        if raw: text=replace(text,*raw)
        p.write_text(text)
        try:
            c=Circuit(a,b)
            cert=load(p)
            if rebind: cert['binding']=c.binding
            check(c,cert)
        except ValueError as e:
            if contains not in str(e):
                raise RuntimeError(f'{label} wrong diagnostic: {e}') from e
            count+=1
            print(count,label,'=> REFUSED',e)
            return
        raise RuntimeError('ACCEPTED CORRUPTION '+label)
    def change(i,j,delta):
        def mut(d): d['levels'][i][j]+=delta
        return mut
    good=load('evidence/mux.json')
    change(1,0,-1)(good)
    check(Circuit(*inputs('mux')),good)
    print('Positive control accepted: tightened 1 uV within 8.44 uV slack')
    refuse('mux','tighten launch by 1 uV','entry face',edit=change(0,0,-1))
    refuse('mux','tighten first flow by 1 uV','drift',edit=change(1,1,-1))
    refuse('mux','postpone selector','drift',edit=change(5,1,-1000))
    refuse('mux','empty interval','empty interval',edit=change(1,0,-1000000))
    refuse('mux','omit face','face count',edit=lambda d:d['levels'][1].pop())
    refuse('mux','omit last slab','time coverage',edit=lambda d:d['levels'].pop())
    refuse('mux','extra breakpoint','time coverage',edit=lambda d:d['levels'].append(d['levels'][-1]))
    refuse('mux','boolean as number','integer microvolts',edit=lambda d:d['levels'][0].__setitem__(1,False))
    refuse('mux','sub-grid endpoint','integer microvolts',edit=lambda d:d['levels'][0].__setitem__(1,0.5))
    refuse('mux','duplicate JSON key','duplicate key',raw=('{','{"levels":[],'))
    refuse('mux','NaN endpoint','nonfinite',raw=('25000','NaN'))
    refuse('mux','trust me flag','unknown certificate',edit=lambda d:d.update(trusted=True))
    refuse('mux','tampered label','wrong verdict',edit=lambda d:d.update(verdict='SAFE'))
    refuse('mux','wrong deck digest','digest mismatch',edit=lambda d:d['binding'].reverse())
    refuse('latch','reset memory by narrowing box','tail transfer',edit=change(-1,1,-1))
    refuse('sram','omit infinite tail','time coverage',edit=lambda d:d['levels'].pop())
    refuse('sram','move stationary face inward','drift',edit=change(-1,2,-50000))
    refuse('sram','replace infinite tail with finite launch','drift',
           edit=lambda d:d['levels'].__setitem__(-1,d['levels'][-2]))
    refuse('level','lost witness temperature','missing witness',edit=lambda d:d['point'].pop('T'))
    refuse('level','out of range witness','illegal witness',edit=lambda d:d['point'].update(T='-1'))
    refuse('level','witness at wrong time','outside observation',edit=lambda d:d.update(time=71))
    refuse('level','wrong witness predicate','probe 1',edit=lambda d:d.update(index=1))
    refuse('level','foreign witness predicate','bad witness',edit=lambda d:d.update(index=7))
    refuse('level','witness as proof','unknown certificate',edit=lambda d:d.update(verdict='PROVED'))
    refuse('level','false violation at easier target','probe 0',
           spec=('"y", 0.8','"y", 0.6'),rebind=True)
    refuse('mux','overclaim by 54 mV','probe 0',spec=('"y", 0.8','"y", 1.0'),rebind=True)
    refuse('latch','reverse storage order','probe 0',spec=('"q", "qb"','"qb", "q"'),rebind=True)
    refuse('mux','ignore larger disturbance','drift',spec=('"y": 0.02','"y": 0.2'),rebind=True)
    refuse('mux','stale deck with new capacitance','digest mismatch',net=('5f','3f'))
    refuse('mux','rebound missing switch drive','drift',net=('X1 v','X1 0'),rebind=True)
    refuse('five','rebound current reversal','drift',net=('I1 0 a','I1 a 0'),rebind=True)
    refuse('legacy','unsupported legacy size','legacy geometry',net=('1u','2u'),rebind=True)
    for case,old,new,why in [
      ('mux','Cy y 0 5f','Cy y 0 -5f','nonpositive'),
      ('mux','Cy y 0 5f','Cy y z 5f','grounded shunt'),
      ('mux','Cy y 0 5f','Cy y s 5f','capacitors require'),
      ('mux','Vdd v 0','Vdd v z','non-grounded'),
      ('mux','Vdd v 0','Vx v 0 1\nVdd v 0','duplicate voltage'),
      ('mux','Vs s','VDD s','duplicate element'),
      ('mux','4p 4p','0 4p','invalid PULSE'),
      ('mux','95p 200p','95p 30p','invalid PULSE'),
      ('mux','95p 200p','95p','seven arguments'),
      ('mux','1.6u','1.6um','suffix'),
      ('mux','X1 v s','X1 v','arity'),
      ('mux','X1 v s sb y v tg','X1 v s sb y v wrong','unknown subcircuit'),
      ('mux','.ends tg','.ends foo','mismatched'),
      ('mux','.ends tg','Xself d a b y h tg\n.ends tg','recursive'),
      ('mux','0 n w','0 bsim w','unknown model'),
      ('mux','w=800n','w=800n w=1u','duplicate assignment'),
      ('mux','l=100n','l=0','positive W'),
      ('mux','l=100n','mult=4','geometry'),
      ('mux','.end\n','.include unknown\n.end\n','invalid identifier'),
      ('mux','.end\n','.end\nRbad y 0 10\n','after .end'),
      ('mux','.end\n','','missing .end'),
      ('level','4p .75','0 .75','PWL must start'),
      ('level','{wn}','{bad}','parameter'),
      ('level','wn=3u','wn=3u wn=2u','duplicate assignment'),
      ('follower','10k','0','nonpositive'),
      ('sram','v v p','v qb p','DC bulk')]:
        refuse(case,'net '+old.strip()+' -> '+new.strip().replace('\n',' '),why,net=(old,new))
    for old,new,why in [
        ('"step": 1','"step": 0','zero step'),
        ('[6, 90]','[6, 6]','phase end'),
        ('[6, 90]','[6, 64]','outside phases'),
        ('[6, 90]','["inf", 90]','infinite phase'),
        ('[0, 70]','[70, 0]','reversed'),
        ('"window": 10','"window": -1','disturbance'),
        ('"budget"','"budget_ignored"','claim field'),
        ('"cy"','"typo"','capacitor'),
        ('"above"','"equal"','predicate'),
        ('"above", "y"','"above", "v"','probe'),
        ('"vdd"','"vs"','range needs DC'),
        ('"*":','"absent":','unknown mismatch')]:
        refuse('mux','claim '+new,why,spec=(old,new))
    # Texts that ngspice reads differently, junctions, and units of the claim file.
    for old,new,why in [
        ('Cy y 0 5f','* spare\fCy2 y 0 5f\nCy y 0 5f','control character'),
        ('Cy y 0 5f','* spare\rCy2 y 0 5f\nCy y 0 5f','control character'),
        ('Cy y 0 5f','* spare\x1eCy2 y 0 5f\nCy y 0 5f','control character'),
        ('Cy y 0 5f','*# alter cy = 1f\nCy y 0 5f','ngspice would execute'),
        ('Cy y 0 5f','Cy y gnd 5f','gnd is ground'),
        ('Cy y 0 5f','.param 5f=9f\nCy y 0 {5f}','start with a letter'),
        ('Cy y 0 5f','.param temper=5f\nCy y 0 {temper}','live variable'),
        ('Cy y 0 5f','.param time=5f\nCy y 0 {time}','live variable'),
        ('Cy y 0 5f','.param hertz=5f\nCy y 0 {hertz}','live variable'),
        ('Mn z y 0 0 n','Mn z y 0 v n','bulk junction'),
        ('Mp z y v v p','Mp z y v 0 p','bulk junction')]:
        refuse('mux','net '+repr(new)[1:-1],why,net=(old,new),rebind=True)
    refuse('mux','loads given in farads','over 1000 times off',spec=('"cy": [4.5, 5.5]','"cy": [4.5e-15, 5.5e-15]'),rebind=True)
    refuse('mux','budget given in coulombs','tenth of an electron',spec=('"y": 0.02','"y": 2e-17'),rebind=True)
    require(count>=83,'too few corruptions')
    print('All',count,'rejected with expected diagnostic')

if __name__=='__main__':
    with TemporaryDirectory(dir='.') as root: corruptions(Path(root))
