#define BACKTRACK_LIBRARY
#include "backtrack.cpp"
#include <limits>
using namespace std;

// Reference version: same fixed degree order and symmetry rule as exact().
// Retain its best feasible schedule if a k-test runs out of time.
Proof fixed_order(const Graph& g,Clock::time_point deadline){
    Proof p;
    p.schedule=eliminate(g,initial(g,2));
    p.initial_upper=p.upper=count_colors(p.schedule);
    auto order=g.order();
    for(int v:order){
        bool fits=true;
        for(int u:order) if((p.clique&bit(u))&&!g.edge(v,u))fits=false;
        if(fits)p.clique|=bit(v);
    }
    p.lower=pop(p.clique);
    Colors c(g.n,-1);
    while(p.lower<p.upper){
        int k=p.lower;
        uint64_t nodes=0,backtracks=0;
        bool timeout=false;
        auto visit=[&](auto& self,int i,int used)->bool{
            ++nodes;
            if(i==g.n)return true;
            if(!(nodes&4095) && Clock::now()>=deadline){
                timeout=true;
                return false;
            }
            int v=order[i];
            for(int x=0;x<min(k,used+1);++x){
                int j=0;
                while(j<i && !(g.edge(v,order[j]) && c[order[j]]==x))++j;
                if(j<i)continue;
                c[v]=x;
                if(self(self,i+1,max(x+1,used)))return true;
                c[v]=-1;
                ++backtracks;
                if(timeout)return false;
            }
            return false;
        };
        bool ok=visit(visit,0,0);
        p.attempts.push_back({k,timeout?"timeout":ok?"yes":"no",nodes,backtracks});
        if(timeout) break;
        if(ok){p.upper=k;p.schedule=c;break;}
        ++p.lower;
    }
    return p;
}
volatile int consume;
template<class Fn> pair<double,int> benchmark(Fn f,Clock::time_point deadline){
    auto batch=[&](int repetitions){
        double t=cpu();
        for(int i=0;i<repetitions;++i){
            auto c=f();
            asm volatile("" : : "r"(c.data()) : "memory");
            consume=c.back();
        }
        return cpu()-t;
    };
    int reps=1;
    while(batch(reps)<5000)reps*=2;
    array<double,5> batches{};
    for(double& x:batches){
        if(Clock::now()>deadline)throw runtime_error("global deadline");
        x=batch(reps)/reps;
    }
    sort(batches.begin(),batches.end());
    return {batches[2],reps};
}
int main(int argc,char** argv){
    if(argc!=3)throw runtime_error("usage: compare total_seconds fixed_per_graph_seconds");
    const auto started=Clock::now();
    const auto end=started+chrono::seconds(stoi(argv[1]));
    const auto cap=chrono::milliseconds(int(1000*stod(argv[2])));
    auto dir=filesystem::path("results/exact");
    filesystem::create_directories(dir);
    ofstream out(dir/"timing.csv"), rounds(dir/"rounds.csv");
    out<<"graph_id,algorithm,slots,solved,lower,upper,first_upper,nodes,backtracks,first_wall_us,first_cpu_us,median_cpu_us,reps,batches\n";
    rounds<<"graph_id,algorithm,k,result,nodes,backtracks\n";
    out<<fixed<<setprecision(6);
    vector<string> ids;
    for(auto& f:filesystem::directory_iterator("data/graphs"))
        if(f.path().extension()==".txt")ids.push_back(f.path().stem().string());
    sort(ids.begin(),ids.end());
    if(ids.size()!=600)throw runtime_error("missing data");
    int finished[2]={0,0};
    for(int j=0;j<2;j++){
        for(const auto& id:ids){
            if(Clock::now()>=end)throw runtime_error("time limit");
            auto g=read_graph("data/graphs/"+id+".txt");
            if(j==0){
                for(int i=0;i<6;i++){
                    auto heuristic=[&]{
                        Colors c=initial(g,i%3);
                        if(i>=3)c=eliminate(g,move(c));
                        return c;
                    };
                    auto c=heuristic();
                    validate(g,c,i>=3);
                    auto t=benchmark(heuristic,end);
                    out<<id<<","<<names[i]<<","<<count_colors(c)<<string(9,',')<<t.first<<","<<t.second<<",5\n";
                }
            }
            string tag=j?"BT_fixed":"BT_dynamic";
            auto solve=[&]{return j?fixed_order(g,min(end,Clock::now()+cap)):solve_exact(g,end);};
            auto begin=Clock::now();
            double t0=cpu();
            auto p=solve();
            double cpu_us=cpu()-t0;
            auto wall=chrono::duration<double,micro>(Clock::now()-begin).count();
            verify_proof(g,p);
            uint64_t nodes=0,undo=0;
            for(auto& a:p.attempts){
                nodes+=a.nodes;
                undo+=a.backtracks;
                rounds<<id<<","<<tag<<","<<a.k<<","<<a.result<<","<<a.nodes<<","<<a.backtracks<<"\n";
            }
            out<<id<<","<<tag<<","<<p.upper<<","<<p.optimal()<<","<<p.lower<<","<<p.upper<<","
               <<p.initial_upper<<","<<nodes<<","<<undo<<","<<wall<<","<<cpu_us<<",";
            if(p.optimal()){
                ++finished[j];
                auto measure=benchmark([&]{
                    auto q=j?fixed_order(g,end):solve_exact(g,end);
                    if(!q.optimal()||q.upper!=p.upper)throw runtime_error("inconsistent exact repeat "+id);
                    return q.schedule;
                },end);
                out<<measure.first<<","<<measure.second<<",5\n";
            }else out<<",0,0\n";
            out.flush();rounds.flush();
            if(id.substr(id.size()-3)=="049")cerr<<tag<<" "<<id<<" "<<finished[j]<<" "<<chrono::duration<double>(Clock::now()-started).count()<<" s"<<endl;
        }
    }
    cerr<<"matched benchmark wall seconds "<<chrono::duration<double>(Clock::now()-started).count()<<endl;
}
