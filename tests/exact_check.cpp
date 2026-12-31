#define BACKTRACK_LIBRARY
#include "../src/backtrack.cpp"
#include <sstream>

int main(){
    // Exhaustive cross-check independent of either saturation or clique selection.
    for(int mask=0;mask<1024;++mask){
        Graph g(5);
        int i=0;
        for(int u=0;u<5;u++)for(int v=0;v<u;v++)if(mask&(1<<i++))g.add(u,v);
        auto p=solve_exact(g,Clock::time_point::max());
        verify_proof(g,p);
        assert(p.optimal() && p.lower==exact(g,1,g.n));
    }
    ifstream file("results/exact/proof.csv");
    string line;
    getline(file,line);
    int total=0;
    while(getline(file,line)){
        istringstream row(line);
        string id;
        getline(row,id,',');
        auto g=read_graph("data/graphs/"+id+".txt");
        auto p=solve_exact(g,Clock::now()+chrono::seconds(20));
        verify_proof(g,p);
        assert(p.optimal());
        auto saved=count_colors(p.schedule);
        for(int k=pop(p.clique);k<saved;k++){
            const auto& a=p.attempts.at(k-pop(p.clique));
            assert(a.k==k && a.result=="no");
        }
        string value;
        for(int i=1;i<=6;i++)getline(row,value,',');
        assert(saved==stoi(value));
        ++total;
    }
    assert(total==600);
    cout<<"PASS: 1024 labelled graphs of order 5 checked against static search; 600 certified optima reproduced.\n";
}
