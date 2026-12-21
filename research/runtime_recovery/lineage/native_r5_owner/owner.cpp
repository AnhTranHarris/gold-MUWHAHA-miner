#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <initializer_list>
struct Quote {int64_t t;int32_t b,a;};
static_assert(sizeof(Quote)==16);
static float clip(float x,float l=-6.f,float h=6.f){return std::min(std::max(x,l),h);}
static float logistic(float x){return 1.f/(1.f+std::exp(-x));}
static float dot(const float*x,const float*w,int n){
    // Independent uncontracted accumulators; fixed, deterministic reduction.
    float a[8]={};for(int i=0;i<n;i++)a[i%8]+=x[i]*w[i];
    return ((a[0]+a[1])+(a[2]+a[3]))+((a[4]+a[5])+(a[6]+a[7]));
}
static void modes(const float*h,float*m){
    float a=h[0],b=h[1],c=h[2],d=h[3];m[0]=a;m[1]=b;
    m[2]=.6f*a+.25f*b+.15f*c;m[3]=c;m[4]=.55f*c+.45f*(d+1.f)/2.f;
    m[5]=.4f*a+.2f*b+.25f*c+.15f*(d+1.f)/2.f;
}
extern "C" int r5_pair(const Quote*q,int n,const float*x,const int*ix,const float*wa,const float*wb,const int*choice,float*A,float*B){
    if(!q||!x||!ix||!wa||!wb||!choice||!A||!B||n<1)return 0;
    int d=n-1;float sp=std::max(1.f,x[225]),up[12],dn[12],scale[12],r[12],vol[12],asym[12],eff[12],pos[12];
    for(int i=0;i<12;i++){const float*z=x+16*i;
        up[i]=std::expm1(std::min(z[2],25.f))+std::expm1(std::min(z[4],25.f));
        dn[i]=std::expm1(std::min(z[3],25.f))+std::expm1(std::min(z[5],25.f));
        scale[i]=std::sqrt(up[i]+dn[i])+sp+2; r[i]=-(z[0]+z[1])/scale[i];
        vol[i]=std::log1p(std::sqrt(up[i]+dn[i])/(sp+2));
        asym[i]=(up[i]-dn[i])/(up[i]+dn[i]+1);eff[i]=-(z[6]+z[7])/2;pos[i]=(z[8]+z[9])/2;
    }
    auto mid=[&](int lag){auto &v=q[std::max(0,d-lag)];return (double(float(v.b))+v.a)/2.;};
    auto spread=[&](int lag){auto &v=q[std::max(0,d-lag)];return int64_t(v.a)-v.b;};
    double ret[7],spr[7],acc[3];int lags[]={1,2,4,8,16,32,64};
    const double now=mid(0);
    for(int i=0;i<7;i++){int lag=lags[i];ret[i]=(now-mid(lag))/(sp+std::sqrt(double(lag))*4);spr[i]=double(spread(0)-spread(lag))/double(sp+2);}
    for(int i=0;i<3;i++){int lag=4<<(2*i);acc[i]=(now-2*mid(lag/2)+mid(lag))/(sp+std::sqrt(double(lag))*4);}
    float path[2][5]={};for(int k=0;k<2;k++){
        int w=k?32:8;float &area=path[k][0],&b=path[k][1],&a=path[k][2];int64_t last=0;
        for(int j=w;j;j--){const auto&p=q[std::max(0,d-j)];const auto&i=q[std::max(0,d-j+1)];
            int64_t db=int64_t(i.b)-p.b,da=int64_t(i.a)-p.a;
            area=float(double(area)+(double(b)*da-double(a)*db));b=float(double(b)+db);a=float(double(a)+da);
            int64_t step=db+da;if(step>0&&last<0)path[k][3]++;if(step<0&&last>0)path[k][4]++;if(step)last=step;
        }
    }
    int pairs[][2]={{0,2},{1,4},{2,6},{4,7},{6,9},{8,11}};
    for(int s=0;s<2;s++){float sign=s?-1.f:1.f;float*z=B+s*180;int k=0;
        auto put=[&](float v){z[k++]=clip(v);};put(1);
        for(int i=0;i<12;i++){float re=sign*r[i],p=s?pos[i]:1-pos[i],a=sign*asym[i];
            put(re);put(sign*eff[i]);put(p);put(a);put(sign*x[16*i+12]);put(vol[i]);put(std::max(re,0.f)*p);put(re*a);}
        for(auto&p:pairs){int i=p[0],j=p[1];float c=sign*(r[j]-r[i]);put(c);put(c*(s?pos[j]:1-pos[j]));put(r[i]*r[j]);put(vol[i]-vol[j]);}
        for(int i=0;i<4;i++){int j=192+5*i;float den=sp+20*(1<<i);put(sign*x[j]);put(sign*x[j+1]/den);put(sign*x[j+2]/den);put(x[j+3]/10);}
        put(std::log1p(sp)/4);put(x[223]);put(x[224]);put(x[226]/8);
        for(int i=0;i<7;i++){put(float(sign*ret[i]));put(float(spr[i]));put(float(ret[i]*r[2]));}
        for(int i=0;i<3;i++){double a=sign*acc[i];put(float(a));put(float(std::max(a,0.)*std::max(sign*r[2],0.f)));}
        for(int i=0;i<2;i++){int w=i?32:8;float den=sp+4*std::sqrt(float(w));auto*p=path[i];put(sign*p[0]/(den*den));put(p[3+s]/w);put(sign*(p[1]+p[2])/den);}
        for(int i=0;i<2;i++){int j=213+5*i;put(std::asinh(x[j]/100));put(x[j+1]);put(x[j+4]);}
        if(k!=180)return 0;
        float*y=A+s*101;for(int i=0;i<101;i++)y[i]=z[ix[i]];
        for(int h=0;h<4;h++){A[202+s*4+h]=dot(y,wa+(s*4+h)*101,101);B[360+s*4+h]=dot(z,wb+(s*4+h)*180,180);}
        modes(A+202+4*s,A+210+6*s);modes(B+360+4*s,B+368+6*s);
    }
    A[222]=A[216]>A[210];A[223]=A[216+choice[1]]>A[210+choice[0]];
    B[380]=B[374]>B[368];B[381]=B[375]>B[369];B[382]=B[377]>B[371];return 1;
}
extern "C" int r5_cde(const float*x,const float*base,const float*p,const float*w,const float*cfg,const int*choice,const double*th,float*out){
    if(!x||!base||!p||!w||!cfg||!choice||!th||!out)return 0;
    float c0=base[368+choice[0]],c1=base[374+choice[1]];
    out[0]=c0;out[1]=c1;out[2]=c1>c0;out[3]=0;out[4]=(1-cfg[1])*(p[1]-p[0])+cfg[1]*cfg[2]*(c1-c0);out[5]=out[4]>0;
    float vol=std::log1p(std::sqrt(((std::expm1(std::min(x[34],25.f))+std::expm1(std::min(x[35],25.f)))+std::expm1(std::min(x[36],25.f)))+std::expm1(std::min(x[37],25.f)))/(x[225]+2));
    float h=logistic(2*(vol-cfg[0]));
    double scores[8][2]={};
    for(int s=0;s<2;s++){float u=logistic(5*(s?-1.f:1.f)*(x[102]+x[103]));float*g=out+6+4*s;
        g[0]=(1-h)*(1-u);g[1]=(1-h)*u;g[2]=h*(1-u);g[3]=h*u;
        scores[0][s]=(p[s]-2)/4;
        for(int t=0;t<2;t++){float*v=out+94+(s*2+t)*5;for(int j=0;j<5;j++)v[j]=0;
            for(int k=0;k<4;k++){float*z=out+14+((s*2+t)*4+k)*5;
                for(int j=0;j<5;j++){z[j]=dot(base+180*s,w+(((s*2+t)*4+k)*5+j)*180,180);v[j]+=g[k]*z[j];}}
            scores[1+2*t][s]=.4*v[0]+.2*v[1]+.25*v[2]+.15*v[3];
            scores[2+2*t][s]=.15*v[0]+.1*v[1]+.15*v[2]+.1*v[3]+.5*v[4];
        }
        scores[5][s]=.4*scores[1][s]+.6*scores[4][s];scores[6][s]=scores[s?3:1][s];
        scores[7][s]=.5*scores[0][s]+.5*scores[5][s];
    }
    for(int i=0;i<8;i++){out[114+2*i]=float(scores[i][0]);out[115+2*i]=float(scores[i][1]);out[130+i]=scores[i][1]>scores[i][0];out[138+i]=std::max(scores[i][0],scores[i][1])>=th[i];}
    return 1;
}
