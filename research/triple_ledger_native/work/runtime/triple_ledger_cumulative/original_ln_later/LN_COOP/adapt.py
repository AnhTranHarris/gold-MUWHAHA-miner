from pathlib import Path
import re
p=Path(__file__).parent
for v,n in [('16','grid'),('19','graph'),('21','micro'),('25','traj')]:
 f=p/v/(n+'.cpp');s=f.read_text(); var='gz' if v=='25' else 'z'; pat=rf'gzFile {var}=gzopen\(argv\[1\],"rb"\);.*?return true;\}};'
 rep='FILE* input=fopen(argv[1],"rb");if(!input)return 4;setvbuf(input,nullptr,_IOFBF,1<<20);'+('Q q,last;' if v!='25' else '')+'auto read=[&](Q&k){static_assert(sizeof(Q)==16);if(fread(&k,16,1,input)!=1)return false;if(k.b<=0||k.a<k.b)throw runtime_error("bad quote");return true;};'
 s,c=re.subn(pat,rep,s,count=1,flags=re.S);assert c==1,v
 s=s.replace(f'gzclose({var})!=Z_OK','ferror(input)||fclose(input)!=0').replace('num_threads(4)','num_threads(1)')
 if v=='16':s=s.replace('for(int j=0;j<4;j++){fs[j].score(r.x,p);','for(int j=0;j<4;j++){if(j!=2){r.out[2*j]=r.out[2*j+1]=0;continue;}fs[j].score(r.x,p);')
 if v=='19':s=s.replace('for(int j=0;j<2;j++){fs[j].score(r.x,p);','for(int j=0;j<2;j++){if(j!=1){r.out[2*j]=r.out[2*j+1]=0;continue;}fs[j].score(r.x,p);')
 if v=='21':s=s.replace('for(int j=0;j<2;j++){models[j].score(r.micro,p,v);','for(int j=0;j<2;j++){if(j!=1){r.out[2+2*j]=r.out[2+2*j+1]=0;continue;}models[j].score(r.micro,p,v);')
 (p/v/(n+'_binary.cpp')).write_text(s)
