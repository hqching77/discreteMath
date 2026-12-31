# 基于图着色的大学考试排程优化研究
## University Examination Timetabling via Graph Colouring

> 本文件是交给 Codex 的项目任务说明，也是离散数学课程论文的编程实验规范。
> 论文截止日期：2026-12-31。优先完成可复现、正确、可分析的最小完整实验，不再扩展研究范围。
> 目前状态：研究方法已有工作稿；算法、数据、图表与实验结论尚待实现和验证。

## 1. 研究目标

将大学考试排程建模为图着色问题，比较三种经典启发式算法，并验证统一的颜色类别消除后处理（Color Class Elimination, CCE）能否在维持合法着色的前提下减少考试时段，以及这一改进需要多少计算成本。

研究问题：

- **RQ1：** 课程规模与冲突概率变化时，Greedy、Welsh–Powell、DSATUR 在颜色数、CPU 时间和空间开销上有何差异？
- **RQ2：** 对同一初始着色进行 CCE 后处理，可减少多少颜色？成功率、额外耗时和总耗时如何变化？
- **RQ3：** 如何用团下界或精确色数证明最优性？为什么 CCE 可能停在局部最优？

一般图的最小色数求解是 NP-hard，三色可着色性判定是 NP-complete。目前没有已知的通用多项式时间精确算法。Björklund 等（2009）的容斥算法给出 O*(2^n) 的通用精确时间上界；这不是所有算法的已证下界。若 P=NP，则相应判定问题可在多项式时间求解。本项目不试图解决 P vs NP，而是评估已有启发式方法及其后处理。

## 2. 研究范围：只做这些

| 内容 | 状态 |
|---|---|
| Greedy、Welsh–Powell、DSATUR | 实现并比较 |
| CCE 颜色类别消除 | 同一个后处理函数应用于三种初始算法 |
| Backtracking | 只用作小规模图精确验证 |
| 构造合法团下界 | 验证部分解的全局最优性 |
| 理论复杂度、CPU Time、Peak RSS | 分别分析和测量 |
| 学生连续考试压力、考场容量、考试时长 | 不实现，只写局限性与展望 |
| 禁忌搜索、遗传算法、容斥精确算法 | 不实现 |

**五个核心求解函数，六种实验配置。** 团构造、图生成、校验和计时属于辅助函数，不是额外的研究算法。

| 配置 ID | 方法 |
|---|---|
| G | Greedy |
| WP | Welsh–Powell |
| DS | DSATUR |
| G_CCE | Greedy + CCE |
| WP_CCE | Welsh–Powell + CCE |
| DS_CCE | DSATUR + CCE |

## 3. 数学模型

- 输入是无向简单图 G=(V,E)。每个顶点表示一门课程；若两门课程存在共同考生，则二者之间连边。
- 每种颜色表示一个考试时段。
- 合法性：对于所有边 (u,v)，c[u] != c[v]。
- 目标：最小化使用的不同颜色数，即图的色数 chi(G)。
- n=|V|，m=|E|；实际冲突密度 density=2m/(n(n-1))（n<2 时定义为 0）。
- 若构造出大小为 L 的合法团，则 L <= omega(G) <= chi(G) <= k，其中 k 为合法着色使用的颜色数。
- 如果 L=k，即证该着色全局最优；如果 L<k，不能据此断定它不是最优解。
- 使用贪心构造的团作为下界，必须验证团内每对顶点均相邻，不可称其为最大团。

统一使用 n×n 邻接矩阵，例如连续存储的 `std::vector<uint8_t>`。顶点编号为 0..n-1，着色使用 0..k-1，未着色为 -1。统计颜色数时不要将编号最大值误作颜色数（初始和 CCE 输出需重新压缩为连续编号）。

## 4. 算法实现规范（C++17）

以下是建议函数接口，实际可根据代码组织调整，但策略与平局规则不得静默更改。

```cpp
using Coloring = std::vector<int>;
Coloring greedy(const Graph& graph);
Coloring welsh_powell(const Graph& graph);
Coloring dsatur(const Graph& graph);
Coloring eliminate_color_classes(const Graph& graph, const Coloring& initial);
int exact_chromatic_number(const Graph& graph, int lower_bound, int upper_bound);
int clique_lower_bound(const Graph& graph);
bool is_valid_coloring(const Graph& graph, const Coloring& coloring);
int color_count(const Coloring& coloring);
```

### 4.1 Greedy Coloring (G)

1. 按顶点编号升序处理。
2. 扫描邻接矩阵行，记录已着色邻居使用的颜色。
3. 分配最小的合法颜色。

### 4.2 Welsh–Powell (WP)

1. 计算各顶点在原始图中的度数。
2. 按度数降序排序，度数相同时按顶点编号升序。
3. 以该顺序执行 first-fit 贪心着色。

本项目采用**度数排序 + first-fit**版本，须在论文中说明。

### 4.3 DSATUR (DS)

饱和度（saturation degree）等于一个未着色顶点的已着色邻接顶点所使用的不同颜色数量。

每轮：

1. 选择饱和度最高的未着色顶点；
2. 平局时优先选择**未着色子图中度数较高**的顶点；
3. 再平局时按编号升序；
4. 赋予最小的合法颜色；
5. 增量更新邻居的已见颜色集合、饱和度、剩余度。

为了与理论复杂度匹配，使用已见颜色矩阵和线性选择，不要在每轮重新扫描所有邻居集合。

### 4.4 Color Class Elimination (CCE)

**这是已有 b-着色理论中的颜色消除思想，不宣称为新发明。** 本研究的贡献是把统一策略应用于不同初始算法、控制变量比较及分析局限性。

合法颜色类别 C_i 是独立集。对顶点 v∈C_i，定义其可替代颜色集合：

A(v) = 已使用颜色集合 − {c(v)} − 邻居已使用颜色集合。

某颜色类别可被直接消除，当且仅当其中每个顶点均具有至少一个可替代颜色（在其他颜色类别不变的条件下）。

具体规则：

```text
CCE(G, c):
    copy c
    repeat:
        为所有顶点计算最小编号的可替代已有颜色
        统计各非空颜色类别的顶点数及是否可消除
        选择顶点数最少的可消除类别（平局按颜色编号升序）
        若不存在可消除类别：返回 c
        同时重新分配该类别全部顶点（使用本轮预先计算的颜色）
        压缩颜色编号为 0..k-1
```

禁止为消除颜色而创建新颜色；如果一个类无法全部重着色，不得只改一部分然后冒充成功。每轮使用可复用的 O(n) 标记数组及每顶点一个可选颜色，避免存储完整 O(n²) 可选集合。

证明：同一颜色类中没有相邻顶点，所以用预先求出的合法替代颜色同时重着色不会产生冲突。每次成功消除使颜色数严格减 1，故算法有限终止，且 chi(G) <= k_after <= k_before。

终止时每个颜色类都包含一个邻居覆盖其他所有颜色的顶点，即 b-着色。这只是关于该种局部操作的最优性，不保证全局最优。

### 4.5 精确回溯 (Backtracking)

- 仅对 n=10 的 200 张实验图求精确色数。
- 以已经验证的团下界 L 为起点，以当前最好的合法着色数 K 为上界，逐个判定 k-可着色性。也可在 L=K 时直接证明最优。
- 可按度数降序、编号升序选点，使用颜色对称性剪枝。
- 仅在完整求解/证明后返回 chi(G)，不得将截止时间时的最好解标为精确解。
- 空图返回 0；有顶点无边的图返回 1。全局上下界如相等直接返回。

### 4.6 理论时间与空间复杂度

以下是本项目**上述邻接矩阵实现**的最坏上界；不是所有版本算法的通用界。空间列为辅助空间，不包含共同的 O(n²) 图存储。

| 函数/配置 | 时间上界 | 辅助空间 |
|---|---|---|
| Greedy | O(n²) | O(n) |
| Welsh–Powell | O(n²)；含 O(n log n) 排序 | O(n) |
| DSATUR | O(n²)（线性选点与增量更新） | O(n²) |
| CCE | O(n³)；每轮 O(n²)，至多 n 轮 | O(n) |
| G_CCE、WP_CCE | O(n³) | O(n) |
| DS_CCE | O(n³) | O(n²) |
| 精确回溯 | 指数级；逐个测试 k≤K 的保守界 O(n² K^n) | O(n) |

实际采用不同数据结构或更复杂的策略，应同步修正复杂度并在结果报告中说明。

## 5. 实验数据生成

使用 Erdős–Rényi 随机图 G(n,p)，对每对不同顶点 i<j 独立以概率 p 添加无向边。不生成自环或重边。本数据为模拟冲突图，而不是清华真实选课数据。

| 参数 | 设定 |
|---|---|
| 顶点数量 n | 10、30、60 |
| 建边概率 p | 0.1、0.3、0.5、0.7 |
| 每组图数量 | 50 |
| 总图数 | 600 = 3×4×50 |
| 主种子 | 20261230 |
| 精确验证 | n=10 的 200 个图 |
| 标准基准图 | n=60，p=0.3，选该组首张图并记录 ID |

每个图使用稳定 ID，例如 `n060_p030_r000`。采用固定主种子衍生每图种子，记录实际种子与边数，保存实际生成图（不能只保存随机种子）。六种配置必须针对**完全相同的图**运行。

建议边列表格式：第一行为 `n m`，之后 m 行为 `u v`，顶点使用 0-based index。读取时验证边数、范围与对称性。

## 6. Linux 下公平测量性能

### 6.1 编译及环境

使用 C++17、Linux、同一编译器版本和相同编译参数，单线程执行。建议：

```bash
g++ -std=c++17 -O2 -Wall -Wextra src/main.cpp -o build/exam
```

若拆分文件，可用 Makefile/CMake 或调整编译命令。实际记录：

- `lscpu`：CPU 型号及逻辑核数；
- `uname -a`：内核版本，另记录发行版；
- `g++ --version`、完整编译命令及项目版本；
- 主种子，数据生成规则；
- 所有算法及每轮重复次数，是否存在容器/虚拟化限制。

### 6.2 CPU Time

Linux 进程 CPU 时间为 user + sys（不是 sys 单独一项）。用 `clock_gettime(CLOCK_PROCESS_CPUTIME_ID, ...)` 在程序中测量算法部分。

```cpp
#include <time.h>
timespec a{}, b{};
clock_gettime(CLOCK_PROCESS_CPUTIME_ID, &a);
auto result = solve(graph); // 伪接口，替换为实际函数
clock_gettime(CLOCK_PROCESS_CPUTIME_ID, &b);
double elapsed_us = (b.tv_sec - a.tv_sec) * 1e6
                  + (b.tv_nsec - a.tv_nsec) / 1e3;
```

- 图生成、加载、打印、写 CSV、结果校验不计入算法时间；算法必需的排序、分配、着色包含在内。
- 改进方案的总时间计完整的初始算法+CCE；同时独立测 CCE 部分，从同一个确定的初始着色开始，包含后处理内部必要的拷贝。分别取中位数时，二者之和不一定等于总时间中位数。
- 对相同图重复求解，避免测量小到被计时开销掩盖。先预热；建议校准重复数，使每批累计 CPU 时间约达到 50 ms，再做 5 批，取每次耗时的中位数。批处理结果应被实际消费，避免编译器消除循环。
- 必须提供快速模式（短批次）用于测试；正式实验才使用完整批次。若运行环境时间预算不足，诚实记录实际批次与重复数，所有配置用相同规则。
- 不必把 CPU time 称为绝对最准的时间：它不直接包含等待调度，但仍受 CPU 频率、缓存、操作系统等影响。Wall time 可以作为补充，不能与 CPU time 混用。

### 6.3 空间和 Peak RSS

单独启动每种配置的独立进程，使用同一标准图：

```bash
/usr/bin/time -v ./build/exam --algo dsatur --input data/benchmark.txt
```

记录 Maximum resident set size（Linux 下 KiB）。应以实际实现后的 CLI 名称为准，若 GNU time 不存在则优先使用 getrusage(RUSAGE_SELF) 并记录限制。

RSS 是整个进程生命周期峰值，包含运行库、图、启动/加载等；不能通过在同一进程中依次运行不同算法获取各自独立峰值。由于 n≤60 的图很小，实际 RSS 差异可能被系统粒度遮盖，报告此局限，并以理论辅助空间为主要空间分析，不人为扩大结论。

## 7. 输出文件及分析方式

建议目录结构（新建项目时使用；若已有项目，先检查并保留原文件）：

```text
.
├── README.md
├── src/
│   └── main.cpp
├── Makefile
├── tests/
├── data/
│   ├── graphs/
│   └── benchmark.txt
├── results/
│   ├── raw_results.csv
│   ├── summary.csv
│   ├── memory_benchmark.csv
│   ├── environment.txt
│   ├── validation_report.txt
│   └── figures/
├── scripts/
│   └── analyze.py
└── report/
    └── results_and_discussion.md
```

主 CSV 至少包含以下字段（1 行 = 1 个图 × 1 种配置）：

```csv
graph_id,n,p,density,algorithm,colors,clique_lb,exact_chi,cpu_initial_us,cpu_post_us,cpu_total_us,valid,seed
```

- 正式完整实验有 3600 条数据行，不含表头。
- n=10 的 exact_chi 要有可信的精确结果；n>10 可为空（禁止填 0 或用启发式结果替代）。
- 无后处理配置的 cpu_post_us 设 0；建议另外记录 repeats、实际中位数测量规则和 graph 边数。
- CPU 时间为微秒，RSS 为 KiB。
- 对相同 graph_id 配对计算 delta_k=k_before-k_after。
- 可复制地输出所有实际数据、汇总表和图表，禁止假造数字。

### 汇总指标

1. 各 (n,p,algorithm) 的平均颜色数。
2. 各组 CPU total 的平均值/中位数及独立 CCE 时间，注明统计口径。
3. CCE 平均减少颜色数及成功率（delta_k>0 的比例）。
4. n=10 的最优差距 k-chi(G) 和达到精确最优的比例。
5. 全规模中经过团下界认证的比例（L=k），区别于真正最优率。
6. 标准图下各配置的 CPU 时间、实际峰值 RSS；标注实测环境及局限。

### 图表（先做核心 3 张）

- 按 n 分面，p 与平均使用颜色数的关系：六条算法曲线。
- CCE 改进效果：按 n、p 及初始算法比较平均 delta_k 或改进成功率。
- CPU Time 比较：横轴配置、纵轴实际时间（微秒，可使用对数轴，标示单位）。
- 补充表：精确最优差距、团下界认证率、Peak RSS。

优先生成 PNG 和 CSV。使用 Python 标准库与可用的 pandas/matplotlib 等绘图；若缺依赖，不要阻塞 C++ 实验，先输出 CSV 并报告限制。

## 8. 测试及验收标准

先编写测试，再做正式实验。

| 测试图/条件 | 期待结果 |
|---|---|
| 空图（n=0） | 0 种颜色 |
| 有顶点无边 | 1 种颜色 |
| 完全图 K_n | n 种颜色 |
| 偶环 C_4、二分路径 P_n | 精确色数为 2（n≥2） |
| 奇环 C_5 | 精确色数为 3 |
| P_4，路径 A-B-C-D；Greedy 顺序 A,D,B,C | 固定初始着色 (0,1,2,0) 可用 CCE 消除第 0 类，得到 2 色 |
| P_6，固定着色 (0,1,2,0,1,2) | CCE 停在 3 色，而精确色数为 2 |
| 任意初始算法的合法解 | CCE 输出合法且颜色数不增加 |
| CCE 终止 | 没有可以直接消除的颜色类 |
| 小图精确值 | 团下界 L ≤ chi(G) ≤ 每种合法着色的颜色数 |

P_4 测试可直接给定初始着色，或将路径顶点重编号为 A=0、D=1、B=2、C=3，使固定编号 Greedy 产生指定顺序；不要误改实验 Greedy 的排序规则。P_6 的反例是特定合法初始着色，不声称所有三种初始算法一定生成它。

**验收：**
- 所有测试通过，3600 条正式数据的 valid 均为 true。
- 同一输入与种子复现确定性着色结果；时间和 RSS 不要求逐次相同。
- 所有配对 delta_k >= 0，所有有精确结果的图 k >= exact_chi。
- 验证每张图的团本身合法；统计数据与原始 CSV 一致。
- 若出现错误、超时或缺失，保留日志并说明，先修复再报告，不能删除不利样本。
- 给出实际执行命令、生成文件路径和简明结果总结。

## 9. 论文写作要求

已有中文工作稿：`考试排程研究_整合工作稿.docx`。如放在项目中，可参考其引言、综述和方法；若只有 README，也足以开始实现实验。

最终生成 `report/results_and_discussion.md`，中文撰写，内容为：

1. 实验环境、实际参数和算法实现说明；
2. 结果表与图（必须来自实际结果文件）；
3. 回答 RQ1–RQ3，若 CCE 改善很少或没有改善，同样诚实讨论；
4. 数学证明：CCE 合法性与有限终止、团下界判断最优性、P_4/P_6 的正反案例；
5. 局限性：随机图不是真实考试数据，忽略教室容量、连续考试等；小图 RSS 受基础内存影响；
6. 阶段性结论及摘要建议，勿宣称首次提出 CCE、获得通用最优算法或解决 P=NP。

论文最终需具备题目、姓名（学号）、摘要、关键词、引言、正文、结论、参考文献。姓名学号留待作者填写。不必自动编造完整论文或替代作者的独立判断。

### 关键参考文献

先使用工作稿中已整理的作者—年份制引用，避免凭空增加未核实文献。

- Welsh & Powell (1967), *An upper bound for the chromatic number of a graph and its application to timetabling problems*. https://doi.org/10.1093/comjnl/10.1.85
- Brélaz (1979), *New methods to color the vertices of a graph*. https://doi.org/10.1145/359094.359101
- Carter, Laporte & Lee (1996), *Examination timetabling: Algorithmic strategies and applications*. https://doi.org/10.1057/jors.1996.37
- Irving & Manlove (1999), *The b-chromatic number of a graph*. https://doi.org/10.1016/S0166-218X(98)00146-2
- Burke & Petrovic (2002), *Recent research directions in automated timetabling*. https://doi.org/10.1016/S0377-2217(02)00069-3
- Blöchliger & Zufferey (2008), *A graph coloring heuristic using partial solutions and a reactive tabu scheme*. https://doi.org/10.1016/j.cor.2006.05.014
- Björklund, Husfeldt & Koivisto (2009), *Set partitioning via inclusion–exclusion*. https://doi.org/10.1137/070683933
- Qu et al. (2009), *A survey of search methodologies and automated system development for examination timetabling*. https://doi.org/10.1007/s10951-008-0077-5
- Abd Rhani et al. (2021), *Examination timetabling for undergraduate programme using graph coloring approach*. https://ir.uitm.edu.my/id/eprint/49777/
- Wu et al. (2026), *A space improved algorithm for chromatic number*. https://doi.org/10.1016/j.tcs.2025.115584
- Linux clock_gettime(3): https://man7.org/linux/man-pages/man3/clock_gettime.3.html
- Linux getrusage(2): https://man7.org/linux/man-pages/man2/getrusage.2.html
- GNU Time: https://www.gnu.org/software/time/manual/time.html

## 10. Codex 执行顺序

- [ ] 检查已有目录和编译环境，不覆盖用户已有文件。
- [ ] 实现图结构、三种初始算法、CCE、回溯及辅助函数。
- [ ] 建立测试，验证正确性（包括 P_4 与 P_6）。
- [ ] 生成并保存固定的实验图；先跑小规模 smoke test。
- [ ] 实际运行正式实验，保存原始数据、环境和验收日志。
- [ ] 运行标准图独立进程内存基准。
- [ ] 汇总实际数据，输出图表；检查所有行和配对统计。
- [ ] 撰写基于真实数据的中文结果和讨论，提供可复现命令。

**重要：** 优先完成最小研究闭环。若正式实验时间不足，先交付经验证的小规模实验，并明确说明缺少哪些样本；不要静默改变实验参数、制造数据或扩大到学生考试压力模型。
