#define UNIT_TEST
#include "../src/main.cpp"

int main(){
    auto check=[](const Graph& g,int expected){
        int low=clique(g);
        assert(low<=expected && exact(g,low,g.n)==expected);
        for(int i=0;i<3;i++){
            auto c=initial(g,i);
            auto d=eliminate(g,c);
            validate(g,c);
            validate(g,d,true);
            assert(count_colors(d)>=expected && count_colors(d)<=count_colors(c));
        }
    };
    check(Graph(0),0);
    check(Graph(6),1);
    Graph k(8);
    for(int i=0;i<8;i++) for(int j=0;j<i;j++) k.add(i,j);
    check(k,8);
    for(int n:{4,5,6}){
        Graph path(n);
        for(int i=1;i<n;i++) path.add(i-1,i);
        check(path,2);
        if(n==4) assert(eliminate(path,{0,1,2,0})==Colors({1,0,1,0}));
        if(n==6) assert(eliminate(path,{0,1,2,0,1,2})==Colors({0,1,2,0,1,2}));
        path.add(0,n-1);
        check(path,2+n%2);
    }
    Graph relabeled(4);
    relabeled.add(0,2);
    relabeled.add(2,3);
    relabeled.add(3,1);
    assert(initial(relabeled,0)==Colors({0,0,1,2}));
    // Exhaust every labelled graph on five vertices against independent enumeration.
    for(int mask=0;mask<1024;mask++){
        Graph g(5);
        int b=0;
        for(int i=0;i<5;i++) for(int j=0;j<i;j++)
            if(mask & (1<<b++)) g.add(i,j);
        int k=1;
        for(;k<=5;k++){
            int total=k*k*k*k*k;
            bool feasible=false;
            for(int a=0;a<total && !feasible;a++){
                int code=a;
                feasible=true;
                for(int i=0;i<5;i++,code/=k)
                    for(int j=0;j<i;j++)
                        if(g.edge(i,j) && code%k==int(a/pow(k,j))%k) feasible=false;
            }
            if(feasible) break;
        }
        check(g,k);
    }
    cout<<"PASS: empty, edgeless, K8, paths, cycles, P4/P6 CCE, all 1024 graphs on 5 vertices\n";
}
