// where in a text does a heard row of letters stand? whole query, free ends in the text. match +1, wrong -.7, missing in the text -.5 (extra heard), missing in the query -.35
#include <string.h>
#include <stdlib.h>
void locate(const unsigned char*q,int nq,const unsigned char*t,int nt,float*sc,int*st,int*en,int*hits){
  float*D=malloc((nt+1)*2*sizeof(float));int*S=malloc((nt+1)*2*sizeof(int)),*H=malloc((nt+1)*2*sizeof(int));
  float*d0=D,*d1=D+nt+1;int*s0=S,*s1=S+nt+1,*h0=H,*h1=H+nt+1;
  for(int j=0;j<=nt;j++){d0[j]=0;s0[j]=j;h0[j]=0;}
  for(int i=1;i<=nq;i++){d1[0]=-.5f*i;s1[0]=0;h1[0]=0;
    for(int j=1;j<=nt;j++){int m=q[i-1]==t[j-1];float a=d0[j-1]+(m?1.f:-.7f),b=d0[j]-.5f,c=d1[j-1]-.35f;
      if(a>=b&&a>=c){d1[j]=a;s1[j]=s0[j-1];h1[j]=h0[j-1]+m;}else if(b>=c){d1[j]=b;s1[j]=s0[j];h1[j]=h0[j];}else{d1[j]=c;s1[j]=s1[j-1];h1[j]=h1[j-1];}}
    float*x=d0;d0=d1;d1=x;int*y=s0;s0=s1;s1=y;y=h0;h0=h1;h1=y;}
  float best=-1e9;int bj=0;for(int j=0;j<=nt;j++)if(d0[j]>best){best=d0[j];bj=j;}
  *sc=best;*st=s0[bj];*en=bj;*hits=h0[bj];free(D);free(S);free(H);}
// both ends fixed: how well does a heard row fit a given row of letters?
float globs(const unsigned char*q,int nq,const unsigned char*t,int nt){
  float*D=malloc((nt+1)*2*sizeof(float)),*d0=D,*d1=D+nt+1;for(int j=0;j<=nt;j++)d0[j]=-.35f*j;
  for(int i=1;i<=nq;i++){d1[0]=-.5f*i;for(int j=1;j<=nt;j++){float a=d0[j-1]+(q[i-1]==t[j-1]?1.f:-.7f),b=d0[j]-.5f,c=d1[j-1]-.35f;d1[j]=a>=b?(a>=c?a:c):(b>=c?b:c);}float*x=d0;d0=d1;d1=x;}
  float r=d0[nt];free(D);return r;}
// the same with the way back: for each heard letter the place of the letter of the text it is taken for, or -1
float path(const unsigned char*q,int nq,const unsigned char*t,int nt,int*at){
  int W=nt+1;float*D=malloc((size_t)(nq+1)*W*sizeof(float));unsigned char*P=malloc((size_t)(nq+1)*W);
  for(int j=0;j<=nt;j++){D[j]=-.35f*j;P[j]=2;}
  for(int i=1;i<=nq;i++){D[(size_t)i*W]=-.5f*i;P[(size_t)i*W]=1;for(int j=1;j<=nt;j++){float a=D[(size_t)(i-1)*W+j-1]+(q[i-1]==t[j-1]?1.f:-.7f),b=D[(size_t)(i-1)*W+j]-.5f,c=D[(size_t)i*W+j-1]-.35f;
    if(a>=b&&a>=c){D[(size_t)i*W+j]=a;P[(size_t)i*W+j]=0;}else if(b>=c){D[(size_t)i*W+j]=b;P[(size_t)i*W+j]=1;}else{D[(size_t)i*W+j]=c;P[(size_t)i*W+j]=2;}}}
  int i=nq,j=nt;while(i>0){unsigned char p=P[(size_t)i*W+j];if(p==0){at[i-1]=q[i-1]==t[j-1]?j-1:-2-(j-1);i--;j--;}else if(p==1){at[i-1]=-1;i--;}else j--;}
  float r=D[(size_t)nq*W+nt];free(D);free(P);return r;}
// the score of the whole heard row against every beginning of the text: out[j] for t[0..j)
void rows(const unsigned char*q,int nq,const unsigned char*t,int nt,float*out){
  float*D=malloc((nt+1)*sizeof(float));for(int j=0;j<=nt;j++)out[j]=-.35f*j;
  for(int i=1;i<=nq;i++){D[0]=-.5f*i;for(int j=1;j<=nt;j++){float a=out[j-1]+(q[i-1]==t[j-1]?1.f:-.7f),b=out[j]-.5f,c=D[j-1]-.35f;D[j]=a>=b?(a>=c?a:c):(b>=c?b:c);}memcpy(out,D,(nt+1)*sizeof(float));}
  free(D);}
