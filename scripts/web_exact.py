from pathlib import Path
from collections import defaultdict
import csv,json,re,base64,zipfile
from statistics import mean,median
def read(file):return Path(file).read_text(encoding='utf-8')
def save(file,t):Path(file).write_text(t,encoding='utf-8')
def csvdata(name):return list(csv.DictReader(open('results/exact/'+name+'.csv')))
data=csvdata("comparison")
proofs=csvdata("proof")
hi=csvdata("summary")
files=Path('results/exact')
rank={s['algorithm']:s for s in hi if s['n']==s['p']=='all'}
groups=defaultdict(dict)
for r in data:
    groups[r['graph_id']][r['algorithm']]=r
codes=['G','WP','DS','G_CCE','WP_CCE','DS_CCE']
stats=Path('results/stats.js')
old=json.loads(stats.read_text(encoding='utf8').strip().split('=',1)[1].strip(';'))
graphs=old['graphs']
assert len(graphs)==600
for key,record in graphs.items():
    row=groups[key]
    record[3]=int(row['G']['chi'])
    for i,method in enumerate(codes):
        assert record[4+i][0]==int(row[method]['slots'])
        record[4+i][1]=float(row[method]['cpu_us'])
for s in old['summary']:
    key=s['algorithm']
    batch=[v[key] for k,v in groups.items() if graphs[k][:2]==[s['n'],s['p']]]
    assert len(batch)==50
    s['mean_cpu_us']=mean(float(x['cpu_us']) for x in batch)
    s['median_cpu_us']=median(float(x['cpu_us']) for x in batch)
    s['mean_gap']=mean(int(x['gap']) for x in batch)
    s['optimal']=mean(int(x['hit']) for x in batch)
    for col in ['mean_post_us','mean_cce_us']:
        s.pop(col,None)
save('results/exact/matched.js','window.experiment='+json.dumps(old,separators=(',',':'))+';\n')
html=read('index.html')
# Emit one portable page with inline data, controls and offline CSV downloads.
def script(m):
    return '<script>\n'+read(m[1]).replace('</script>',r'<\/script>')+'\n</script>'
def css(m):return '<style>'+read(m[1])+'</style>'
def embed(m):
    p=Path(m[1])
    return 'download="'+p.name+'" href="data:text/csv;base64,'+base64.b64encode(p.read_bytes()).decode()+'"'
text=re.sub(r'<script src="([^"]+)"></script>',script,html)
text=re.sub(r'<link rel="stylesheet" href="([^"]+)">',css,text)
text=re.sub(r'href="(results/[^"]+\.csv)" download',embed,text)
assert 'script src=' not in text and 'href="results/' not in text
save('report/考试排程_600图精确回溯动画.html',text)
