from pathlib import Path
s=Path('../ln13/fast.cpp').read_text().split('int main(')[0]
s=s.replace('constexpr int G=32,F=88,B=112;','constexpr int G=64,F=176,B=288;')
s=s.replace('float*g,float*f,float*b)', 'float*g,float*f,float*b,float*k)')
# Fibonacci retracement orientation determined by observed extreme order; volatility grid anchored to causal time-weighted mean.
s=s.replace('b[5]=(p-pc)/vol;', '''b[5]=(p-pc)/vol;
  bool rising=lo.front().first<hi.front().first;double u=(p-ll)/max(1.,rng),re=rising?1-u:u;
  k[0]=rising?1:-1;k[1]=re;k[2]=log1p(double(t-hi.front().first)/1000);k[3]=log1p(double(t-lo.front().first)/1000);
  double best=2;for(double ratio:{.236,.382,.5,.618,.786,1.,1.272,1.618})if(abs(re-ratio)<abs(best))best=re-ratio;
  k[4]=best;k[5]=(re-.618)*rng/scale;k[6]=(re-.382)*rng/scale;
  double step=max(10.,max(2*sqrt(var),.5*scale));double z=(p-tw)/step;double cell=floor(z);k[7]=z;k[8]=z-cell-.5;k[9]=(p-qm)/step;k[10]=effi*(z-cell-.5);k[11]=log1p(step);''')
# B = 8*(8+14+6+12)=320 actually
s=s.replace('B=288','B=320').replace('array<Window,4>w{Window(5000),Window(15000),Window(30000),Window(60000)}','array<Window,8>w{Window(5000),Window(10000),Window(15000),Window(20000),Window(30000),Window(45000),Window(60000),Window(180000)}').replace('t-last>120000','t-last>360000').replace('for(int i=0;i<4;i++)w[i].feat(t,p,c,x+8*i,x+G+14*i,x+F+6*i);','for(int i=0;i<8;i++)w[i].feat(t,p,c,x+8*i,x+G+14*i,x+F+6*i,x+224+12*i);')
Path('scanner.cpp').write_text(s)
