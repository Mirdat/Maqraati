// The way through the words of a recording on the letters heard, when the reciter may go back some words, leave words out, or say something that is not in the text.
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#define INF 1000000000
#define SKB 75
// R[L] letters of the text, ws[nw+1] where each word starts (ws[nw]=L); H[M] letters heard; mid[M+1] expected place in the text after m letters heard; B half width of the band
// S: 64x64 table of what it costs to hear b for a. dl/in: cost of a letter of the text that is not heard / of a letter heard that is not in the text
// back, backw (per word, in 1/16): going back; sk0, sk1: leaving words out (sk1 per letter, 1/16); x0, x1: something else is said (x1 per letter heard)
// out: at[M] the letter of the text that each letter heard is (-1: none); jm[3k]: jumps: letters heard before it, from which place, to which place
typedef struct{int m,l,from;}J;
int walk(const uint8_t*R,int L,const int*ws,int nw,const uint8_t*H,int M,const int*mid,int B,const uint8_t*S,int dl,int in,const uint8_t*cutm,int back0,int back1,int backw,int sk0,int sk1,const uint8_t*ab,int x0,int x1,int*at,int*jm,int maxj,int*cost){
  int W=2*B+1; uint8_t*op=malloc((size_t)(M+1)*W); if(!op)return -9;
  int*D=malloc(4*W),*E=malloc(4*W),*X=malloc(4*(nw+1)),*xs=malloc(4*(nw+1)),*base=malloc(4*(nw+1));
  size_t cj=1<<16,nj=0,cx=1<<16,nx=0; J*jl=malloc(cj*sizeof(J)),*xl=malloc(cx*sizeof(J)); size_t*j0=malloc((M+2)*sizeof(size_t)),*q0=malloc((M+2)*sizeof(size_t));
  for(int w=0;w<=nw;w++){X[w]=INF;xs[w]=0;}
  for(int j=0;j<W;j++)D[j]=INF;
  X[0]=0;                                                   // whatever is said before the first word costs little
  #define LO(m) (mid[m]-B)
  for(int m=0;m<=M;m++){
    int lo=LO(m); int*N=E; uint8_t*o=op+(size_t)m*W;
    if(m==0){ for(int j=0;j<W;j++){N[j]=(lo+j==0)?0:INF;o[j]=0;} }
    else { int pl=LO(m-1); const uint8_t*Sh=S+64*H[m-1];
      int ja=0,jb=W-1; if(lo<0)ja=-lo; if(lo+jb>L)jb=L-lo; 
      for(int j=0;j<ja&&j<W;j++){N[j]=INF;o[j]=0;} for(int j=jb+1<0?0:jb+1;j<W;j++){N[j]=INF;o[j]=0;}
      int sh=lo-pl;                                          // D index of the same l is j+sh
      for(int j=ja;j<=jb;j++){ int l=lo+j,a=j+sh; int v=INF; uint8_t p=0;
        if(l>0&&a-1>=0&&a-1<W&&D[a-1]<INF){v=D[a-1]+Sh[R[l-1]];p=1;}
        if(a>=0&&a<W&&D[a]<INF&&D[a]+in<v){v=D[a]+in;p=3;}
        N[j]=v;o[j]=p; }
      for(int w=0;w<=nw;w++) if(X[w]<INF) X[w]+=x1; }
    int wa,wb; { int a=lo<0?0:lo,b=lo+W-1>L?L:lo+W-1; int l1=0,r1=nw+1; while(l1<r1){int q=(l1+r1)/2; if(ws[q]<a)l1=q+1; else r1=q;} wa=l1; l1=-1;r1=nw; while(l1<r1){int q=(l1+r1+1)/2; if(ws[q]>b)r1=q-1; else l1=q;} wb=l1; }
    q0[m]=nx;
    for(int w=wa;w<=wb;w++){ int j=ws[w]-lo; if(X[w]<N[j]){N[j]=X[w];o[j]=6; if(nx==cx){cx*=2;xl=realloc(xl,cx*sizeof(J));} xl[nx++]=(J){m,ws[w],xs[w]};} }
    #define DEL() for(int j=1;j<W;j++){int l=lo+j; if(l>0&&l<=L&&N[j-1]<INF&&N[j-1]+dl<N[j]){N[j]=N[j-1]+dl;o[j]=2;}}
    DEL();
    j0[m]=nj;
    { int back=cutm[m]>1?back0:back1; int any=0; for(int w=wa;w<=wb;w++)base[w]=N[ws[w]-lo];
      long b16=(long)INF*16; int bf=-1;
      for(int w=wb-1;w>=wa;w--){ if(bf>=0)b16+=backw; if(base[w+1]<INF&&(long)(base[w+1]+back)*16<b16){b16=(long)(base[w+1]+back)*16;bf=w+1;}
        int j=ws[w]-lo; if(bf>=0){int v=(int)(b16/16); if(v<N[j]){N[j]=v;o[j]=4; if(nj==cj){cj*=2;jl=realloc(jl,cj*sizeof(J));} jl[nj++]=(J){m,ws[w],ws[bf]}; any=1;}} }
      b16=(long)INF*16; bf=-1; int sc=cutm[m]?0:6; int cb=INF,cf=-1;     // leaving words out: likelier in a pause, and from the end of an ayah to the beginning of another (ab[w]: an ayah begins with word w); a long way costs no more than skb
      for(int w=wa+1;w<=wb;w++){ if(base[w-1]<INF){int u=base[w-1]+sk0+sc+(ab[w-1]?0:6); long v=(long)u*16-(long)sk1*ws[w-1]; if(bf<0||v<b16){b16=v;bf=w-1;} if(u+SKB<cb){cb=u+SKB;cf=w-1;}}
        int j=ws[w]-lo; if(bf>=0){int v=(int)((b16+(long)sk1*ws[w])/16),f=bf; if(cb<v){v=cb;f=cf;} v+=ab[w]?0:12; if(v<=N[j]&&v<INF){N[j]=v;o[j]=5; if(nj==cj){cj*=2;jl=realloc(jl,cj*sizeof(J));} jl[nj++]=(J){m,ws[w],ws[f]}; any=1;}} }
      if(any)DEL(); }
    for(int w=wa;w<=wb;w++){ int j=ws[w]-lo; if(N[j]<INF&&N[j]+x0<X[w]){X[w]=N[j]+x0;xs[w]=m;} }
    int*t=D;D=E;E=t;
  }
  j0[M+1]=nj;q0[M+1]=nx;
  int m=M,l=L,k=0; int jend=L-LO(M); int v=(jend>=0&&jend<W)?D[jend]:INF; int fromx=0; if(X[nw]<v){v=X[nw];fromx=1;} *cost=v; for(int i=0;i<M;i++)at[i]=-1;
  if(v>=INF){k=-1;goto end;}
  if(fromx){ m=xs[nw]; l=L; }
  { long guard=0,lim=8L*(M+L)+100000;
    while(m>0||l>0){ if(guard++>lim){k=-7;break;} int j=l-LO(m); if(j<0||j>=W){k=-2;break;} uint8_t p=op[(size_t)m*W+j];
      if(p==1){at[m-1]=l-1;m--;l--;}
      else if(p==2){l--;}
      else if(p==3){m--;}
      else if(p==4||p==5){ long q=-1; for(size_t i=j0[m];i<j0[m+1];i++)if(jl[i].l==l)q=i; if(q<0){k=-3;break;} if(k<maxj){jm[k*3]=m;jm[k*3+1]=jl[q].from;jm[k*3+2]=l;k++;} l=jl[q].from; }
      else if(p==6){ long q=-1; for(size_t i=q0[m];i<q0[m+1];i++)if(xl[i].l==l)q=i; if(q<0){k=-4;break;} int f=xl[q].from; if(f==m&&!(m==0)){k=-5;break;} if(m==0)break; m=f; if(m==0&&l==0)break; }
      else { k=-6;break; } } }
end: free(op);free(D);free(E);free(X);free(xs);free(base);free(jl);free(xl);free(j0);free(q0); return k;
}
