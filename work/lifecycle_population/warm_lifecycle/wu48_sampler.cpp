// Engineering-only native instruction sampling. No callbacks or trading-state changes.
#include <signal.h>
#include <sys/time.h>
#include <ucontext.h>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <unistd.h>
#include <fcntl.h>
static uintptr_t ips[1000000]; static volatile sig_atomic_t cnt;
static struct sigaction oldsa{};static struct itimerval oldit{};
static void sample(int, siginfo_t*, void* p){
 auto *u=(ucontext_t*)p;int n=cnt;
 if(n<1000000){ips[n]=uintptr_t(u->uc_mcontext.gregs[REG_RIP]);cnt=n+1;}
}
extern "C" int tl_sample_start(){
 struct sigaction sa{}; sa.sa_sigaction=sample; sa.sa_flags=SA_SIGINFO|SA_RESTART;sigemptyset(&sa.sa_mask);cnt=0;
 if(sigaction(SIGPROF,&sa,&oldsa))return 0;
 struct itimerval v{};v.it_interval.tv_usec=1000;v.it_value=v.it_interval;
 return setitimer(ITIMER_PROF,&v,&oldit)==0;
}
extern "C" int tl_sample_end(const char* path){
 struct itimerval v{};setitimer(ITIMER_PROF,&v,nullptr);
 sigaction(SIGPROF,&oldsa,nullptr);setitimer(ITIMER_PROF,&oldit,nullptr);
 FILE*f=fopen(path,"wb");if(!f)return 0; int n=cnt;
 int ok=fwrite(ips,sizeof(uintptr_t),n,f)==size_t(n);fclose(f);return ok?n:-1;
}
