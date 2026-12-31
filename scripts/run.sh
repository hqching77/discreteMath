#!/bin/sh
set -eu
mkdir -p build results
flags="-std=c++17 -O2 -Wall -Wextra"
g++ $flags tests/test.cpp -o build/tests
./build/tests > results/tests.txt
g++ $flags src/main.cpp -o build/exam
{
    date -u
    uname -a
    cat /etc/os-release
    lscpu
    g++ --version
    echo "g++ $flags src/main.cpp -o build/exam"
    echo "mode=$1 single-thread mt19937 master=20261230 G(n,p) threshold uint32 * 100 < p_percent * 2^32"
    sha256sum src/main.cpp
    cat /sys/fs/cgroup/cpu.max /sys/fs/cgroup/memory.max || true
} > results/environment.txt
./build/exam quick
test "$(wc -l < smoke/raw_results.csv)" -eq 73
if [ "$1" = quick ]; then exit 0; fi
./build/exam "$1"
echo "algorithm,peak_kib" > results/memory_benchmark.csv
for algo in G WP DS G_CCE WP_CCE DS_CCE
do
    rss=$(./build/exam "$algo" data/benchmark.txt)
    echo "$algo,$rss" >> results/memory_benchmark.csv
done
