from pathlib import Path
s=Path('parent_grid.cpp').read_text().replace('B=416','B=616')
insert=r'''struct Swing {
 I h,last=-1,turn=-1,cross=-1;double start=0,extreme=0,prev=0,prevsign=0,step=10,anchor=0,gstep=10,net=0,travel=0,rate=0;int dir=0,gd=0;
 Swing(I v):h(v){}
 void push(I t,double p,double range,bool fresh){double scale=max(10.,range*.22);if(fresh||last<0){last=turn=cross=t;start=extreme=anchor=p;prev=prevsign=net=travel=rate=0;step=gstep=scale;dir=gd=0;return;}double dec=exp(-double(t-last)/h);net*=dec;travel*=dec;rate*=dec;last=t;
 if(!dir){if(abs(p-start)>=step){dir=p>start?1:-1;extreme=p;turn=t;step=scale;}}
 else if(dir*(p-extreme)>0)extreme=p;
 else if(dir*(extreme-p)>=step){prev=abs(extreme-start);prevsign=dir;start=extreme;extreme=p;dir=-dir;turn=t;step=scale;rate+=1;}
 double z=(p-anchor)/gstep;int n=z>=1?int(floor(z)):z<=-1?int(ceil(z)):0;if(n){anchor+=n*gstep;net+=n;travel+=abs(n);gd=n>0?1:-1;cross=t;gstep=scale;}}
 double ratio(double p)const{return dir?(dir*(p-start)/max(step,prev)):0.;}
 double retr(double p)const{return dir?dir*(extreme-p)/max(step,abs(extreme-start)):0.;}
 double level(double p,const double* rr,int n,bool extension)const{if(!dir||prev<=0)return 0.;double v=extension?ratio(p):retr(p),best=1e9;for(int i=0;i<n;i++)if(abs(v-rr[i])<abs(best))best=v-rr[i];return best;}
 double target(double p,const double* rr,int n)const{if(!dir||prev<=0)return p;double v=ratio(p),r=rr[0];for(int i=1;i<n;i++)if(abs(v-rr[i])<abs(v-r))r=rr[i];return start+dir*r*max(step,prev);}
 void feat(I t,double p,float*x)const{x[0]=dir;x[1]=ratio(p);x[2]=retr(p);x[3]=prevsign;x[4]=prev/step;x[5]=log1p(double(t-turn)/1000);x[6]=gd;x[7]=(p-anchor)/gstep;x[8]=net/(1+travel);x[9]=log1p(rate);}
};
'''
s=s.replace('struct Market{',insert+'struct Market{')
s=s.replace('I last=-1;double p=0;C c;void push','array<Swing,8> s{Swing(5000),Swing(10000),Swing(15000),Swing(20000),Swing(30000),Swing(45000),Swing(60000),Swing(180000)};I last=-1;double p=0;C c;void push')
s=s.replace('l[i].push(t,v,w[i].atr,reset);','l[i].push(t,v,w[i].atr,reset);s[i].push(t,v,w[i].hi.front().second-w[i].lo.front().second,reset);')
s=s.replace('l[i].feat(t,p,x+320+12*i);}}};',r'''l[i].feat(t,p,x+320+12*i);s[i].feat(t,p,x+416+10*i);}for(int i=0;i<7;i++){auto&a=s[i];auto&b=s[i+1];float*z=x+496+8*i;z[0]=a.dir*b.dir;z[1]=a.gd*b.gd;z[2]=a.dir*b.gd;z[3]=a.ratio(p)-b.ratio(p);z[4]=a.retr(p)-b.retr(p);z[5]=asinh(double(a.turn-b.turn)/1000);z[6]=asinh(double(a.cross-b.cross)/1000);z[7]=a.net/(1+a.travel)*b.net/(1+b.travel);}const double fib[]={.618,1.,1.272,1.618,2.,2.618},uni[]={.5,1.,1.5,2.,2.5,3.},fr[]={.236,.382,.5,.618,.786},ur[]={.2,.4,.5,.6,.8};for(int kind=0;kind<2;kind++){const double*rr=kind?uni:fib;const double*rt=kind?ur:fr;for(int i=0;i<8;i++){auto&a=s[i];auto&b=s[min(i+1,7)];float*z=x+552+32*kind+4*i;z[0]=a.level(p,rr,6,true);z[1]=a.level(p,rt,5,false);double pa=a.target(p,rr,6),pb=b.target(p,rr,6);z[2]=(pa-pb)/max(a.step,b.step);z[3]=(pa-p)/a.step*(pb-p)/b.step;}}}};''')
a=s.index('if(train){ // future paths');b=s.index('if(!read(q))',a);s=s[:a]+s[b:]
a=s.index('Pending p{};');b=s.index('}else{Row r;',a);s=s[:a]+'''if(sampled++%8)continue;TrainRow p{};p.y=label;p.w=w;p.on=fx<ts.size()&&ts[fx].t<=t+5000;market.feat(t,p.x);fwrite(&p,sizeof(p),1,stdout);'''+s[b:]
Path('sync.cpp').write_text(s)
