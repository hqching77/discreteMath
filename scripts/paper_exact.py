from pathlib import Path
import csv,re
from statistics import mean,median
def read(p):
    return Path(p).read_text(encoding='utf8')
def rows_of(p):
    return list(csv.DictReader(Path('results/exact/'+p+'.csv').open(encoding='utf8')))
def pages(src):
    return src.split('nextpage(')
exec(read('build/finish.py').rsplit('d.save(',1)[0])
summary=rows_of('summary')
def lookup(method,n='all',p='all'):
    return next(a for a in summary if a['algorithm']==method and a['n']==str(n) and a['p']==str(p))
pairs=rows_of('comparison')
logs=rows_of('search_log')
proofs=rows_of('proof')
names=['Greedy','WP','DSATUR','G + CCE','WP + CCE','DS + CCE','动态回溯','固定回溯']
codes=['G','WP','DS','G_CCE','WP_CCE','DS_CCE','BT_dynamic','BT_fixed']
allrows=list(map(lookup,codes))
clock=lambda i:float(allrows[i]['mean_cpu_us'])
hits=lambda i:int(allrows[i]['hits'])
ready=int(allrows[7]['solved'])
# Update prior paragraphs but retain the diagrams and editable styles.
def replace(p,t):
    p.runs[0].text=t
    for run in p.runs[1:]:run.text=''
def cut(p):
    p._p.getparent().remove(p._p)
for p in list(d.paragraphs):
    t=p.text
    if t.startswith('两门课程只要'):
        replace(p,'为比较考试排程的质量与计算成本，本文对 600 张模拟冲突图逐一求出最少时段数，并据此评价三种着色顺序及其颜色类消除（CCE）版本。六种快速排法均满足全部冲突约束，其中 DSATUR 加 CCE 在 376 张图上达到最优（62.67%），平均多用 0.537 个时段。加入 CCE 后，DSATUR 在 28 张图上省下时段，其中仅 6 张由次优变为最优。动态回溯完成了全部最优性证明，单图 CPU 时间中位数为 9.28 微秒，最慢一张约需 1.16 秒。本文给出局部消除不能保证最优的反例，并以配对实验区分排程改善、达到最优和证明最优三种结果。')
    elif t.startswith('颜色类消除的效果'):
        replace(p,'基于六百张冲突图的最优命中率与计算成本比较')
    elif t.startswith('本文考察三个问题'):
        replace(p,'本文考察三个问题。第一，哪一种初排更常直接达到最少时段？第二，后处理能把多少份次优排程改成最优排程，代价有多大？第三，两种回溯策略在同一张图上需要多久才能排除更少时段的可能性？')
    elif t.startswith('样本') or t.startswith('取样本'):
        if 'n010_p030_r014' in t:replace(p,t.replace('D、G、F','D、G、F'))
    elif t.startswith('对每张图按度降序'):
        replace(p,'第一阶段仅对十门课的图求精确色数。为避免遗漏困难样本，本轮对相同的 600 张图全部求解。所有方法逐边验证排程，统计最优命中率，即 k = χ(G) 的图数除以样本数。另记差距 k − χ(G)，即这份排程还多用了多少个时段。')
    elif t.startswith('回溯按度降序'):
        replace(p,'动态回溯先构造最大团，以团大小为下界，以 DSATUR 加 CCE 的排程为上界。上下界不等时逐个试排，首次可行或上下界相遇即可确定最少时段数。附加测试枚举五个顶点的 1 024 张图与固定顺序搜索核对，并重跑全部 600 张实验图。')
    elif t.startswith('每项先预热'):
        replace(p,'本轮在同一容器内顺序重测八种配置。进程 CPU 时间包括初始排程、求界与搜索，排除输入输出、校验和轨迹记录。每种配置预热后将重复次数倍增至校准批达到 5 毫秒，取五批单次均值的中位数作为该图耗时，再跨图求均值或中位数。固定顺序回溯首次试跑限时约 1 秒，超时保留上界，计入命中率分母，另列未完成证明数。')
    elif t.startswith('本实现使用'):
        replace(p,'三种初排用邻接矩阵，时间均为 O(n²)。WP 的排序用 O(n log n)，DS 增量更新饱和度。图外空间分别为 O(n)、O(n)、O(n²)。CCE 每轮扫全图，最坏时间 O(n³)，额外空间 O(n)。逐一试到上界 K 前，回溯搜索的保守上界是 O(n²Kⁿ)，求最大团另有 O(n²2ⁿ) 上界。这些是最坏情形的估计。')
    elif t.startswith('5.1'):
        replace(p,'5.1  排到最少时段的比例')
    elif t.startswith('表 1'):
        replace(p,'表 1　六种快速排法的命中率、差距及单图 CPU 时间')
    elif t.startswith('注') and '团认证' in t:
        replace(p,'注　命中指时段数等于精确最少值。平均差距包含已最优的图。所有配置均通过 600 张图的合法性检查。')
    elif t.startswith('Greedy 初排平均'):
        replace(p,'按编号初排最快，平均每张只用 %.3f 微秒，但在 600 张图中仅 157 张达到最优。Greedy 加入 CCE 后有 297 张图少用时段，真正新增的最优解只有 74 张。其余 223 张有所改善，仍有差距。'%(clock(0)))
    elif t.startswith('Greedy 在 297'):
        replace(p,'三种初排经 CCE 后累计节省 411、202 和 28 个时段。WP 由 253 张最优提高到 306 张。DS 初排已有 370 张最优，加入 CCE 后多命中 6 张，另有 22 张虽然各少用一场，仍多于最少场数。')
    elif t.startswith('5.2'):
        replace(p,'5.2  课程规模如何影响命中率')
    elif t.startswith('在 60 门课') and '0.7' in t:
        replace(p,'DS 加 CCE 在 10、30、60 门课上分别命中 200、132、44 张，各组分母均为 200。只看十门课会把总体命中率高估 37.33 个百分点。60 门课且冲突概率为 0.7 时，50 张图中仅 1 张达到最优。')
    elif t.startswith('标准图 n060') or t.startswith('DS 加入 CCE 后'):
        replace(p,'DS 的平均耗时由 %.3f 增至 %.3f 微秒，平均多花 %.3f 微秒。在 572 张时段数未变的图上，程序仍需检查是否能消除整类。若优先考虑最优命中率，六种快速配置中应首选 DS 加 CCE。'%(clock(2),clock(5),clock(5)-clock(2)))
    elif t.startswith('6.1'):
        replace(p,'6.1  不同规模下的最优命中数')
    elif t.startswith('表 2'):
        replace(p,'表 2　每种规模各 200 张图的最优命中数')
    elif t.startswith('注') and '单图差距' in t:
        replace(p,'注　三组课程规模共享同一套概率设置。表内为 200 张图中恰好排到最优的张数。')
    elif t.startswith('DS 加 CCE 在小图'):
        replace(p,'30 门课的样本 n030_p030_r047 上，DS 初排用了六场，CCE 无法直接腾空任何一场。WP 排出五场，精确求解又排除了四场及以下的所有方案。这个样本说明，后处理停止、排程合法和时段最少是三个不同的判断。')
    elif t.startswith('7  计算'):
        boundary=p
    elif t.startswith('快速得到合法解'):
        replace(p,'验证合法排程只需核对冲突边。证明排程最优还需要排除更少时段的所有排法。即便 600 张图都能求出精确解，这个有限样本也无法给出任意规模的多项式时间保证。')
    elif t.startswith('在本文的随机图'):
        replace(p,'六种快速配置中，DSATUR 加 CCE 使用的平均时段最少，最优命中率为 62.67%。若允许在困难样本上投入更多时间，可继续使用精确回溯。课程规模增至 60 时，DSATUR 加 CCE 只在 22% 的图上命中最优，精确验证对评价这一差距尤为重要。')
def rewrite(t,rows):
    assert len(t.rows)==len(rows)
    for old,new in zip(t.rows,rows):
        assert len(old.cells)==len(new)
        for cell,value in zip(old.cells,new):cell.paragraphs[0].runs[0].text=str(value)
rewrite(d.tables[1],[['配置','平均时段','命中数','命中率','平均差距','均值 μs','中位 μs']]+[
    [names[i],f"{mean(int(v['chi']) for v in proofs)+float(r['mean_gap']):.3f}",r['hits'],f"{float(r['hit_rate']):.2%}",f"{float(r['mean_gap']):.3f}",f"{clock(i):.3f}",f"{float(r['median_cpu_us']):.3f}"] for i,r in enumerate(allrows[:6])])
rewrite(d.tables[2],[['排法','10 门初排','10 门消除后','30 门前 / 后','60 门前 / 后']]+[
    [names[i],lookup(codes[i],10)['hits'],lookup(codes[i+3],10)['hits']]+[lookup(codes[i],n)['hits']+' / '+lookup(codes[i+3],n)['hits'] for n in [30,60]] for i in range(3)])
before=len(d._element.body)
heading('7  两种回溯如何证明最优')
d.paragraphs[-1].paragraph_format.page_break_before=True
sub('7.1  从下界逐步试到上界')
para('两种回溯都先用 DSATUR 加 CCE 得到合法上界 K。固定版按冲突数从多到少选课，依次加入与已有成员均冲突的课程，得到一个团。动态版枚举候选团，若现有成员加剩余候选也无法超过已知最大团，就停止扩展这一支。两种回溯都从各自的团大小 L 出发，依次判断 L 到 K−1 场能否排完。')
para('固定版按预排顺序试场，撞考就改试下一场。动态版先让团内的课各占一场，再选被排除时段种类最多的课，平局按未排冲突数降序、编号升序。若一门课失去全部时段，就立即撤销上一步。团内的课总能通过重命名场次固定下来，未用过的场次也只需试一个新编号，因此这两项剪枝不会漏掉可行解。')
para('例如样本 n030_p070_r001 的初排有 11 场，最大团有 9 门课。动态回溯先试 9 场，访问 7 个搜索节点后排除全部可能。再试 10 场，访问 22 个节点后排完，因此最少恰为 10 场。所有样本中有 266 张上下界直接相等，另 334 张进入递归。')
sub('7.2  求解时间与超时')
cap('表 3　按规模比较两种回溯的证明完成数和 CPU 时间')
trows=[['课程数','固定完成','动态完成','固定均值 ms','动态均值 ms','动态中位 ms']]
for n in [10,30,60,'all']:
    fixed=lookup('BT_fixed',n)
    dyn=lookup('BT_dynamic',n)
    trows.append([n if n!='all' else '全部',fixed['solved'],dyn['solved']]+[f'{float(v)/1000:.6f}' for v in [fixed['mean_cpu_us'],dyn['mean_cpu_us'],dyn['median_cpu_us']]])
table(trows,[1.8,2.2,2.2,3.2,3.2,3.3],9.5)
note('注　固定版每图首次试排设约 1 秒上限。表中用时仅对已完成证明的图统计，超时的 120 张均为 60 门课。')
para('动态版全部完成，单图 CPU 时间中位数为 9.279 微秒，均值为 13.678 毫秒。最慢的 n060_p070_r006 经 5 199 016 次撤销，耗时约 1.16 秒。固定版完成 480 张，超时图中有一份排程事后核对达到最优，但它未能自行证明。')
para('两版都完成的 480 张图上，固定版平均耗时 28.194 毫秒，动态版为 56.379 微秒。固定版逐图首次运行累计约 133.75 秒，含超时等待。动态版全部 600 张首次运行累计约 8.22 秒。两者同时改变了求界、选点和剪枝规则，时间差反映这些改动的综合效果。')
for el in list(d._element.body)[before-1:-1]:
    boundary._p.addprevious(el)
for p in d.paragraphs:
    if p.text.startswith('7  计算'):replace(p,'8  计算复杂性与结论')
    if p.text.startswith('7.1  排程'):replace(p,'8.1  排程问题与 P 和 NP 的关系')
    if p.text.startswith('7.2  结论'):replace(p,'8.2  结论与研究局限')
    if p.paragraph_format.line_spacing in (Pt(19.5),Pt(20)):p.paragraph_format.line_spacing=Pt(19)
for t in d.tables:
    for r in t.rows:
        for cell in r.cells:
            f=cell.paragraphs[0].paragraph_format
            f.space_before=f.space_after=Pt(1.4)
d.save('report/大学考试排程优化研究_全600图验证版.docx')
