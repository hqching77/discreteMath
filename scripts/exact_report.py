"""Readable result table, a 600-row paired CSV, and audit-readable method notes."""
import csv, json
from pathlib import Path
from statistics import mean,median
from collections import Counter,defaultdict
D=Path('results/exact')
def read(name):
    with open(D/(name+'.csv'),encoding='utf8') as f:return list(csv.DictReader(f))
def save(name,txt):Path(name).write_text(txt,encoding='utf8')
alg=['G','WP','DS','G_CCE','WP_CCE','DS_CCE','BT_fixed','BT_dynamic']
labels=['Greedy','Welsh–Powell','DSATUR','Greedy + CCE','WP + CCE','DSATUR + CCE','固定顺序回溯','动态回溯']
rows=read('comparison')
states=read('search_log')
solutions=read('proof')
methods=read('summary')
def stats(a,n='all',p='all'):
    return next(x for x in methods if x['algorithm']==a and x['n']==str(n) and x['p']==str(p))
mapping=defaultdict(dict)
for row in rows:mapping[row['graph_id']][row['algorithm']]=row
paired=[]
for gid,r in sorted(mapping.items()):
    row={'图编号':gid,'课程数':r['G']['n'],'冲突概率':r['G']['p'],'最少时段':r['G']['chi']}
    for a,s in zip(alg,labels):
        x=r[a]
        row.update({s+'时段':x['slots'],s+'命中':int(x['hit']),s+'多排':x['gap'],s+'单图CPU微秒':x['cpu_us']})
        if a.startswith('BT_'):
            row[s+'已证明']=x['completed']
            row[s+'首次墙钟微秒']=x['first_wall_us']
            row[s+'撤销次数']=x['backtracks']
    paired.append(row)
with (D/'逐图对照.csv').open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.DictWriter(f,fieldnames=list(paired[0]))
    w.writeheader()
    w.writerows(paired)
def statrow(i):
    r=stats(alg[i])
    return f"|{labels[i]}|{r['hits']}/600|{float(r['hit_rate']):.2%}|{float(r['mean_gap']):.3f}|{float(r['mean_cpu_us']):,.3f}|{float(r['median_cpu_us']):,.3f}|{r['solved']}/600|"

shared=[g for g,r in mapping.items() if int(r['BT_fixed']['completed'])]
assert len(shared)==480
walls=[sum(float(r['single_wall_us']) for r in states if r['algorithm']==a)/1e6 for a in alg[-2:]]
means=[mean(float(mapping[g][a]['cpu_us']) for g in shared) for a in alg[-2:]]
for id,r in mapping.items():
    assert int(r['BT_dynamic']['completed'])==1 and int(r['BT_dynamic']['hit'])==1
    for i in range(3):
        assert int(r[alg[i]]['slots'])>=int(r[alg[i+3]]['slots'])
assert len(paired)==600 and len(rows)==4800
for i in range(3):
    before,after=alg[i],alg[i+3]
    saved=[int(v[before]['slots'])-int(v[after]['slots']) for v in mapping.values()]
    print(before,'improved',sum(x>0 for x in saved),'saved',sum(saved),'additional hits',int(stats(after)['hits'])-int(stats(before)['hits']))
bounds=sum(r['clique']==r['initial_upper'] for r in solutions)
events=sum(int(r['backtracks']) for r in solutions)
headline=f'''# 600 张考试冲突图的最优性与时间对照

**600 张图全部确定了最少时段数。** 所有解均逐边检查。已给出具体最优排法，另附两种回溯的起点、每个 k 的成败、用时和撤销量。

## 怎样看正确率

只检查是否撞考，六种快速法 3,600 份排程都合格。为区分质量，本文将“最优命中”定义为合法排程的时段数恰好等于精确值。某图从五场降到四场、最优为三场，属于有改善但尚未命中。表中的平均多排包括已经命中的图。

|方法|命中|命中率|平均多排|平均 CPU μs|中位 CPU μs|完成数|
|---|---:|---:|---:|---:|---:|---:|
{chr(10).join(statrow(i) for i in range(8))}

动态回溯给出基准。固定顺序版遇到单图首次试排超过约 1 秒即退出，保留初排上界和已经完成的下界。它独立证出 480 张，另 120 张中有 1 张手上的排程恰好最优，所以命中 481 张。固定版的均值和中位数只含完成的 480 张，超时用时逐图保存在 single_wall_us。表中“完成”对前六行指生成排程，对后两行指证明最优。

## 小图的结论为何不能直接搬到大图

|方法|10 门 / 200|30 门 / 200|60 门 / 200|
|---|---:|---:|---:|
{chr(10).join('|'+labels[i]+'|'+'|'.join(stats(a,n)['hits'] for n in (10,30,60))+'|' for i,a in enumerate(alg))}

在 DSATUR 初排后进行 CCE 让 28 张图各少用一场，新增最优 6 张，另 22 张仍多用了时段。DSATUR 加 CCE 的命中率从 10 门课的 100% 降到 60 门课的 22%，全样本为 62.67%。这些数字只描述给定随机图集合。

## 两种回溯逐图对比

两种实现都先用 DSATUR 加 CCE 获得上界，计时包含这一步。固定顺序版先按度数降序固定队列，由贪心构团得到下界。动态版搜索最大团、给团内课程预先分配不同场次，并动态挑选被排除时段最多的课。某门课无处可去时立刻撤销。两种搜索都只试一个尚未使用过的场次标签。递归中的 DSATUR 可以撤销决定，单独计时的初排 DSATUR 没有这一步。

- 同时完成的 {len(shared)} 张图上，固定顺序和动态版平均 CPU 时间分别为 {means[0]/1000:.3f} 毫秒、{means[1]:.3f} 微秒。两者的下界、预着色、选点、剪枝和数据结构都有差异，不能把差距全归于某一项。
- 两版逐图首次运行的墙钟时长分别合计 {walls[0]:.3f} 秒和 {walls[1]:.3f} 秒。固定版包含 120 张超时图的等待。六种快速法和两种回溯的整轮校准及重复测量共约 524 秒。
- 动态版有 {bounds} 张图的上下界在递归前相遇，其余 {600-bounds} 张需要递归。逐图汇总共撤销 {events:,} 次。一次撤销是收回一门已试排课程。发现下一门课无处可去时会直接撤销，因此撤销次数可能超过递归调用数。
- 三十门课样本 n030_p070_r001 的动态版从 9 到 11 场出发，先排除 9 场，再找到 10 场的合法安排。固定版从 7 场起试，依次排除 7、8、9 场，最后找到 10 场。
- n060_p070_r006 是动态版最慢的图。尝试 11 至 15 场均告失败，16 场成功。全部实验图都通过最大团见证、排程合法性和逐 k 记录核对。五个顶点的 1,024 张图还用固定顺序搜索核对。所有小图的历史精确值均与本轮一致。

## 原始记录

[按图并排的结果](../results/exact/逐图对照.csv) · [分组统计](../results/exact/summary.csv) · [每张图的排程](../results/exact/proof.csv) · [两种回溯的证明进度](../results/exact/search_log.csv) · [逐次试 k](../results/exact/rounds.csv) · [动态搜索完整日志](../results/exact/all_moves.zip)

图文件由同一组随机种子生成，顶点编号为 0 到 n−1。proof.csv 的 schedule 按课程编号给出从 0 开始的时段编号。网页展示时加一。chi 为最少时段。动态算法的 100% 表示已完成认证的覆盖范围。
'''
save('report/精确求解与时间对照.md',headline)
print(bounds,events,means,walls)
