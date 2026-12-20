#include <array>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <iomanip>
#include <cstring>
#include <vector>
#include <map>
#include <set>
#include <cassert>
#include <limits>
struct Q{int64_t t;int32_t b,a;};
#include "source_month.hpp"
#include "v12_received.hpp"
#include "v15_received.hpp"
#define hgaovl12 hgaovl12_ref
#include "reference_v12.hpp"
#undef hgaovl12
#include "v16_scanner_received.hpp"
#include "reference_v18.hpp"
extern "C" int aovl9_path_received(const Q*,int,int,int32_t*);
extern "C" int aovl10_path_received(const Q*,int,int,int32_t*);
using namespace std;
// Exact V19 settle witness, extracted from the protected source body.
array<int32_t,5> reference19(const Q*q,int j,int f){
 int h=f+1;int b=INT32_MIN,s=INT32_MIN;int h1=f,h5=f;bool bad=false;
 while(h<=j&&q[h].t<=q[f].t+30000){bad|=q[h].t-q[h-1].t>2000;b=max(b,q[h].b-q[f].a-2);s=max(s,q[f].b-q[h].a-2);if(q[h].t<=q[f].t+1000)h1=h;if(q[h].t<=q[f].t+5000)h5=h;++h;}
 if(h>j)throw logic_error("V19 early witness");bad|=q[h].t-q[h-1].t>2000;
 return {int(h>f+1&&!bad),b==INT32_MIN?-100000:b,s==INT32_MIN?-100000:s,q[h1].b+q[h1].a-q[f].b-q[f].a,q[h5].b+q[h5].a-q[f].b-q[f].a};
}
int main(int argc,char**argv){
    if(argc!=4)return 2;
    const int offset=stoi(argv[2]),n=stoi(argv[3]);
    vector<Q> q(n);ifstream input(argv[1],ios::binary);input.seekg(int64_t(offset)*16);input.read(reinterpret_cast<char*>(q.data()),n*16LL);if(!input)return 3;
    hgaovl12::Evidence e;
    vector<int> fill,decisions;
    int64_t bucket=-1,last=INT64_MIN/2;int mid=0;
    for(int j=0;j<n;++j){
        int64_t t=q[j].t,b=t/30000;int m=q[j].b+q[j].a;
        bool a=b!=bucket,c=t-last>=15000&&(last<0||abs(m-mid)>=200);
        if(a)bucket=b;if(c){last=t;mid=m;}
        if(a||c){decisions.push_back(j);if(j+1<n)fill.push_back(j+1);}
    }
    // Test each native decision and its true next-received fill. Original
    // labels are released only at the strict witness. Delayed readers
    // emulate V12-V17 distinct maturity agendas; no candidate pruning.
    map<int,vector<int>> requests;
    for(int f:fill){
        requests[f].push_back(f); // deliberately partial, no cache
        for(int h:{30001,32000,35001,64001}){
            int j=lower_bound(q.begin()+f,q.end(),q[f].t+h,[](const Q&a,int64_t t){return a.t<t;})-q.begin();
            if(j<n)requests[j].push_back(f);
        }
    }
    int k=0;uint64_t paths=0,top=0,packet_fields=0,morph_fields=0,old_polls=0,new_polls=0;
    tlevidence::ProbeAgenda agenda;std::map<int,std::pair<int,int>> original;int id=0;
    for(int j=0;j<n;++j){
        e.begin(j,q[j].t);
        std::vector<int> expected;
        for(auto it=original.begin();it!=original.end();){
            ++old_polls;
            const int f=it->second.first;
            int& phase=it->second.second;
            bool due=false;
            if(j==f){due=true;phase=1;}
            if(j>f&&q[j].t>q[f].t+15000&&phase==1){due=true;phase=2;}
            bool done=j>f&&q[j].t>q[f].t+30000;
            if(done)due=true;
            if(due)expected.push_back(it->first);
            if(done)it=original.erase(it);else ++it;
        }
        const auto& actual=agenda.ready(q[j].t);
        if(expected!=actual)return 7;
        new_polls+=actual.size();
        for(int k:actual)if(original.count(k)&&original.at(k).first==j)agenda.filled(k,q[j].t,true);
        if(j+1<n&&binary_search(decisions.begin(),decisions.end(),j)){
            // Preserve overlapping independent clocks (separate IDs).
            agenda.expect_fill(id);original[id++]={j+1,0};
            if(j%13==0){agenda.expect_fill(id);original[id++]={j+1,0};}
        }
        auto it=requests.find(j);
        if(it!=requests.end())for(int f:it->second){
            SourceQuoteView v(q.data()+f-1,j-f+2);
            auto ref=hgaovl12::peak(v,1);
            auto got=e.path(v,1,f,j,hgaovl12::peak);
            if(ref.valid!=got.valid||ref.y[0]!=got.y[0]||ref.y[1]!=got.y[1])return 4;
            paths+=3;
            if(q[j].t>q[f].t+30000){
                auto w=e.packet(v,1,f,j);
                std::array<int32_t,8>a{};std::array<int32_t,12>b{};std::array<int32_t,15>c{};
                if(!aovl9_path_received(v.data(),v.size(),1,a.data())||!aovl10_path_received(v.data(),v.size(),1,b.data()))return 8;
                hgaovl12_ref::label_received(v.data(),v.size(),1,c.data());
                auto z=hgaovl16::label(v,1);
                std::array<int32_t,5>d={z.valid,z.b,z.s,z.be<0?-1:z.be+f-1,z.se<0?-1:z.se+f-1};
                if(a!=w.v9||b!=w.v10||c!=w.v12||d!=w.v16)return 9;
                array<float,24> v18{};array<int32_t,3> g={ref.valid,ref.y[0],ref.y[1]};
                hgaovl18_ref::labels(v,1,g,v18.data());
                if(memcmp(v18.data(),w.v18.data(),sizeof(v18))!=0||reference19(q.data(),j,f)!=w.v19)return 10;
                packet_fields+=69;
            }
        }
        // V15 on decision, V17 on next receipt, both exact same 84 coords.
        for(int d:{j,j-1}){
            if(d<0||!binary_search(decisions.begin(),decisions.end(),d))continue;
            SourceQuoteView v(q.data(),d+1);array<float,84>a{},b{};
            hgaovl15::feature(v,d,a.data());e.topology(v,d,d,b.data(),hgaovl15::feature);
            if(memcmp(a.data(),b.data(),sizeof(a))!=0)return 5;top+=84;
            if(d==j-1){
                array<float,96> a{},b{},c{};hgaovl18_ref::feature(v,d,a.data());
                e.morphology(v,d,d,b.data(),hgaovl18_ref::feature);e.morphology(v,d,d,c.data(),hgaovl18_ref::feature);
                if(memcmp(a.data(),b.data(),sizeof(a))||memcmp(a.data(),c.data(),sizeof(a)))return 11;
                morph_fields+=192;
            }
        }
    }
    // Separate replay instance must not accept old cached evidence.
    hgaovl12::Evidence fresh;fresh.begin(0,q.front().t);
    if(fresh.resident()!=0||fresh.topology_hits!=0||fresh.path_hits!=0)return 6;
    cout<<"{\"quotes\":"<<n<<",\"events\":"<<decisions.size()<<",\"exact_path_fields\":"<<paths
        <<",\"exact_topology_fields\":"<<top<<",\"path_hits\":"<<e.path_hits
        <<",\"path_scans\":"<<e.path_scans<<",\"partial_scans\":"<<e.partial_scans
        <<",\"topology_hits\":"<<e.topology_hits<<",\"topology_scans\":"<<e.topology_scans
        <<",\"peak_cache_resident\":"<<e.max_resident<<",\"evicted\":"<<e.expired<<",\"packet_fields\":"<<packet_fields<<",\"exact_morphology_fields\":"<<morph_fields<<",\"morphology_hits\":"<<e.morphology_hits<<",\"poll_reference\":"<<old_polls<<",\"poll_scheduled\":"<<new_polls<<"}\n";
}
