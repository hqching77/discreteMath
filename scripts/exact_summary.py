"""Match each solution to a certified optimum and aggregate same-machine timings."""
import csv, json
from pathlib import Path
from collections import defaultdict, Counter
from statistics import mean, median
from math import ceil

root = Path("results")
folder = root/"exact"
def read(file):
    with file.open(encoding='utf8') as f:
        return list(csv.DictReader(f))
def dump(file,data):
    with file.open("w",newline="",encoding="utf8") as f:
        w=csv.DictWriter(f,fieldnames=data[0].keys())
        w.writeheader()
        w.writerows(data)
def require(ok,msg):
    if not ok:
        raise ValueError(msg)

proofs={r["graph_id"]:r for r in read(folder/"proof.csv")}
raw=read(root/"raw_results.csv")
initial={(r['graph_id'],r['algorithm']):r for r in raw}
assert len(initial)==3600 and len(proofs)==600
methods=['G','WP','DS','G_CCE','WP_CCE','DS_CCE','BT_dynamic','BT_fixed']
timed=read(folder/"timing.csv")
attempts=read(folder/"rounds.csv")
records={(r["graph_id"],r["algorithm"]):r for r in timed}
assert len(records)==len(timed)==4800
if (folder/"retry.csv").exists():
    retries=read(folder/"retry.csv")
    for r in retries:
        key=r["graph_id"],r["algorithm"]
        assert key[1]=='BT_dynamic' and records[key]["solved"]=='0'
        assert r['solved']=='1'
        records[key]=r
    attempts=[a for a in attempts if not any(a["graph_id"]==x["graph_id"] and a["algorithm"]==x["algorithm"] for x in retries)]
    attempts+=read(folder/"retry_rounds.csv")

runs=defaultdict(list)
for r in attempts:
    runs[r['graph_id'],r['algorithm']].append([int(r['k']),r['result'],int(r['nodes']),int(r['backtracks'])])
data={}
pairs=[]
proof_log=[]
for graph,p in sorted(proofs.items()):
    n=int(p['n'])
    chi=int(p['chi'])
    assert chi==int(p['lower'])==int(p['upper'])
    lines=(Path('data/graphs')/(graph+'.txt')).read_text().splitlines()
    edges={tuple(map(int,l.split())) for l in lines[1:]}
    schedule=list(map(int,p['schedule'].split()))
    clique=list(map(int,p['clique_vertices'].split()))
    assert len(schedule)==n and set(schedule)==set(range(chi))
    assert all(schedule[u]!=schedule[v] for u,v in edges)
    assert len(clique)==int(p['clique']) and len(set(clique))==len(clique)
    assert all((u,v) in edges for u in clique for v in clique if u<v)
    g=dict(chi=chi,clique=clique,plan=schedule,slots=[],time=[],runs={})
    for i,algo in enumerate(methods):
        key=graph,algo
        r=records[key]
        slots=int(r['slots'])
        solved=r['solved']!='0'
        gap=slots-chi
        assert gap>=0
        duration=float(r['median_cpu_us']) if solved else None
        if solved:assert duration>0 and int(r['batches'])==5
        if i<6:
            h=initial[key]
            assert h['valid']=='true' and int(h['colors'])==slots
            assert not h['exact_chi'] or int(h['exact_chi'])==chi
            assert int(h['clique_lb'])<=chi
        else:
            tests=runs[key]
            lb=int(r['lower']); ub=int(r['upper'])
            assert lb<=chi<=ub and (not solved or lb==ub==chi)
            if i==6:
                require(solved and slots==chi,graph)
                assert int(r['nodes'])==int(p['nodes']) and int(r['backtracks'])==int(p['backtracks'])
            if i==7:assert int(r['first_upper'])==int(p['initial_upper'])
            k0=tests[0][0] if tests else lb
            for j,(k,result,nodes,undo) in enumerate(tests):
                assert k==k0+j and (result=='timeout' or (result=='yes')==(k>=chi))
                assert j==len(tests)-1 or result=='no'
            assert sum(t[2] for t in tests)==int(r['nodes'])
            assert sum(t[3] for t in tests)==int(r['backtracks'])
            assert len([t for t in tests if t[1]=='no'])==lb-k0
            g['runs'][algo]=[k0,int(r['first_upper']),tests,float(r['first_wall_us'])]
            proof_log.append(dict(graph_id=graph,algorithm=algo,first_lb=k0,first_ub=r['first_upper'],
                last_lb=lb,last_ub=ub,certified=solved,chi=chi,nodes=r['nodes'],backtracks=r['backtracks'],
                single_wall_us=r['first_wall_us'],median_cpu_us=r['median_cpu_us'],
                steps=' '.join(str(t[0])+':'+t[1] for t in tests) or 'bounds_equal'))
        g['slots'].append(slots)
        g['time'].append(duration)
        pairs.append(dict(graph_id=graph,n=n,p=initial[graph,'G']['p'],algorithm=algo,chi=chi,
            slots=slots,gap=gap,hit=int(gap==0),completed=int(solved),cpu_us=duration if solved else '',
            first_wall_us=r['first_wall_us'],nodes=r['nodes'],backtracks=r['backtracks']))
    data[graph]=g
dump(folder/'comparison.csv',pairs)
dump(folder/'search_log.csv',proof_log)
summary=[]
for n in (0,10,30,60):
    for p in (0,.1,.3,.5,.7):
        for a in methods:
            group=[r for r in pairs if r['algorithm']==a and (not n or r['n']==n) and (not p or float(r['p'])==p)]
            times=[r["cpu_us"] for r in group if r['completed']]
            assert times or a=='BT_fixed'
            times.sort()
            summary.append(dict(n=n or 'all',p=p or 'all',algorithm=a,graphs=len(group),solved=len(times),
                hits=sum(r["hit"] for r in group),hit_rate=mean(r["hit"] for r in group),
                mean_gap=mean(r['gap'] for r in group),max_gap=max(r['gap'] for r in group),
                mean_cpu_us=mean(times) if times else '',median_cpu_us=median(times) if times else '',
                p95_cpu_us=times[ceil(.95*len(times))-1] if times else '',
                max_cpu_us=times[-1] if times else '',total_cpu_us=sum(times),
                first_wall_sum_us=sum(float(r['first_wall_us']) for r in group) if a.startswith('BT') else ''))
dump(folder/'summary.csv',summary)
(folder/'details.js').write_text('window.proofs='+json.dumps(data,separators=(',',':'))+';\n',encoding='utf8')
print('Validation passed:',len(data),'graphs,',len(pairs),'paired results,',len(proof_log),'solver outcomes')
for r in summary:
    if r['p']=='all' and (r['n']=='all' or r['algorithm'].startswith('BT')):
        print(r['n'],r['algorithm'],r['solved'],r['hits'],*[round(r[k],3) for k in ['mean_gap','mean_cpu_us','median_cpu_us','p95_cpu_us','max_cpu_us']])
