"""Serial evidence replay. Default requires Python and NumPy. Add --full for Lean and ngspice."""
import hashlib, os, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path
from net import Circuit, require
from emit import CASES, EXTRA, inputs, write
from solve import run
from check import check, load

def guard():
    if sys.platform=='darwin':
        line=subprocess.check_output(['df','-m','.'],text=True).splitlines()[-1]
        free=int(line.split()[3])
    else:
        free=shutil.disk_usage('.').free//1048576
    if free<200: raise SystemExit('STOP: less than 200 MiB free')
    print('disk',free,'MiB free',flush=True)

def same(a,b):
    require(Path(a).read_bytes()==Path(b).read_bytes(),f'replay mismatch {a} {b}')

def lean(tmp):
    lib=os.environ.get('MATHLIB')
    env=os.environ.copy()
    libs=[str(tmp)]
    if lib:
        ml=Path(lib).resolve()/'.lake'
        libs.append(str(ml/'build/lib/lean'))
        libs.extend(str(d) for d in (ml/'packages').glob('*/.lake/build/lib/lean'))
    if 'LEAN_PATH' in env: libs.append(env['LEAN_PATH'])
    env.update(LEAN_PATH=os.pathsep.join(libs), TMPDIR=str(tmp))
    for name in ('Rows','Drive','Core','Ledger','Apply'):
        guard()
        print('Lean',name,flush=True)
        src=Path('proof',name+'.lean')
        require(not re.search(r'\b(sorry|admit|axiom|native_decide)\b',src.read_text()),'proof gap')
        subprocess.run(['lean','-j1','-o',str(tmp/(name+'.olean')),src.name],
                       cwd='proof',env=env,check=True)
    # A false row must fail kernel reduction.
    (tmp/'Broken.lean').write_text('import Rows\nopen AnyCell\n'
        'example : Row.ok ⟨5,1,10,5⟩ = true := by decide +kernel\n')
    bad=subprocess.run(['lean','-j1','Broken.lean'],cwd=tmp,env=env,text=True,capture_output=True)
    require(bad.returncode and 'false' in (bad.stdout+bad.stderr).lower(),'invalid Lean row control')
    print('False Lean row refused.')

def spice(tmp,name):
    c=Circuit(*inputs(name))
    cert=load(tmp/(name+'.json'))
    check(c,cert)
    out=subprocess.run(['ngspice','-n','-b',name+'.cir'],cwd=tmp,text=True,
                       capture_output=True,check=True).stdout
    def measure(label):
        m=re.search('^'+label+r'\s*=\s*([-+.0-9eE]+)',out,re.M)
        require(m,'missing ngspice measurement '+label)
        return float(m[1])
    violation=measure('violation')
    require(violation>0,'simulator did not replay violation')
    t=float(cert['time'])
    states=[measure('state'+str(j)) for j in range(len(c.nodes))]
    for j,x in enumerate(states):
        b=cert['levels'][-1]
        require(-b[2*j+1]/10**6-1e-6<=x<=b[2*j]/10**6+1e-6,'simulator mismatch')
    # Compare measured state with interpolation in the saved simulator trace.
    import csv
    with open('evidence/'+name+'.csv') as f:
        rows=csv.reader(f)
        require(next(rows)==['time_s']+[n+'_V' for n in c.nodes],'probe names')
        prev=None
        for line in rows:
            row=list(map(float,line))
            if row[0]*1e12>=t:
                require(prev and row[0]>prev[0],'trace bracket')
                z=(t*1e-12-prev[0])/(row[0]-prev[0])
                for x,a,b in zip(states,prev[1:],row[1:]):
                    require(abs(a+z*(b-a)-x)<1e-5,'trace interpolation mismatch')
                break
            prev=row
        else: raise ValueError('truncated trace')
    print('ngspice',name,t,'ps',dict(zip(c.nodes,states)),'violation',violation,'V')

def replay(tmp,full):
    guard()
    for line in Path('first.sha256').read_text().splitlines():
        digest,path=line.split()
        require(hashlib.sha256(Path(path.split('public/')[1]).read_bytes()).hexdigest()==digest,
                'frozen input changed '+path)
    py=[sys.executable,'-B']
    grid=subprocess.check_output(py+['models/simulate.py'])
    require(grid==Path('models/dc.txt').read_bytes(),'simulated table mismatch')
    jobs=[]
    for name in CASES+EXTRA:
        sp,claim=inputs(name)
        proof=tmp/(name+'.json')
        print(name,end=' ',flush=True)
        verdict=run(sp,claim,proof)
        require(verdict in ('PROVED','REFUTED'),'missing verdict')
        same(proof,Path('evidence',proof.name))
        jobs.append((sp,claim,proof))
        if verdict=='REFUTED':
            deck=proof.with_suffix('.cir')
            same(deck,Path('evidence',deck.name))
            if full: spice(tmp,name)
    with (tmp/'Ledger.lean').open('w') as out: write(out,jobs)
    same(tmp/'Ledger.lean','proof/Ledger.lean')
    guard()
    subprocess.run(py+['sanity.py'],check=True)
    tests=subprocess.check_output(py+['-O','refusals.py'])
    require(tests==Path('evidence/refusals.txt').read_bytes(),'changed refusal diagnostics')
    print(tests.decode().splitlines()[-1],flush=True)
    if full: lean(tmp)
    for name in ('nand','victim','amp'):
        sp,claim,proof=Path('extra',name+'.sp'),Path('extra',name+'.json'),tmp/(name+'.json')
        print(name,end=' ',flush=True)
        require(run(sp,claim,proof)=='PROVED','textbook circuit')
        jobs.append((sp,claim,proof))
    print('second simulator, own deck reader, corners first, every certificate face',flush=True)
    for job in jobs: subprocess.run(py+['second.py',*map(str,job),'1000'],check=True)
    for freq in (4,8):
        guard()
        subprocess.run(py+['compare.py',str(freq)],check=True)
    if sys.platform=='darwin':
        import resource
        print('peak child RSS',resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,'bytes')

if __name__=='__main__':
    require(sys.argv[1:] in ([],['--full']),'usage: replay.py [--full]')
    import importlib.util
    if importlib.util.find_spec('numpy') is None: raise SystemExit('STOP: this Python has no NumPy: '+sys.executable)
    if '--full' in sys.argv:
        for tool in ('lean','ngspice'):
            if shutil.which(tool) is None: raise SystemExit('STOP: '+tool+' is not on PATH')
    start=time.monotonic()
    os.chdir(Path(__file__).resolve().parent)
    if hasattr(os,'getpriority'): print('nice',os.getpriority(os.PRIO_PROCESS,0),flush=True)
    with tempfile.TemporaryDirectory(prefix='scratch-',dir='.') as d:
        replay(Path(d).resolve(),'--full' in sys.argv)
    print('PASS', 'with Lean and ngspice' if '--full' in sys.argv else 'Python only',
          '%.2f s'%(time.monotonic()-start))
