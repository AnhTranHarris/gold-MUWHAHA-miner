#define _GNU_SOURCE
#include <stdint.h>
#include <signal.h>
#include <sys/time.h>
#include <ucontext.h>
#include <unistd.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdatomic.h>
#include <string.h>
static uintptr_t ips[1000000];
static _Atomic unsigned count;
static struct sigaction prior;
static struct itimerval previous;
static int running;
static void sample(int sig,siginfo_t *si,void *u) {
 (void)sig;(void)si;unsigned n=atomic_fetch_add_explicit(&count,1,memory_order_relaxed);
 if(n<sizeof(ips)/sizeof(ips[0]))ips[n]=((ucontext_t*)u)->uc_mcontext.gregs[REG_RIP];
}
int tl_profile_start(void) {
 if(running)return 0;
 struct sigaction act;memset(&act,0,sizeof(act));act.sa_sigaction=sample;act.sa_flags=SA_SIGINFO|SA_RESTART;sigemptyset(&act.sa_mask);
 if(getitimer(ITIMER_PROF,&previous)||previous.it_value.tv_sec||previous.it_value.tv_usec)return -1;
 if(sigaction(SIGPROF,&act,&prior))return -2;
 atomic_store(&count,0);struct itimerval timer={{0,2000},{0,2000}};
 if(setitimer(ITIMER_PROF,&timer,0)){sigaction(SIGPROF,&prior,0);return -3;}running=1;return 1;
}
int tl_profile_stop(const char* filename) {
 if(!running)return 0;struct itimerval zero={0};setitimer(ITIMER_PROF,&zero,0);running=0;
 sigaction(SIGPROF,&prior,0);unsigned n=atomic_load(&count);if(n>1000000)n=1000000;
 FILE*f=fopen(filename,"w");if(!f)return -1;FILE*m=fopen("/proc/self/maps","r");if(!m)return -2;
 char buf[4096];while(fgets(buf,sizeof(buf),m))fputs(buf,f);fclose(m);fprintf(f,"---SAMPLES--- %u\n",n);
 for(unsigned j=0;j<n;j++)fprintf(f,"%lx\n",(unsigned long)ips[j]);fclose(f);return n;
}
