from pathlib import Path
s=Path('scanner.cpp').read_text().split('struct TrainRow')[0].replace('B=320','B=416')
idx=s.index('struct Market')
s=s[:idx]+'''struct Lattice {
 I h,last=-1,cross=-1,flip=-1; double anchor=0,step=10,runstart=0,prior=0,net=0,travel=0,reversal=0;int dir=0,run=0;
 Lattice(I k):h(k){}
 void reset(I t,double p,double vol){last=cross=flip=t;anchor=runstart=p;step=max(10.,.35*vol);prior=net=travel=reversal=0;dir=run=0;}
 void push(I t,double p,double vol,bool fresh){if(fresh||last<0){reset(t,p,vol);return;}double dec=exp(-double(t-last)/h);net*=dec;travel*=dec;reversal*=dec;last=t;double d=(p-anchor)/step;int n=d>=1?int(floor(d)):d<=-1?int(ceil(d)):0;if(!n)return;int sign=n>0?1:-1;double old=anchor;anchor+=n*step;net+=n;travel+=abs(n);if(sign!=dir){if(dir){prior=abs(old-runstart);reversal+=1;flip=t;}runstart=old;run=0;dir=sign;}run+=abs(n);cross=t;step=max(10.,.35*vol);}
 void feat(I t,double p,float*x){double z=(p-anchor)/step,leg=abs(p-runstart)/max(step,prior),best=10.;for(double r:{1.,1.272,1.618,2.618})if(abs(leg-r)<abs(best))best=leg-r;x[0]=z;x[1]=log1p(double(t-cross)/1000);x[2]=dir*log1p(run);x[3]=net/(1+travel);x[4]=log1p(travel);x[5]=log1p(reversal);x[6]=prior/step;x[7]=leg;x[8]=best;x[9]=log1p(double(t-flip)/1000);x[10]=log1p(step);x[11]=dir*z;}
};
'''+s[idx:]
s=s.replace('I last=-1;double p=0;C c;void push', 'array<Lattice,8>l{Lattice(5000),Lattice(10000),Lattice(15000),Lattice(20000),Lattice(30000),Lattice(45000),Lattice(60000),Lattice(180000)};I last=-1;double p=0;C c;void push')
s=s.replace('for(auto&z:w)z.push(t,v,dt,c);p=v;', 'for(int i=0;i<8;i++){w[i].push(t,v,dt,c);l[i].push(t,v,w[i].atr,reset);}p=v;')
s=s.replace('for(int i=0;i<8;i++)w[i].feat(t,p,c,x+8*i,x+G+14*i,x+F+6*i,x+224+12*i);','for(int i=0;i<8;i++){w[i].feat(t,p,c,x+8*i,x+G+14*i,x+F+6*i,x+224+12*i);l[i].feat(t,p,x+320+12*i);}')
main=Path('scanner.cpp').read_text().split('struct TrainRow')[1];main='struct TrainRow'+main
main=main.replace('array<Forest,5>','array<Forest,4>').replace('if(argc!=8)','if(argc!=7)').replace('for(int j=0;j<5;j++)','for(int j=0;j<4;j++)')
a=main.index('double p[3];fs[0].score');b=main.index('}for(auto&r:batch)',a)
main=main[:a]+'double p[3];for(int j=0;j<4;j++){fs[j].score(r.x,p);r.out[2*j]=p[1];r.out[2*j+1]=p[2];}'+main[b:]
Path('grid.cpp').write_text(s+main)
