# 重现实验与动画

用浏览器直接打开项目根目录的 [index.html](../index.html)。网站从同目录下的 results/traces.js 和 results/stats.js 读取求解轨迹与计时数据。下载到其他设备时需保留目录结构。

默认图 n010_p030_r014 的 Greedy 从第 8 步暂停展示。点击播放后，J 用到第 4 个时段，随后 CCE 消除一个时段。切换算法可在同一张图上从头播放。换图从对应参数的 50 张图里随机选另一张。线条表示冲突，鼠标悬停可突出相邻课程。

## 实验命令

在项目根目录用 Linux 执行，依赖 g++、Python 3.10 以上及 Pillow 10 以上。Windows PowerShell 中本次使用的命令为

```powershell
docker pull gcc:14
docker run --rm --network none -v "${PWD}:/work" -w /work gcc:14 sh scripts/run.sh standard
python -X utf8 scripts/analyze.py
```

Linux 上可直接运行 `sh scripts/run.sh standard` 和 `python3 scripts/analyze.py`。容器镜像摘要为 sha256:5a07fd96b737548c7e4a006560bbec0b7b9ee49903d23b25d0241def7d372567。编译命令和运行环境见 [environment.txt](../results/environment.txt)。

- quick 对每组首图运行 3 批，校准目标 100 μs，写入 smoke。
- standard 覆盖 600 张图，每批校准目标 5 ms，取 5 批中位数。本次选用这一档以控制运行时长。
- full 使用同一组 600 张图，每批校准目标 50 ms，取 5 批中位数。

重新运行会更新同名文件。分析脚本需要一轮完整的 standard 或 full 输出。编译时保留 assert。标准图为 data/benchmark.txt，独立进程示例为 `./build/exam DS_CCE data/benchmark.txt`，输出峰值 RSS，单位 KiB。

## 文件索引

- [实现](../src/main.cpp) 与 [单元测试](../tests/test.cpp)
- [原始记录](../results/raw_results.csv)、[分组统计](../results/summary.csv)、[全样本统计](../results/overall.csv)
- [进程内存](../results/memory_benchmark.csv)、[验收结果](../results/validation_report.txt)、[分析脚本](../scripts/analyze.py)
- [实验讨论](results_and_discussion.md) 与 [论文任务说明](../README.md)

每个图文件首行为顶点数和边数，后续为从 0 开始的无向边端点。精确色数一列只填 10 门课的样本。字段 cpu_total_us 记录独立测得的完整流程耗时。raw_results.csv 的每行是一张图的一种配置，按 graph_id 配对。动画只在未计时的求解中记录，网页直接回放 C++ 的选点、着色及每轮消除结果。
