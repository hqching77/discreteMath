#define BACKTRACK_LIBRARY
#define SAVE_MOVES
#include "backtrack.cpp"

// Run separately from benchmarks. The proof CSV already stores the precoloured clique.
int main(){
    ifstream proofs("results/exact/proof.csv");
    ofstream moves("build/actions.bin",ios::binary),idx("build/offsets.csv");
    if(!proofs||!moves||!idx)throw runtime_error("cannot open proof or output");
    string row;
    getline(proofs,row);
    idx<<"graph_id,start,length,undo\n";
    while(getline(proofs,row)){
        auto name=row.substr(0,row.find(','));
        auto g=read_graph("data/graphs/"+name+".txt");
        auto start=moves.tellp();
        ExactSearch s(g,Clock::now()+chrono::seconds(30));
        s.log=&moves;
        auto p=s.solve(g);
        verify_proof(g,p);
        if(!p.optimal())throw runtime_error(name);
        uint64_t total=0;
        for(auto a:p.attempts)total+=a.backtracks;
        idx<<name<<","<<start<<","<<(moves.tellp()-start)<<","<<total<<"\n";
    }
    if(!moves||!idx)throw runtime_error("writing replay failed");
}
