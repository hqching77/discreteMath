#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <ctime>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <numeric>
#include <random>
#include <vector>
#ifdef _WIN32
#include <windows.h>
#include <psapi.h>
#else
#include <sys/resource.h>
#endif
using namespace std;
using Colors = vector<int>;
using Trace = vector<Colors>;
struct Graph {
    int n, m = 0;
    vector<uint8_t> a;
    explicit Graph(int size): n(size), a(n*n) {}
    bool edge(int u,int v) const { return a[u*n+v]; }
    void add(int u,int v) {
        if(u<0 || v<0 || u>=n || v>=n || u==v || edge(u,v))
            throw runtime_error("invalid edge");
        a[u*n+v]=a[v*n+u]=1;
        ++m;
    }
    Colors degrees() const {
        Colors d(n);
        for(int v=0;v<n;v++)
            d[v]=accumulate(a.begin()+v*n,a.begin()+(v+1)*n,0);
        return d;
    }
    Colors order(bool by_degree=true) const {
        Colors ids(n);
        iota(ids.begin(),ids.end(),0);
        if(by_degree){
            auto d=degrees();
            sort(ids.begin(),ids.end(),[&](int u,int v){
                return d[u]!=d[v] ? d[u]>d[v] : u<v;
            });
        }
        return ids;
    }
};
Graph read_graph(string path){
    ifstream f(path);
    int n,m,u,v;
    if(!(f>>n>>m) || n<0 || n>10000 || m<0 || m>n*(n-1)/2)
        throw runtime_error("invalid graph header");
    Graph g(n);
    for(int i=0;i<m;i++){
        if(!(f>>u>>v)) throw runtime_error("missing edge");
        g.add(u,v);
    }
    string extra;
    if(f>>extra) throw runtime_error("extra data");
    return g;
}
int count_colors(const Colors& c){
    return c.empty()?0:*max_element(c.begin(),c.end())+1; // dense labels
}
void validate(const Graph& g,const Colors& c,bool terminal=false){
    assert(int(c.size())==g.n);
    int k=count_colors(c);
    assert(k<=g.n);
    Colors witness(k);
    for(int u=0;u<g.n;u++){
        assert(c[u]>=0);
        Colors seen(k);
        seen[c[u]]=1;
        for(int v=0;v<g.n;v++){
            assert(g.edge(u,v)==g.edge(v,u));
            if(g.edge(u,v)){
                assert(c[u]!=c[v]);
                seen[c[v]]=1;
            }
        }
        if(find(seen.begin(),seen.end(),0)==seen.end()) witness[c[u]]=1;
    }
    if(terminal) assert(find(witness.begin(),witness.end(),0)==witness.end());
}
Colors first_fit(const Graph& g,bool sorted,Trace* trace){
    Colors c(g.n,-1), banned(g.n,-1);
    for(int v:g.order(sorted)){
        for(int u=0;u<g.n;u++)
            if(g.edge(v,u) && c[u]>=0) banned[c[u]]=v;
        int x=0;
        while(banned[x]==v) ++x;
        c[v]=x;
        if(trace) trace->push_back(c);
    }
    return c;
}
Colors dsatur(const Graph& g,Trace* trace){
    Colors c(g.n,-1), sat(g.n), deg=g.degrees();
    vector<uint8_t> seen(g.n*g.n);
    for(int i=0;i<g.n;i++){
        int v=-1;
        for(int u=0;u<g.n;u++)
            if(c[u]<0 && (v<0 || tie(sat[u],deg[u])>tie(sat[v],deg[v]))) v=u;
        int x=0;
        while(seen[v*g.n+x]) ++x;
        c[v]=x;
        if(trace) trace->push_back(c);
        for(int u=0;u<g.n;u++) if(c[u]<0 && g.edge(u,v)){
            --deg[u];
            if(!seen[u*g.n+x]){
                seen[u*g.n+x]=1;
                ++sat[u];
            }
        }
    }
    return c;
}
Colors initial(const Graph& g,int method,Trace* trace=nullptr){
    return method==2 ? dsatur(g,trace) : first_fit(g,method==1,trace);
}
Colors eliminate(const Graph& g,Colors c,Trace* trace=nullptr){
    int k=count_colors(c);
    Colors alt(g.n), mark(k), size(k), blocked(k);
    while(k>1){
        fill(mark.begin(),mark.end(),-1);
        fill(size.begin(),size.end(),0);
        fill(blocked.begin(),blocked.end(),0);
        for(int v=0;v<g.n;v++){
            ++size[c[v]];
            mark[c[v]]=v;
            for(int u=0;u<g.n;u++) if(g.edge(v,u)) mark[c[u]]=v;
            int x=0;
            while(x<k && mark[x]==v) ++x;
            alt[v]=x;
            if(x==k) blocked[c[v]]=1;
        }
        int target=-1;
        for(int x=0;x<k;x++)
            if(!blocked[x] && (target<0 || size[x]<size[target])) target=x;
        if(target<0) break;
        for(int v=0;v<g.n;v++){
            if(c[v]==target) c[v]=alt[v];
            if(c[v]>target) --c[v];
        }
        --k;
        if(trace) trace->push_back(c);
    }
    return c;
}
int clique(const Graph& g){
    Colors q;
    for(int v:g.order()){
        if(all_of(q.begin(),q.end(),[&](int u){return g.edge(u,v);})) q.push_back(v);
    }
    for(int u:q) for(int v:q) assert(u==v || g.edge(u,v));
    return int(q.size());
}
int exact(const Graph& g,int low,int high){
    auto order=g.order();
    Colors c(g.n,-1);
    for(int k=low;k<high;k++){
        auto search=[&](auto& self,int i,int used)->bool{
            if(i==g.n) return true;
            int v=order[i];
            for(int x=0;x<min(k,used+1);x++){
                int j=0;
                while(j<i && !(g.edge(v,order[j]) && c[order[j]]==x)) ++j;
                if(j<i) continue;
                c[v]=x;
                if(self(self,i+1,max(x+1,used))) return true;
                c[v]=-1;
            }
            return false;
        };
        if(search(search,0,0)) return k;
    }
    return high;
}
const string names[]={"G","WP","DS","G_CCE","WP_CCE","DS_CCE"};
double cpu(){
#ifdef _WIN32
    FILETIME created,exited,kernel,user;
    if(!GetProcessTimes(GetCurrentProcess(),&created,&exited,&kernel,&user)) throw runtime_error("clock");
    auto ticks=[](FILETIME t){return (uint64_t(t.dwHighDateTime)<<32)+t.dwLowDateTime;};
    return (ticks(kernel)+ticks(user))/10.;
#else
    timespec t{};
    if(clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&t)) throw runtime_error("clock");
    return t.tv_sec*1e6+t.tv_nsec/1000.;
#endif
}
volatile int sink;
struct Timing { double us; int reps; };
template<class F> Timing measure(F solve,int target,int batches){
    auto batch=[&](int reps){
        double start=cpu();
        for(int i=0;i<reps;i++){
            auto result=solve();
            asm volatile("" : : "r"(result.data()) : "memory");
            sink=result.back();
        }
        return cpu()-start;
    };
    int reps=1;
    batch(1);
    while(batch(reps)<target) reps*=2;
    vector<double> times;
    for(int i=0;i<batches;i++) times.push_back(batch(reps)/reps);
    sort(times.begin(),times.end());
    return {times[batches/2],reps};
}
void run(string mode){
    bool quick=mode=="quick";
    int target=quick?100:mode=="full"?50000:5000;
#ifdef _WIN32
    target=max(target,50000);
#endif
    int batches=quick?3:5;
    filesystem::create_directories("data/graphs");
    string dir=quick?"smoke/":"results/";
    filesystem::create_directories(dir);
    ofstream out(dir+"raw_results.csv"), replay(dir+"traces.js");
    out.exceptions(ios::badbit|ios::failbit);
    replay.exceptions(ios::badbit|ios::failbit);
    out.precision(10);
    out<<"graph_id,n,p,density,algorithm,colors,clique_lb,exact_chi,cpu_initial_us,cpu_post_us,cpu_total_us,valid,seed,m,reps_initial,reps_post,reps_total,batches,target_us\n";
    replay<<"window.traces={\n";
    mt19937 master(20261230);
    for(int n:{10,30,60}) for(int p:{10,30,50,70}) for(int r=0;r<50;r++){
        uint32_t seed=master();
        if(quick && r>0) continue;
        mt19937 rng(seed);
        string id="n0"+to_string(n)+"_p0"+to_string(p)+"_r0"+(r<10?"0":"")+to_string(r);
        Graph graph(n);
        for(int u=0;u<n;u++) for(int v=u+1;v<n;v++)
            if(uint64_t(rng())*100 < (uint64_t(p)<<32)) graph.add(u,v);
        string path="data/graphs/"+id+".txt";
        ofstream file(path);
        file<<n<<" "<<graph.m<<"\n";
        replay<<"'"<<id<<"':{edges:[";
        for(int u=0;u<n;u++) for(int v=u+1;v<n;v++) if(graph.edge(u,v)){
            file<<u<<" "<<v<<"\n";
            replay<<"["<<u<<","<<v<<"],";
        }
        file.close();
        auto g=read_graph(path);
        assert(g.a==graph.a);
        if(id=="n060_p030_r000") filesystem::copy_file(path,"data/benchmark.txt",filesystem::copy_options::overwrite_existing);
        int low=clique(g), high=n;
        array<Colors,6> solutions;
        for(int i=0;i<3;i++){
            Trace t;
            auto& c=solutions[i];
            c=initial(g,i,&t);
            auto& after=solutions[i+3];
            after=eliminate(g,c,&t);
            validate(g,c);
            validate(g,after,true);
            assert(c==initial(g,i) && after==eliminate(g,c));
            assert(count_colors(after)<=count_colors(c));
            high=min(high,count_colors(after));
            replay<<"],"<<names[i]<<":[";
            // Store selection order and complete post-processing frames.
            for(int j=0;j<n;j++){
                int v=0;
                while(t[j][v]<0 || (j && t[j-1][v]>=0)) ++v;
                replay<<"["<<v<<","<<t[j][v]<<"],";
            }
            for(int j=n;j<int(t.size());j++){
                replay<<"[";
                for(int x:t[j]) replay<<x<<",";
                replay<<"],";
            }
        }
        replay<<"]},\n";
        int chi=n==10?exact(g,low,high):0;
        assert(low<=high && (!chi || (low<=chi && chi<=high)));
        for(int i=0;i<3;i++){
            auto& c=solutions[i];
            auto base=measure([&]{return initial(g,i);},target,batches);
            auto post=measure([&]{return eliminate(g,c);},target,batches);
            auto total=measure([&]{return eliminate(g,initial(g,i));},target,batches);
            for(int j:{i,i+3}){
                auto time=j==i?base:total;
                out<<id<<","<<n<<","<<p/100.<<","<<2.*g.m/n/(n-1)<<","<<names[j]<<","<<count_colors(solutions[j])<<","<<low<<",";
                if(chi) out<<chi;
                out<<","<<base.us<<","<<(j==i?0:post.us)<<","<<time.us<<",true,"<<seed<<","<<g.m<<","<<base.reps<<","<<(j==i?0:post.reps)<<","<<time.reps<<","<<batches<<","<<target<<"\n";
            }
        }
        if(r%10==0){out.flush();cerr<<id<<endl;}
    }
    replay<<"};\n";
}
#ifndef UNIT_TEST
int main(int argc,char** argv){
    if(argc==2 && (string(argv[1])=="quick" || string(argv[1])=="full" || string(argv[1])=="standard")){
        run(argv[1]);
        return 0;
    }
    if(argc==3){
        Graph g=read_graph(argv[2]);
        for(int i=0;i<6;i++) if(argv[1]==names[i]){
            auto c=initial(g,i%3);
            if(i>=3) c=eliminate(g,c);
            validate(g,c);
#ifdef _WIN32
            PROCESS_MEMORY_COUNTERS mem{};
            if(!GetProcessMemoryInfo(GetCurrentProcess(),&mem,sizeof mem)) return 1;
            cout<<mem.PeakWorkingSetSize/1024<<endl;
#else
            rusage mem{};
            if(getrusage(RUSAGE_SELF,&mem)) return 1;
            cout<<mem.ru_maxrss<<endl;
#endif
            return 0;
        }
    }
    cerr<<"exam quick|standard|full OR exam G|WP|DS|G_CCE|WP_CCE|DS_CCE input.txt\n";
    return 2;
}
#endif
