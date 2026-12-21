#define _GNU_SOURCE
#include <stdint.h>
#include <signal.h>
#include <sys/time.h>
#include <sys/ucontext.h>
#include <time.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <errno.h>
#include <stdlib.h>
enum { CAPACITY=500000 };
static uintptr_t ips[CAPACITY];
static volatile sig_atomic_t count=0, dropped=0, enabled=0;
static struct sigaction previous;
static struct itimerval old_timer;
static int started=0;
static uint64_t cpu_ns=0, wall_ns=0, start_cpu=0, start_wall=0;
static uint64_t ns(clockid_t id){struct timespec t;clock_gettime(id,&t);return (uint64_t)t.tv_sec*1000000000ULL+t.tv_nsec;}
static void capture(int signum, siginfo_t* info, void *context){
 (void)signum;(void)info;
 if(!enabled)return;
 int i=count;
 if(i>=CAPACITY){dropped++;return;}
 ucontext_t *c=(ucontext_t*)context;
 ips[i]=c->uc_mcontext.gregs[REG_RIP];count=i+1;
}
int audit_prof_start(int us){
 if(started||us<100)return 0;
 struct sigaction a;memset(&a,0,sizeof(a));a.sa_sigaction=capture;a.sa_flags=SA_SIGINFO|SA_RESTART;
 sigemptyset(&a.sa_mask);
 if(sigaction(SIGPROF,&a,&previous))return 0;
 struct itimerval t={{us/1000000,us%1000000},{us/1000000,us%1000000}};
 if(setitimer(ITIMER_PROF,&t,&old_timer)){sigaction(SIGPROF,&previous,0);return 0;}
 started=1;return 1;
}
void audit_prof_gate(int on){
 if(on){start_cpu=ns(CLOCK_PROCESS_CPUTIME_ID);start_wall=ns(CLOCK_MONOTONIC);enabled=1;}
 else{enabled=0;cpu_ns+=ns(CLOCK_PROCESS_CPUTIME_ID)-start_cpu;wall_ns+=ns(CLOCK_MONOTONIC)-start_wall;}
}
int audit_prof_finish(const char* prefix){
 if(!started||enabled)return 0;
 struct itimerval z={0};setitimer(ITIMER_PROF,&z,0);sigaction(SIGPROF,&previous,0);setitimer(ITIMER_PROF,&old_timer,0);
 char path[4096];snprintf(path,sizeof(path),"%s.ips",prefix);FILE *f=fopen(path,"wb");if(!f)return 0;
 int ok=fwrite(ips,sizeof(*ips),count,f)==(size_t)count;ok&=!fclose(f);
 snprintf(path,sizeof(path),"%s.maps",prefix);f=fopen(path,"w");FILE *m=fopen("/proc/self/maps","r");if(!f||!m)return 0;
 char b[8192];while(fgets(b,sizeof b,m))fputs(b,f);fclose(m);ok&=!fclose(f);
 snprintf(path,sizeof(path),"%s.json",prefix);f=fopen(path,"w");if(!f)return 0;
 fprintf(f,"{\"samples\":%d,\"dropped\":%d,\"cpu_ns\":%llu,\"wall_ns\":%llu}\n",count,dropped,(unsigned long long)cpu_ns,(unsigned long long)wall_ns);
 ok&=!fclose(f);started=0;return ok;
}
