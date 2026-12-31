import csv
import json
import re
from collections import defaultdict
from pathlib import Path
from statistics import mean, median
from PIL import Image, ImageDraw, ImageFont

root = Path("results")
fig = root / "figures"
fig.mkdir(exist_ok=True)
Path("report").mkdir(exist_ok=True)
methods = ["G", "WP", "DS", "G_CCE", "WP_CCE", "DS_CCE"]
names = ["Greedy", "Welsh–Powell", "DSATUR", "G + CCE", "WP + CCE", "DS + CCE"]
sizes = [10, 30, 60]
probs = [.1, .3, .5, .7]


def read(name):
    with (root / name).open() as f:
        return list(csv.DictReader(f))


def write(name, records):
    with (root / name).open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=records[0].keys())
        writer.writeheader()
        writer.writerows(records)


def avg(rows, field):
    return mean(r[field] for r in rows)


graphs = defaultdict(dict)
groups = defaultdict(list)
raw = read("raw_results.csv")
assert len(raw) == 3600
for r in raw:
    for key in ("n", "m", "colors", "clique_lb", "seed", "reps_total", "batches", "target_us"):
        r[key] = int(r[key])
    for key in ("p", "cpu_initial_us", "cpu_post_us", "cpu_total_us"):
        r[key] = float(r[key])
    gid, a, n = r["graph_id"], r["algorithm"], r["n"]
    assert a not in graphs[gid] and a in methods and r["valid"] == "true"
    assert r["cpu_total_us"] > 0 and r["reps_total"] > 0
    assert (r["cpu_post_us"] > 0) == a.endswith("_CCE")
    k = r["colors"]
    assert 1 <= r["clique_lb"] <= k <= n
    if n == 10:
        chi = int(r["exact_chi"])
        assert r["clique_lb"] <= chi <= k
        r["gap"] = k - chi
    else:
        assert not r["exact_chi"]
    graphs[gid][a] = r
    groups[n, r["p"], a].append(r)
assert len(graphs) == 600
web = {}
for gid, sample in graphs.items():
    assert set(sample) == set(methods)
    assert len({tuple(r[key] for key in ("seed", "n", "p", "m", "exact_chi", "clique_lb")) for r in sample.values()}) == 1
    g = sample["G"]
    lines = (Path("data/graphs") / (gid + ".txt")).read_text().splitlines()
    assert lines[0] == f"{g['n']} {g['m']}" and len(set(lines[1:])) == g["m"]
    for a, r in sample.items():
        r["delta"] = sample[a.split("_")[0]]["colors"] - r["colors"]
        assert r["delta"] >= 0
    web[gid] = [g["n"], g["p"], g["clique_lb"], int(g["exact_chi"] or 0),
                *[[sample[a]["colors"], sample[a]["cpu_total_us"]] for a in methods]]
summary = []
for n in sizes:
    for p in probs:
        for a in methods:
            rows = groups[n, p, a]
            assert len(rows) == 50
            summary.append(dict(n=n, p=p, algorithm=a, mean_colors=avg(rows, "colors"),
                mean_cpu_us=avg(rows, "cpu_total_us"), median_cpu_us=median(r["cpu_total_us"] for r in rows),
                mean_post_us=avg(rows, "cpu_post_us"), mean_delta=avg(rows, "delta"),
                success=mean(r["delta"] > 0 for r in rows),
                mean_gap=avg(rows, "gap") if n == 10 else "",
                optimal=mean(r["gap"] == 0 for r in rows) if n == 10 else "",
                certified=mean(r["clique_lb"] == r["colors"] for r in rows)))
write("summary.csv", summary)
memory = {r["algorithm"]: int(r["peak_kib"]) for r in read("memory_benchmark.csv")}
assert set(memory) == set(methods) and min(memory.values()) > 0
bench = graphs["n060_p030_r000"]
(root/"validation_report.txt").write_text((root/"tests.txt").read_text() +
    "PASS: 600 graphs, 3600 valid results, 1800 nonnegative paired deltas, 200 exact graphs, "
    "72 groups of 50. Symmetry, clique, determinism and terminal witnesses checked by C++.\n")
(root/"stats.js").write_text("window.experiment=" + json.dumps(dict(graphs=web, summary=summary, memory=memory),
    separators=(",", ":"))+";\n")

palette = ["#7054d9", "#008771", "#dc621d", "#a48ae7", "#52bfa7", "#f6a163"]
def font(size):
    for name in ("C:/Windows/Fonts/arial.ttf", "DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if Path(name).exists():
            return ImageFont.truetype(name, size)
    return ImageFont.load_default(size=size)


def plot(field, title, filename, count):
    im = Image.new("RGB", (1440, 540), "white")
    d = ImageDraw.Draw(im)
    d.text((32, 18), title, font=font(30), fill="#16233d")
    for j in range(count):
        x = 45 + 225*j
        d.line((x, 90, x+38, 90), fill=palette[j], width=5)
        d.text((x+48, 77), names[j], font=font(21), fill="#16233d")
    for i, n in enumerate(sizes):
        left = i*480+75
        d.text((left, 119), f"n = {n}", font=font(23), fill="#16233d")
        series = [[r[field] for r in summary if r["n"] == n and r["algorithm"] == a] for a in methods[:count]]
        top = max(max(y) for y in series)*1.1 or 1
        for j in range(5):
            y = 455-70*j
            d.line((left,y,left+360,y),fill="#dae0ed")
            d.text((left-9,y), f"{top*j/4:.2f}", font=font(16), anchor="rm", fill="#475068")
        for j, values in enumerate(series):
            points = [(left+x*120,455-280*y/top) for x,y in enumerate(values)]
            d.line(points,fill=palette[j],width=4)
            for x,y in points:
                d.ellipse((x-5,y-5,x+5,y+5),fill=palette[j])
        for j, p in enumerate(probs):
            d.text((left+120*j,477),f"p={p}",font=font(17),anchor="mt",fill="#475068")
    im.save(fig/filename)


plot("mean_colors","Mean exam slots per graph", "colors.png", 6)
plot("mean_delta","Mean slots removed by CCE", "delta.png", 3)
plot("mean_cpu_us","Mean total process CPU time (microseconds per solve)", "cpu.png", 6)

env = (root/"environment.txt").read_text()
model = next(line.split(":",1)[1].strip() for line in env.splitlines() if line.startswith("Model name"))
target = raw[0]["target_us"]/1000
table = []
for a in methods:
    rows = [r for r in raw if r["algorithm"] == a]
    small = [r for r in rows if r["n"] == 10]
    table.append(dict(algorithm=a, colors=avg(rows,"colors"), cpu=avg(rows,"cpu_total_us"),
        post=avg(rows,"cpu_post_us"), improved=sum(r["delta"]>0 for r in rows), delta=avg(rows,"delta"),
        optimal=sum(r["gap"]==0 for r in small), gap=avg(small,"gap"),
        certified=sum(r["colors"]==r["clique_lb"] for r in rows)))
write("overall.csv",table)
def md(rows):
    return "\n".join("| "+" | ".join(map(str,row))+" |" for row in rows)

quality = md([[t["algorithm"],f"{t['colors']:.3f}",f"{t['cpu']:.3f}",f"{t['post']:.3f}",
              t["improved"],f"{t['delta']:.3f}",t["optimal"],f"{t['gap']:.3f}",t["certified"]] for t in table])
resources = md([[a,bench[a]["colors"],f"{bench[a]['cpu_total_us']:.3f}",memory[a]] for a in methods])
best = min(table[:3],key=lambda t:t["colors"])
fast = min(table[:3],key=lambda t:t["cpu"])
winner = max(table[3:],key=lambda t:t["improved"])
details = md([[n,p,*[f"{avg(groups[n,p,a],'colors'):.2f}" for a in methods]] for n in sizes for p in probs])
report = f"""# 考试冲突图着色实验结果与讨论

## 实验设计

在 {model} 上运行单线程 Linux 容器实验，容器可见 16 个逻辑核，Debian 13，WSL2，GCC 14.4.0，C++17，-O2。完整记录见 [环境](../results/environment.txt)。主种子 20261230，经 mt19937 逐图取一个种子。每张图用独立引擎按编号枚举 u<v，以 32 位输出乘 100 小于 p×100×2³² 为建边条件。每组 50 张，共 600 张。每图六种配置共享边集。

G 按编号，WP 按度数降序再按编号升序执行 first-fit。DS 优先饱和度，再选剩余度较高者，最后按编号升序。三者均取最小合法颜色。CCE 优先消除顶点最少的可消除类，平局取最小编号，各点用本轮最小合法替代色。

clock_gettime 测进程用户态与内核态 CPU 时间。先预热，再倍增次数至校准批达到 {target:g} ms，正式取 {raw[0]['batches']} 批单次均值的中位数。实际重复次数见 [原始数据](../results/raw_results.csv)。排序和必要的分配计入，生成、文件读写、验证和动画记录在计时外。初始、独立 CCE（含拷贝）和完整流程分别计时。完整流程可直接接收临时结果，三列时间无需相加。配置顺序固定，短批次与虚拟化可能影响细微差异。

## RQ1 排程质量与成本

全样本等权均值，时间单位为微秒。精确最优数及平均差距只统计 200 张小图。团认证、改善数分母均为 600。

|配置|时段|总 CPU|独立 CCE|改善数|平均减少|精确最优数|平均差距|团认证数|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
{quality}

初始算法中，{best['algorithm']} 平均使用时段最少，{fast['algorithm']} 的平均耗时最低。大图冲突增多时，选点顺序对排程质量的影响可通过下表逐组比较。跨规模平均时间受大图影响，分组均值和中位数见 [汇总表](../results/summary.csv)。

|课程数|p|G|WP|DS|G+CCE|WP+CCE|DS+CCE|
|---:|---:|---:|---:|---:|---:|---:|---:|
{details}

![平均时段](../results/figures/colors.png)

![CPU 时间](../results/figures/cpu.png)

邻接矩阵占 O(n²)。G 和 WP 扫描矩阵，WP 含排序，DS 线性选点并增量更新。三者时间均为 O(n²)，辅助空间依次为 O(n)、O(n)、O(n²)。CCE 复用标记数组，每轮 O(n²)，总时间 O(n³)，额外空间 O(n)。回溯按度数排序并剪除等价颜色，逐一测试团下界至最小已知上界之前的 k，保守时间 O(n² Kⁿ)，额外空间 O(n)。

标准图 n060_p030_r000，每个配置单独启动进程，以 getrusage 的 ru_maxrss 记录峰值。运行库、加载及图本身都计入，微小差异难以用来推断辅助空间。

|配置|时段|CPU μs|峰值 RSS KiB|
|---|---:|---:|---:|
{resources}

## RQ2 后处理能节省多少时段

{ '、'.join(f"{a['algorithm']} 改善 {a['improved']}/600（{a['improved']/6:.2f}%）" for a in table[3:]) }。其中 {winner['algorithm']} 改善次数最多。即使无类可消除，仍需检查替代色，因而是否值得运行取决于初始解和时段价值。下图按同图配对统计，包含所有零改善样本。

![平均减少量](../results/figures/delta.png)

同色顶点互不相邻。若其中每个顶点均能改用邻居未使用的其他已有色，同时改色就不会引入冲突。反之，一个无可选色的顶点足以阻止整类消除。每成功一次恰少一色，非空图至多成功 k−1 次。P₄ 上按 A、D、B、C 着色后，沿路径为 0、1、2、0。端点分别转为 2、1，压缩后得到 1、0、1、0。

## RQ3 最优性与 P vs NP

依度数降序贪心构团并逐对验证。团内任两门课冲突，故 L ≤ χ(G) ≤ k。L=k 即证明最优。L<k 时仍可能最优。对 n=10 的图用精确上下界验证。P₆ 的指定着色 0、1、2、0、1、2 中，第 2、3、4 个顶点各自看到了另两色，三个类都被阻止。沿路径交替用两色即可达到含边图的下界 2。该例说明直接消除有局限。

给定排程可在多项式时间检查全部边。一般图三色可着色性判定是 NP 完全问题，若能在多项式时间对任意图精确求出最少时段，就可以据此判定三色可着色性，从而推出 P=NP。本实验只观察有限随机样本的启发式质量和成本，耗时曲线无法判定 P 与 NP 的关系。

## 局限与摘要建议

独立随机边不能反映真实选课相关性，模型忽略考场容量、考试时长和连续考试压力。大图团认证率只给出最优率下界。不同平台和编译器需要重新计时。

可用于摘要的表述为：在 600 张模拟考试冲突图上，{best['algorithm']} 平均使用 {best['colors']:.3f} 个时段，{fast['algorithm']} 平均耗时 {fast['cpu']:.3f} 微秒。统一消除策略在 {winner['algorithm']} 上使 {winner['improved']} 张图的时段数下降。路径反例表明，仅依靠直接消除仍可能停在次优解。

方法与理论背景沿用工作稿中的 Welsh 与 Powell（1967）、Brélaz（1979）、Irving 与 Manlove（1999）；参考文献详见 [项目说明](../README.md)。
"""
Path("report/results_and_discussion.md").write_text(report,encoding="utf-8")
print(quality,resources,sep="\n")
