"""Archive an unabridged dynamic search and stream any graph's operations to stdout."""
import csv,sys,json,zipfile
from pathlib import Path
dest=Path('results/exact')
archive=dest/'all_moves.zip'
def load(file):
    with open(file,encoding='utf8') as f:return list(csv.DictReader(f))

def pack():
    proofs={r['graph_id']:r for r in load(dest/'proof.csv')}
    attempts={}
    for t in load(dest/'attempts.csv'):
        attempts.setdefault(t['graph_id'],[]).append(t)
    previews={}
    with open('build/actions.bin','rb') as stream, zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for row in load('build/offsets.csv'):
            key=row['graph_id']
            p=proofs[key]
            assert stream.tell()==int(row['start'])
            b=stream.read(int(row['length']))
            assert len(b)==int(row['length'])
            assert b[1::2].count(255)==int(row['undo'])==int(p['backtracks'])
            start=0
            scans=[]
            for t in attempts.get(key,[]):
                k=int(t['k'])
                assert b[start:start+2]==bytes([255,k])
                moves=2*int(t['backtracks'])+(int(p['n'])-int(p['clique']) if t['result']=='yes' else 0)
                start+=2
                end=start+2*moves
                scans.append([list(b[start:min(start+400,end)]),moves])
                start=end
            assert start==len(b)
            previews[key]=scans
            z.writestr(key+'.bin',b)
        assert not stream.read(1)
        assert len(previews)==600
        z.write(dest/'proof.csv','proof.csv')
        z.write(dest/'attempts.csv','attempts.csv')
        z.write('scripts/moves.py','moves.py')
        z.writestr('README.txt','python moves.py n030_p070_r001 > events.csv\nTwo bytes per event (v,t); 255,k starts a k test with the clique in proof.csv assigned slots 0..L-1. v,255 undoes v. v,t places v in slot t. Empty file = bounds equal. All ids and encoded slots are zero-based. CSV output numbers slots from 1. No timeout from the pilot run.\n')
    (dest/'preview.js').write_text('window.searchFrames='+json.dumps(previews,separators=(',',':'))+';\n')
    print('Event archive:',archive.stat().st_size,'bytes')

def export(key):
    with zipfile.ZipFile(archive if archive.is_file() else 'all_moves.zip') as z:
        p=next(x for x in csv.DictReader(z.read('proof.csv').decode().splitlines()) if x['graph_id']==key)
        events=z.read(key+'.bin')
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow(['step','k','event','vertex','slot'])
    if not events:
        out.writerow([0,p['chi'],'bounds_equal','',''])
        return
    used={}
    k=0
    number=0
    for v,x in zip(events[::2],events[1::2]):
        if v==255:
            k=x
            used={int(v):i for i,v in enumerate(p['clique_vertices'].split())}
            for u,t in used.items():out.writerow([number,k,'fixed',u,t+1])
        else:
            number+=1
            if x==255:out.writerow([number,k,'undo',v,used.pop(v)+1])
            else:
                used[v]=x
                out.writerow([number,k,'place',v,x+1])
if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('Use --pack or a graph id')
    if sys.argv[1]=='--pack':pack()
    else:export(sys.argv[1])
