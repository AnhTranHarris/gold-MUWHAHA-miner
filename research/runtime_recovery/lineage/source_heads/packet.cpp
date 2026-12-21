// Source-owned scalar layout kernels. Explicit coordinates, not universal head.
#include <cmath>
#include <cstdint>
#include <algorithm>
template<class T>static inline float clean(T x){return std::isfinite(x)?static_cast<float>(x):0.f;}
extern "C" int v5_sequence_pack(const float*x,const float*seq,const int32_t*cols,float*out){
    for(int i=0;i<132;i++)out[i]=clean(x[cols[i]]);
    for(int i=0;i<210;i++)out[132+i]=clean(seq[i]);return 1;
}
extern "C" int v5_basis_pack(const double*r,double*out){
    out[0]=r[5];std::copy_n(r+8,13,out+1);std::copy_n(r,3,out+14);
    out[17]=r[4]-r[3];out[18]=r[7]-r[6];return 1;
}
extern "C" int v5_local_pack(const double*r,const double*seq,const int32_t*cols,double*out){
    v5_basis_pack(r,out);std::copy_n(r+21,8,out+19);
    for(int i=0;i<78;i++)out[27+i]=seq[cols[i]];return 1;
}
extern "C" int v6_feature_pack(const double*r,const float*x,const float*q,const float*d,float*out){
    int k=0;out[k++]=clean(r[5]);for(int i=6;i<21;i++)out[k++]=clean(r[i]);
    for(int i=0;i<5;i++)out[k++]=clean(r[i]);
    for(int i=21;i<29;i++)out[k++]=clean(r[i]);
    constexpr int old[]={0,1,6,8,9,10,11,14},cols[]={0,3,5,6,8,9,11,12,13,18,19,20,24,25};
    for(int a=0;a<12;a++)for(int b:old)out[k++]=clean(x[16*a+b]);
    for(int a=0;a<6;a++)for(int b:cols)out[k++]=clean(q[35*a+b]);
    for(int i=0;i<180;i++)out[k++]=clean(d[i]);
    return k==389;
}
extern "C" int v7_feature_pack(const double*r,const double*v,const float*g,float*out){
    int k=0;for(int i=443;i<455;i++)out[k++]=float(v[i]);
    for(int i=389;i<443;i++)out[k++]=float(v[i]);
    for(int i=0;i<192;i++)out[k++]=g[i];
    for(int i=21;i<29;i++)out[k++]=float(r[i]);
    for(int a:{10,6,14,11})for(int i=1;i<4;i++)out[k++]=float(v[460+4*a+i]);return k==278;
}
extern "C" int v8_feature_pack(const double*v6,const double*v7,const float*g,const int32_t*cols,float*out){
    for(int mode=0;mode<2;mode++){
        float*z=out+mode*187;int k=0;
        for(int i=0;i<72;i++)z[k++]=g[i];
        for(int i=0;i<96;i++)z[k++]=float(v7[66+cols[i]]);
        z[k++]=float(v6[444]);z[k++]=float(v6[445]);
        for(int i=0;i<14;i++)z[k++]=float(v7[278+14*mode+i]);
        for(int i=1;i<4;i++)z[k++]=float(v7[314+4*(12*mode+3)+i]);
        if(k!=187)return 0;
    }return 1;
}
extern "C" int v10_basis_input(const double*x,const float*g,const double*v9,const float*den,float*out){
    // One read of common V9/geometry/density coordinates, 2 separate V8 modes.
    for(int m=0;m<2;m++){
        float*z=out+178*m;int k=0;const double*a=x+211*m;
        for(int i=0;i<187;i+=3)z[k++]=float(a[i]);
        for(int i=168;i<187;i++)z[k++]=float(a[i]);
        for(int i=0;i<60;i++)z[k++]=g[i];
        for(int i=0;i<64;i+=2)z[k++]=float(v9[i]);
        for(int i=0;i<4;i++)z[k++]=den[i];
        if(k!=178)return 0;
    }return 1;
}
extern "C" int v10_basis_pack(const float*q,float*out){
    for(int m=0;m<2;m++){const float*z=q+178*m;float*d=out+393*m;d[0]=1.f;
        for(int i=0;i<178;i++){d[1+i]=z[i];d[179+i]=z[i]*z[i];}
        for(int i=0;i<36;i++)d[357+i]=z[142+i]*z[143];
    }return 1;
}
extern "C" int v11_analog_normalize(float*x){
    constexpr int lo[]={0,6,9,12},hi[]={6,9,12,14};
    for(int i=0;i<4;i++){float q=std::max(x[14+i],1e-12f);
        for(int k=lo[i];k<hi[i];k++)x[k]/=q;
    }return 1;
}
// R47: combine both V10 directional score families from three frozen
// coefficient products, one rank product and exact tree probabilities.
extern "C" int v10_score_owner(const float*z,const float*raw,const float*rank,const float*op,const float*geo,const float*den,const double*parent,const float*tree,const double*th,double*out){
    if(!z||!raw||!rank||!op||!geo||!den||!parent||!tree||!th||!out)return 0;
    for(int i=0;i<94;i++)out[i]=geo[i];for(int i=0;i<4;i++)out[94+i]=den[i];
    for(int m=0;m<2;m++){
        const float*r=raw+25*m,*rk=rank+2*m;const double*T=th+19*m;
        const float cov=tree[0],p=tree[1+m];double*o=out+98+563*m;
        for(int i=0;i<393;i++)o[i]=z[393*m+i];for(int i=0;i<25;i++)o[393+i]=r[i];o[418]=rk[0];o[419]=rk[1];o[420]=cov;o[421]=p;
        float h[16];for(int i=0;i<16;i++)h[i]=r[i];
        auto unit=[](float a){return std::min(1.f,std::max(0.f,a));};
        float pr[2],tail[2],cash[2],joint[2];
        for(int side=0;side<2;side++){float*b=h+8*side;
            b[0]=unit(b[0]);b[1]=std::min(b[0],unit(b[1]));b[2]=std::min(b[1],unit(b[2]));
            for(int i:{3,4,5,7})b[i]=unit(b[i]);
            pr[side]=b[0];tail[side]=.35f*b[0]+.20f*b[1]+.15f*b[2]+.12f*b[3]+.10f*b[4]+.08f*b[5];
            cash[side]=.30f*b[0]+.20f*b[1]+.16f*b[2]+.16f*b[3]+.12f*std::tanh(b[6])+.06f*b[7];
            joint[side]=.50f*tail[side]+.35f*cash[side]+.15f*unit(r[19+2*side]);
        }
        float adv=.5f*(pr[1]-pr[0])+.25f*std::tanh(h[14]-h[6])+.15f*(r[21]-r[19])+.10f*(r[24]-r[23]);
        float d=.70f*std::tanh(float(parent[2*m+1])*3.f)+.30f*adv,g0=std::tanh(std::max(0.f,r[16])),g1=std::tanh(r[17]),g2=std::tanh(r[18]);
        for(int k=0;k<15;k++){float*v=(k==0||k==2||k==3)?tail:(k==1||k==9||k==11||k==14)?cash:joint;float w=k==8?.25f:.32f;
            double*q=o+422+8*k;
            for(int s=0;s<2;s++){float a=(1-w)*op[s]+w*v[s];
                if(k==9||k==10||k==14)a*=.80f+.20f*cov;
                else if(k==11)a+=.10f*rk[s];
                else if(k==12||k==13)a=a*(.82f+.18f*cov)+.075f*rk[s];
                q[s]=a;
            }
            q[2]=pr[0];q[3]=pr[1];q[4]=d;q[5]=g0;q[6]=g1;q[7]=g2;
        }
        for(int i=0;i<19;i++)o[542+i]=T[i];
        int base=parent[2*m]>=0?int(parent[2*m]):parent[2*m+1]>0;
        if(base<0||base>1)return 0;
        o[561]=p>T[14+base]?1-base:base;o[562]=p>T[16+base]?1-base:base;
    }return 1;
}
// V6 output assembly preserves the fixed 389+54+12+5 schema. Group keys
// remain separate, including hour/session, activity and head agreement.
extern "C" int v6_score_owner(const double*raw,const float*features,const float*stream,const float*aa,const float*vv,const double*context,const int*grp,double*out){
    for(int i=0;i<389;i++)out[i]=features[i];
    for(int i=0;i<54;i++)out[389+i]=stream[i];
    float p[12];p[0]=float(raw[5]);p[1]=float(raw[6]);p[2]=float(raw[7]);
    auto unit=[](float a){return std::min(.99f,std::max(.01f,a));};
    p[3]=unit(aa[0]);p[4]=unit(aa[2]);p[5]=aa[1];p[6]=aa[3];p[7]=unit(vv[0]);p[8]=unit(vv[1]);p[9]=float(context[0]);p[10]=float(raw[0]);p[11]=float(raw[1]);
    for(int i=0;i<12;i++)out[443+i]=p[i];
    int vol=grp[0],tr=grp[1],cluster=grp[2],hour=int(raw[29]);
    out[455]=0;out[456]=1+(hour/4)*9+vol*3+tr;out[457]=55+cluster;
    out[458]=119+vol*16+(p[0]>.5f)*8+(p[9]>.5f)*4+(p[10]>.5f)*2+(p[11]>.5f);
    out[459]=167+(hour/4)*16+(p[0]>.5f)*8+(p[3]>p[4])*4+(p[5]>p[6])*2+(p[7]>p[8]);return out[459]<263;
}
// V7 retains narrow and broad score banks, all four distinct soft membership
// coordinates and their chronological policy output.
extern "C" int v7_score_owner(const float*x,const float*p,const double*local,const double*g,const double*trees,const float*o,const int*idx,const float*w,double*out){
    for(int i=0;i<278;i++)out[i]=x[i];for(int i=0;i<14;i++)out[278+i]=p[i];
    float q[14]={};int bs=int(o[8*4]>=0?o[8*4]:o[8*4+1]>0);
    for(int k=0;k<2;k++){const double*z=local+6*k;const double*b=g+6*k;
        q[k]=float((z[1]+50*b[1]/b[0])/(z[0]+50));q[2+k]=float((z[2]+50*b[2]/b[0])/(z[0]+50));q[4+k]=float((z[4]+80*b[4]/b[3])/(z[3]+80));
    }
    q[8]=float(trees[0]);q[9]=float(trees[1]);q[6]=q[1-bs]-q[bs];q[7]=q[3-bs]-q[2+bs];
    const int order[4]={8,10,14,11};for(int k=0;k<4;k++)q[10+k]=o[4*order[k]+1];
    for(int i=0;i<14;i++)out[292+i]=q[i];
    int ids[4]={0,1,2,3};std::sort(ids,ids+4,[&](int a,int b){return idx[a]<idx[b];});
    for(int i=0;i<4;i++){out[306+i]=idx[ids[i]];out[310+i]=w[ids[i]];}return 1;
}
// V8 distinct mode score owner: identical independent opportunity/robustness
// weights, separate thresholds and two directional authority modes.
extern "C" int v8_score_owner(const float*x,const float*pred,const float*rob,const float*parent,const float*op,const double*q,const double*th,const int*month,double*out){
    const int m=*month;int s=parent[0]>=0?int(parent[0]):parent[1]>0;
    if(s<0||s>1)return 0;
    for(int i=0;i<187;i++)out[i]=x[i];
    for(int i=0;i<12;i++)out[187+i]=pred[i];
    for(int i=0;i<4;i++)out[199+i]=rob[i];
    out[203]=.55f*rob[0]+.45f*rob[1]+.10f*rob[2];
    out[204]=.45f*rob[0]+.35f*rob[1]+.15f*rob[2]+.20f*rob[3];
    if(m==1){out[205]=out[206]=parent[1];out[207]=out[208]=parent[0];out[209]=out[210]=0;}
    else {
        // Opportunity projection uses the inherited float64 coefficient bank.
        int sd=std::abs(q[1]-q[0])>.045?int(q[1]>q[0]):s;
        out[205]=.60f*op[s]+.40*q[s];out[206]=.35f*op[sd]+.65*q[sd];
        out[207]=s;out[208]=sd;out[209]=th[0];out[210]=th[1];
    }return 1;
}
// V5 contextual interaction coordinates and named authority packet.
// Online likelihood is evaluated once by the existing finite adaptive owner,
// not by this pure projection.
extern "C" int v5_context_owner(const double*z,const double*c,double*out){
    for(int i=0;i<19;i++)out[i]=z[i];for(int i=0;i<8;i++)out[19+i]=c[i];
    for(int i=0;i<19;i++)for(int j=0;j<4;j++)out[27+4*i+j]=z[i]*c[j];return 1;
}
extern "C" int v5_authority_owner(const float*X,const double*raw,const double*z,const double*pr,const double*pred,const double*th,double*out){
    for(int i=0;i<342;i++)out[i]=X[i];for(int i=0;i<30;i++)out[342+i]=raw[i];
    for(int i=0;i<19;i++){out[372+i]=z[i];out[391+i]=pr[i];}
    out[410]=pred[0];
    double*prob=out+411;prob[0]=raw[5];prob[1]=raw[0];prob[2]=raw[1];prob[3]=raw[2];prob[4]=.5*raw[0]+.25*raw[1]+.25*raw[2];prob[5]=pred[1];prob[6]=pred[2];prob[7]=pred[3];prob[8]=.5*pred[2]+.5*pred[3];
    double*dirs=out+420,*opp=out+432;for(int i=0;i<9;i++){dirs[i]=prob[i]>.5;opp[i]=raw[6+int(dirs[0])];}
    int indices[]={6,8,4};for(int j=0;j<3;j++){int d=int(dirs[indices[j]]);dirs[9+j]=d;opp[9+j]=.6*raw[6+d]+.4*raw[3+d];}
    for(int i=0;i<12;i++)for(int j=0;j<4;j++)out[444+4*i+j]=opp[i]>=th[4*i+j];return 1;
}
extern "C" int v5_local_owner(const double*X,const double*raw,const double*pred,const double*th,double*out){
    for(int i=0;i<106;i++)out[i]=X[i];out[106]=pred[0];
    for(int i=0;i<12;i++)out[107+i]=pred[1+i];
    auto delta=[](const double*p){return .65*(p[2]-p[0])+.35*(p[3]-p[1]);};
    int side=raw[5]>.5;double d2=delta(pred+9),opp=raw[6+side];
    out[119]=side;out[120]=delta(pred+1)>0;out[121]=delta(pred+5)>0;out[122]=d2>0;out[123]=d2+.35*(pred[13]-.5)>0;out[124]=opp;
    for(int i=0;i<4;i++)out[125+i]=opp>=th[i];return 1;
}
