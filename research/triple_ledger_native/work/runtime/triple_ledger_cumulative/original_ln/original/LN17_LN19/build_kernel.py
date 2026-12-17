from pathlib import Path
s=Path('sync.cpp').read_text().replace('B=616','B=754')
s=s.replace('int dir=0,gd=0;', 'int dir=0,gd=0,zone=-1;double kernels[12]={};')
s=s.replace('dir=gd=0;return;}double dec=', 'dir=gd=0;zone=-1;fill(kernels,kernels+12,0.);return;}double dec=')
s=s.replace('last=t;\n if(!dir)', 'last=t;double fast=dec*dec*dec*dec;for(int j=0;j<6;j++){kernels[j]*=fast;kernels[j+6]*=dec;}int olddir=dir;I oldcross=cross;\n if(!dir)')
s=s.replace('cross=t;gstep=scale;}}','''cross=t;gstep=scale;}auto mark=[&](int kind,int side){if(!side)return;int j=kind*2+(side<0);kernels[j]+=1;kernels[j+6]+=1;};if(dir!=olddir&&olddir)mark(0,dir);if(cross!=oldcross)mark(1,gd);int nz=-1;if(prev>0&&dir){double r=ratio(p);double rr[]={.618,1.,1.272,1.618,2.,2.618};for(int j=0;j<6;j++)if(abs(r-rr[j])<=.065){nz=j;break;}}if(nz>=0&&nz!=zone)mark(2,dir);zone=nz;}''')
s=s.replace('z[3]=(pa-p)/a.step*(pb-p)/b.step;}}}};', '''z[3]=(pa-p)/a.step*(pb-p)/b.step;}}for(int i=0;i<8;i++){auto&a=s[i];float*z=x+616+12*i;for(int j=0;j<12;j++)z[j]=log1p(a.kernels[j]);}for(int i=0;i<7;i++){auto&a=s[i];auto&b=s[i+1];float*z=x+712+6*i;for(int j=0;j<3;j++){double af=a.kernels[2*j]-a.kernels[2*j+1],bf=b.kernels[2*j]-b.kernels[2*j+1],as=a.kernels[6+2*j]-a.kernels[7+2*j],bs=b.kernels[6+2*j]-b.kernels[7+2*j];z[2*j]=asinh(af*bs);z[2*j+1]=asinh(bf*as);}}}};''')
# only two new scoring models for resource bounded scans, prior is separately calibrated
s=s.replace('array<Forest,4> fs','array<Forest,2> fs').replace('if(argc!=7)','if(argc!=5)').replace('for(int j=0;j<4;j++)','for(int j=0;j<2;j++)').replace('float out[8]','float out[4]').replace('fwrite(r.out,4,8,stdout)','fwrite(r.out,4,4,stdout)')
Path('kernel.cpp').write_text(s)
