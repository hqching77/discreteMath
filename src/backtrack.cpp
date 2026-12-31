#define UNIT_TEST
#include "main.cpp"
#include <chrono>
#include <iomanip>
#include <sstream>
using Clock=chrono::steady_clock;
using Mask=uint64_t;
Mask bit(int v){return Mask(1)<<v;}
int first(Mask s){return __builtin_ctzll(s);}
int pop(Mask s){return __builtin_popcountll(s);}

struct Attempt{
    int k;
    string result;
    uint64_t nodes,backtracks;
};
struct Proof{
    int lower=0,upper=0,initial_upper=0;
    Mask clique=0;
    Colors schedule;
    vector<Attempt> attempts;
    bool optimal() const {return lower==upper;}
};

// A clique supplies the lower bound and fixes the first colours up to permutation.
struct ExactSearch{
#ifdef SAVE_MOVES
    ostream* log=nullptr;
    void record(int v,int x){
        if(log){log->put(char(v));log->put(char(x));}
    }
#endif
    Mask adj[61]{}, forbidden[61]{}, best=0;
    Colors c;
    Clock::time_point deadline;
    uint64_t calls=0,undo=0;
    bool expired=false;
    explicit ExactSearch(const Graph& g,Clock::time_point end): c(g.n,-1),deadline(end){
        if(g.n>60)throw runtime_error("Only graphs up to 60 vertices supported");
        for(int i=0;i<g.n;i++) for(int j=0;j<g.n;j++) if(g.edge(i,j))adj[i]|=bit(j);
    }
    void expand(Mask remaining,Mask chosen){
        if(pop(chosen)>pop(best))best=chosen;
        while(remaining && pop(chosen)+pop(remaining)>pop(best)){
            int v=first(remaining);
            remaining&=remaining-1;
            expand(remaining & adj[v],chosen|bit(v));
        }
    }
    // Select the vertex with most excluded colours, then largest remaining degree.
    bool search(Mask todo,int used,int k){
        ++calls;
        if(!todo)return true;
        if(!(calls&4095) && Clock::now()>=deadline){
            expired=true;
            return false;
        }
        int v=-1,priority=-1;
        for(Mask left=todo;left;left&=left-1){
            int u=first(left);
            int score=64*pop(forbidden[u])+pop(adj[u]&todo);
            if(score>priority){priority=score;v=u;}
        }
        Mask tail=todo^bit(v);
        // All unused labels are interchangeable. Try only the first fresh label.
        Mask allowed=(bit(min(k,used+1))-1)&~forbidden[v];
        while(allowed){
            int x=first(allowed);
            allowed&=allowed-1;
            c[v]=x;
#ifdef SAVE_MOVES
            record(v,x);
#endif
            Mask changed=0;
            bool dead=false;
            for(Mask nei=adj[v]&tail;nei;nei&=nei-1){
                int u=first(nei);
                if(forbidden[u]&bit(x))continue;
                forbidden[u]|=bit(x);
                changed|=bit(u);
                if(forbidden[u]==bit(k)-1){dead=true;break;}
            }
            if(!dead && search(tail,max(used,x+1),k))return true;
            for(;changed;changed&=changed-1) forbidden[first(changed)]^=bit(x);
            c[v]=-1;
#ifdef SAVE_MOVES
            record(v,255);
#endif
            ++undo;
            if(expired)return false;
        }
        return false;
    }
    Proof solve(const Graph& g){
        Proof p;
        p.schedule=eliminate(g,initial(g,2));
        p.upper=p.initial_upper=count_colors(p.schedule);
        expand(bit(g.n)-1,0);
        p.clique=best;
        p.lower=pop(best);
        Mask todo=(bit(g.n)-1)^best;
        int used=0;
        for(Mask q=best;q;q&=q-1){
            int v=first(q);
            c[v]=used++;
            for(Mask nei=adj[v]&todo;nei;nei&=nei-1) forbidden[first(nei)]|=bit(c[v]);
        }
        while(p.lower<p.upper){
            calls=undo=0;
            int k=p.lower;
#ifdef SAVE_MOVES
            record(255,k);
#endif
            bool found=search(todo,used,k);
            p.attempts.push_back({k,expired?"timeout":found?"yes":"no",calls,undo});
            if(expired)break;
            if(found){
                p.upper=k;
                p.schedule=c;
                break;
            }
            ++p.lower;
        }
        return p;
    }
};
Proof solve_exact(const Graph& g,Clock::time_point until){
    return ExactSearch(g,until).solve(g);
}
void verify_proof(const Graph& g,const Proof& p){
    validate(g,p.schedule);
    assert(p.upper==count_colors(p.schedule));
    for(int u=0;u<g.n;u++)for(int v=0;v<u;v++)
        if((p.clique&bit(u))&&(p.clique&bit(v)))assert(g.edge(u,v));
    assert(p.lower>=pop(p.clique)&&p.lower<=p.upper);
}
string stringify(const Colors& a){
    ostringstream out;
    for(int x:a)out<<(out.tellp()?" ":"")<<x;
    return out.str();
}
#ifndef BACKTRACK_LIBRARY
int main(int argc,char** argv){
    if(argc<3) return 2;
    int seconds=stoi(argv[1]);
    double limit=stod(argv[2]);
    auto start=Clock::now();
    auto end=start+chrono::seconds(seconds);
    vector<string> graphs;
    for(auto& f:filesystem::directory_iterator("data/graphs"))
        if(f.path().extension()==".txt")graphs.push_back(f.path().stem().string());
    sort(graphs.begin(),graphs.end());
    if(graphs.size()!=600)throw runtime_error("expected 600 graphs");
    filesystem::create_directories("results/exact");
    ofstream proof("results/exact/proof.csv"), attempts("results/exact/attempts.csv");
    proof<<"graph_id,n,clique,initial_upper,lower,upper,chi,nodes,backtracks,wall_us,clique_vertices,schedule\n";
    attempts<<"graph_id,k,result,nodes,backtracks\n";
    int done=0;
    for(const auto& id:graphs){
        Graph g=read_graph("data/graphs/"+id+".txt");
        auto before=Clock::now();
        auto until=min(end,before+chrono::milliseconds(int(1000*limit)));
        auto p=solve_exact(g,until);
        double elapsed=chrono::duration<double,micro>(Clock::now()-before).count();
        verify_proof(g,p);
        if(g.n==10)assert(p.lower==exact(g,clique(g),p.initial_upper));
        Colors q;
        for(int u=0;u<g.n;u++)if(p.clique&bit(u))q.push_back(u);
        uint64_t calls=0,backtracks=0;
        for(auto a:p.attempts){
            calls+=a.nodes;
            backtracks+=a.backtracks;
            attempts<<id<<","<<a.k<<","<<a.result<<","<<a.nodes<<","<<a.backtracks<<"\n";
        }
        proof<<id<<","<<g.n<<","<<q.size()<<","<<p.initial_upper<<","<<p.lower<<","<<p.upper<<",";
        if(p.optimal()){proof<<p.lower;++done;}
        proof<<","<<calls<<","<<backtracks<<","<<fixed<<setprecision(3)<<elapsed<<","<<stringify(q)<<","<<stringify(p.schedule)<<endl;
        if(!p.optimal()||elapsed>500000)cerr<<id<<" "<<p.lower<<".."<<p.upper<<" "<<elapsed/1000<<"ms"<<endl;
        if(Clock::now()>end)break;
    }
    cerr<<"proved "<<done<<" in "<<chrono::duration<double>(Clock::now()-start).count()<<" seconds\n";
}
#endif
