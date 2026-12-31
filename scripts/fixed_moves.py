"""Replay the fixed solver by node budget so that a timed-out search ends at the recorded node."""
import csv,sys
from pathlib import Path
def events(key):
    with open('results/exact/rounds.csv') as f:
        trials=[row for row in csv.DictReader(f) if row['graph_id']==key and row['algorithm']=='BT_fixed']
    with open('results/exact/search_log.csv') as f:
        log=next(row for row in csv.DictReader(f) if row['graph_id']==key and row['algorithm']=='BT_fixed')
    with open(Path('data/graphs')/(key+'.txt')) as f:
        n,m=map(int,next(f).split())
        adj=[set() for _ in range(n)]
        for line in f:
            u,v=map(int,line.split())
            adj[u].add(v)
            adj[v].add(u)
    order=sorted(range(n),key=lambda v:(-len(adj[v]),v))
    if not trials:
        assert log['first_lb']==log['first_ub']
        yield [0,log['chi'],'bounds_equal','','']
    number=0
    for r in trials:
        k=int(r['k'])
        nodes=backs=0
        timed=False
        chosen=[-1]*n
        def dfs(i,used):
            nonlocal number,nodes,backs,timed
            nodes+=1
            if i==n:return True
            if r['result']=='timeout' and nodes==int(r['nodes']):
                timed=True
                return False
            v=order[i]
            taken={chosen[u] for u in adj[v]}
            for x in range(min(k,used+1)):
                if x in taken:continue
                chosen[v]=x
                number+=1
                yield [number,k,'place',v,x+1]
                if (yield from dfs(i+1,max(used,x+1))):return True
                chosen[v]=-1
                number+=1
                yield [number,k,'undo',v,x+1]
                backs+=1
                if timed:return False
            return False
        success=yield from dfs(0,0)
        assert success==(r['result']=='yes') and timed==(r['result']=='timeout')
        assert nodes==int(r['nodes']) and backs==int(r['backtracks'])
        yield [number,k,r['result'],'','']
if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('Use python scripts/fixed_moves.py n030_p070_r001 > fixed.csv')
    w=csv.writer(sys.stdout,lineterminator='\n')
    w.writerow(['step','k','event','vertex','slot'])
    w.writerows(events(sys.argv[1]))
