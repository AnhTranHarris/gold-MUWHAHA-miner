#include <signal.h>
#include <sys/time.h>
#include <ucontext.h>
#include <cstdint>
#include <cstdio>
#include <dlfcn.h>
#include <cstdlib>
namespace {
constexpr unsigned N=1000000;
uintptr_t pcs[N];
volatile sig_atomic_t count=0;
struct sigaction previous{};
void handler(int,siginfo_t*,void* u){
 const auto p=static_cast<ucontext_t*>(u);unsigned i=count;
 if(i<N){pcs[i]=p->uc_mcontext.gregs[REG_RIP];count=i+1;}
}
}
extern "C" int sample_init(){
 struct sigaction a{};a.sa_sigaction=handler;a.sa_flags=SA_SIGINFO|SA_RESTART;sigemptyset(&a.sa_mask);
 return sigaction(SIGPROF,&a,&previous)==0;
}
extern "C" int sample_on(){itimerval t{};t.it_value.tv_usec=1000;t.it_interval=t.it_value;return setitimer(ITIMER_PROF,&t,nullptr)==0;}
extern "C" int sample_off(){itimerval t{};return setitimer(ITIMER_PROF,&t,nullptr)==0;}
extern "C" void sample_dump(const char* path){
 sample_off();auto f=fopen(path,"w");if(!f)return;
 for(int i=0;i<count;i++){Dl_info d{};if(dladdr((void*)pcs[i],&d)){fprintf(f,"%s\t%llx\t%s\n",d.dli_fname,(unsigned long long)(pcs[i]-(uintptr_t)d.dli_fbase),d.dli_sname?d.dli_sname:"");}else fprintf(f,"unknown\t%llx\t\n",(unsigned long long)pcs[i]);}
 fclose(f);sigaction(SIGPROF,&previous,nullptr);
}
