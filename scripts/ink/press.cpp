// A pen plotter in millimetres. Generates a scan directly from physical paths.
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <vector>
#include <random>
#include <cmath>
#include <algorithm>
#include <string>
#include <iostream>
#include <fstream>
#include <array>
#include <stdexcept>
using namespace std;
using u32=uint32_t;
float sat(float v){return min(1.f,max(0.f,v));}
float ler(float x,float y,float a){return x+(y-x)*a;}
float cubic(float t){return t*t*(3-2*t);}
u32 mixbits(u32 x){x^=x>>16; x*=0x7feb352d;x^=x>>15;x*=0x846ca68b;x^=x>>16;return x;}
struct Rand{u32 s;
 float u(){s^=s<<13;s^=s>>17;s^=s<<5;return s*(1.f/4294967296.f);}
 float b(){return u()*2-1;}
 float norm(){return (u()+u()+u()+u()-2.f)*1.73205f;}
};
float noise(float x, float y, u32 s){
 int ix=int(floorf(x)), iy=int(floorf(y));
 float fx=cubic(x-ix),fy=cubic(y-iy);
 u32 a=ix*0x4010a9ef+iy*0xa5abb301+s;
 auto val=[](u32 z){return int32_t(mixbits(z))*(1.f/2147483648.f);};
 return ler(ler(val(a),val(a+0x4010a9ef),fx),ler(val(a+0xa5abb301),val(a+0xe5bc5cf0),fx),fy);
}
struct Color{
 float r,g,b;
 Color operator*(float s)const{return {r*s,g*s,b*s};}
 Color operator+(Color a)const{return {r+a.r,g+a.g,b+a.b};}
};
Color ler(Color x,Color y,float a){return x*(1-a)+y*a;}
struct V{float x,y,r,d;};
const Color pens[]={
 {24,34,132}, // medium blue
 {176,28,48}, // red
 {45,48,57},  // gray
 {14,23,48},  // black
 {17,103,91}, // verde
 {248,221,90}, // yellow
 {16,26,118}, // royal
 {29,72,177},  // lighter blue
 {80,97,128},  // pencil blue
};
float sq(float f){return f*f;}
// Optional unmodified inserts supplied by the PDF writer as RGB samples.
struct Insert {
 int iw,ih;
 vector<unsigned char> data;
 float x,y,w,h;
 void place(istream &f){
   if(!(f>>x>>y>>w>>iw>>ih) || iw<2 || ih<2 || w<=0 || 1LL*iw*ih>36000000)
     throw runtime_error("Invalid graphic size");
   f.get();
   data.resize(3*iw*ih);
   if(!f.read((char*)data.data(),data.size()))throw runtime_error("Incomplete graphic");
   h=w*float(ih)/float(iw);
 }
 Color sample(int i,int j){
   int k=3*(i+j*int(iw));
   return Color{float(data[k]),float(data[k+1]),float(data[k+2])};
 }
 void paint(Color &c,float X,float Y){
   if(X<x||Y<y||X>=x+w||Y>=y+h)return;
   float s=(X-x)/w*(iw-1),t=(Y-y)/h*(ih-1);
   int i=min(int(s),int(iw)-2),j=min(int(t),int(ih)-2);
   Color surface=ler(ler(sample(i,j),sample(i+1,j),s-i),ler(sample(i,j+1),sample(i+1,j+1),s-i),t-j);
   c=Color{c.r*(.085f+.91f*surface.r/255),c.g*(.085f+.91f*surface.g/255),c.b*(.085f+.91f*surface.b/255)};
 }
};
struct Ink{
 int w,h,n;
 vector<float> mask;
 vector<int> used;
 vector<Color> rgb;
 float ppm,seed,angle,offx,offy,curv,grx,gry,marg;
 Rand rng;
 float angle2;
 int page, paper;
 vector<Insert> front, back;
 void read_art(const char *file, vector<Insert> &dest){
   ifstream f(file,ios::binary);
   int n;
   if(!(f>>n) || n<0 || n>100)throw runtime_error("Invalid number of graphics");
   dest.resize(n);
   for(auto &im:dest)im.place(f);
 }
 float val(float a){return rng.b()*a;}
 void start(int p,int density,int style){
  page=p;paper=style; rng.s=mixbits((uint32_t)p+7183);
  ppm=density/25.4f;w=round(210*ppm);h=round(297*ppm);n=w*h;
  mask.resize(n,0);rgb.resize(n);
  angle=val(.0127f);
  offx=val(1.226f);offy=val(1.45f);
  curv=val(.363);grx=val(1.13f);gry=.34f*sin(2.712f*page);marg=val(.27f);
  seed=rng.u()*1000000+100;
 }
 // Distortion in original page space, in addition to page rotation.
 void uv(float &x,float &y,float sign){
  float X=x-105,Y=y-148;
  float bend=expf(-.044f*max(-3.f,(page%2==1?x:210-x)));
  int k=int(seed);
  float side=page%2==1?1.f:-1.f, reach=page%2==1?x:210.f-x;
  float roll=expf(-.097f*max(-2.f,reach));
  x+=side*sign*roll*(1.297f+.495f*sinf(.025f*y+page*2.8f)+.36f*noise(0,y*.016f,k+38));
  y+=sign*roll*(.0047f*Y+.42f*sinf(.018f*y+page)+.043f*noise(0,y*.074f,k+6));
  x+=sign*(offx+angle*Y+curv*sq(Y/130)+.12f*bend*(sin(Y*.051f+page)+.6f)+.026f*noise(0,y*.3f,k+13));
  y+=sign*(offy-angle*X+.04f*sinf(.19f*x+.07f*y)+.03f*noise(0,y*.23f,k+3)+.391f*bend*sinf(Y*.027f+page)+.134f*sinf(.046f*X+page*.966f)*cosf(.021f*Y+page*.73f));
 }
 // Light reflected from the other face of the sheet. Project the marks
 // from the reverse, then diffuse their optical density through the paper.
 static constexpr int rs=5, rw=210*rs, rh=297*rs;
 vector<float> reverseD;
 void verso(const char *fname){
  ifstream f(fname);
  if(!f.good())return;
  reverseD.resize(rw*rh,0.f);
  int color, npts;
  while (f>>color>>npts){
   V a;
   for(int i=0;i<npts;i++){
    V b;
    f>>b.x>>b.y>>b.r>>b.d;
    if(i>0){
     float t=rs*(210-.5f*(a.x+b.x))-.5f,u=.5f*rs*(a.y+b.y)-.5f;
     int x=(int)t,y=(int)u;
     if(x<=0 || x>=rw-1 || y<=0 || y>=rh-1){a=b; continue;}
     float power=min(.5f,hypotf(b.x-a.x,b.y-a.y))*rs*rs*b.r*b.d;
     if(color==2)power*=.39f;
     if(color==1)power*=.66f;
     int k=y*rw+x;
     float tx=t-x,uy=u-y;
     reverseD[k]+=power*(1-tx)*(1-uy);
     reverseD[k+1]+=power*tx*(1-uy);
     reverseD[k+rw]+=power*(1-tx)*uy;
     reverseD[k+rw+1]+=power*tx*uy;
    }
    a=b;
   }
  }
  for(auto &im:back){
   for(int j=0;j<rh;j++){
    for(int i=0;i<rw;i++){
     float x=210.f-(i+.5f)/rs,y=(j+.5f)/rs;
     Color printed={255,255,255};
     im.paint(printed,x,y);
     reverseD[j*rw+i]+=.685f*(1.f-printed.g/255.f);
    }
   }
  }
  for(auto &d:reverseD)d=1.28f*(1-expf(-.925f*d));
  vector<float> buf(reverseD.size());
  for(int m=0;m<5;m++){
   for(int y=1;y<rh-1;y++)for(int x=1;x<rw-1;x++){
    int k=y*rw+x;
    buf[k]=.25f*(reverseD[k-1]+2*reverseD[k]+reverseD[k+1]);
   }
   for(int y=1;y<rh-1;y++)for(int x=1;x<rw-1;x++){
    int k=y*rw+x;
    reverseD[k]=.25f*(buf[k-rw]+2*buf[k]+buf[k+rw]);
   }
  }
 }
 float through(float x,float y){
  float t=x*rs-.5f,u=y*rs-.5f;
  int i=(int)t,k=(int)u;
  if(i<1 || i>=rw-1 || k<1 || k>=rh-1)return 0;
  int ix=rw*k+i;
  float tx=t-i,uy=u-k;
  return ler(ler(reverseD[ix],reverseD[ix+1],tx),ler(reverseD[ix+rw],reverseD[ix+rw+1],tx),uy);
 }
 void sheet(){
  u32 k=(u32)seed;
  float gridlevel=1.054+val(.141),light=val(3.67f);
  vector<float> sensor(w),stripe(h),ds(h);
  for(auto &z:sensor)z=rng.norm()*.73f;
  for(auto &z:stripe)z=rng.norm()*.37f;
  for(auto &z:ds)z=rng.norm()*.18f;
  int row=0;
  float left=.023f+val(.84f),right=.15f+val(.682f),top=.26f+val(.677f),bottom=.28f+val(.894f);
  for(int j=0;j<h;++j){
   for(int i=0;i<w;++i){
    float x=(i+.5f)/ppm,y=(j+.5f)/ppm;
    uv(x,y,-1);
    float broad=noise(.014f*x,.014f*y,k),cloud=noise(.058f*x,.058f*y,k+4);
    float fabric=noise(.49f*x,.61f*y,k+8),small=noise(3.21f*x,4.35f*y,k+10);
    float fold=expf(-.124f*max(-2.f,(page%2==1?x:210.f-x)));
    float fibre=noise(x*1.36f,y*7.7f,k+80);
    float l=light+2.45f*broad+1.7f*cloud+1.13f*fabric+1.9f*small+.85f*fibre+sensor[i]+stripe[j]+rng.norm()*1.6f;
    l-=fold*(15.77f+6.49f*sinf(y*.039f+page));
    // Broad roll of the page, greatest towards the stitched edge.
    float inside=page%2==1?x:210-x;
    float outside=210-inside;
    float seam=inside+noise(y*.0118f,1.87f,k+892)*1.48f+1.79f*cosf(.0197f*y+page);
    float tilt=sat(1.f-abs(y-119.f)/174.f);
    float tension=(1.61f+.83f*sinf(1.86f*page)-.67f*tilt+.45f*cloud);
    l-=tension*(11.6f*expf(-sq((seam-1.6f)/3.96f))+3.39f*expf(-sq((seam-14.2f)/9.6f)));
    l+=1.46f*expf(-sq((seam-7.58f)/2.93f));
    float texture=.535f*fabric+.248f*small+.51f*fibre;
    l+=.91f*texture;
    float dry=outside+1.2f*sin(y*.105f+.4f*page)+.456f*noise(0.f,y*.146f,k+831);
    l-=expf(-sq((dry-5.7f)/3.86f))*(4.71f+2.17f*sinf(y*.047f));
    // Creases in the top or bottom corner run through both faces.
    int leaf=(page-1)/2;
    float edgeY=(leaf%2==1?y:297.f-y),stripeX=leaf==1?inside:outside;
    if((leaf==1 || leaf==3 || leaf==4 || leaf==6) && edgeY<45.f && stripeX<45.f){
      float a=stripeX+edgeY*(.63f+.49f*cosf(.74f*leaf))-(leaf==3?15.7f:(leaf==1?11.f:8.f));
      a+=.19f*sinf(edgeY*.49f)+.04f*fabric;
      float sharp=(leaf==3?14.f:7.f)*sat((25.f-edgeY)/9.f);
      float side=(page%2==1?1.f:-1.f);
      l-=sharp*(.74f*expf(-sq(a/.29f))+.42f*expf(-sq((a-.34f*side)/1.16f))-.736f*expf(-sq((a+.72f*side)/.66f)));
    }
    l+=3.28f*sinf(.0182f*y+.014f*x+page)+1.08f*cosf(.099f*x+.217f*page);
    // Slight undulation of the outer edge where the paper is not fully flat.
    float imp=expf(-.078f*(210-x));
    l-=imp*(3.92f+1.62f*cos(y*.09f)+2.88f*noise(.073f*x,.052f*y,k+11));
    float foldx=(page%2==0?x:210-x),foldy=(page%3==0?297-y:y);
    if(foldx+foldy<36 && (page==3||page==4||page==7||page==8||page==13||page==14)){float u=foldx*(1+.11f*sin(page))+.89f*foldy-7.8f-4.1f*sin(42.f*page);l-=3.9f*expf(-sq(u/.67f))-2.8f*expf(-sq((u+.53f)/.8f))+1.64f*expf(-sq(u/2.21f));}
    l-=3.9f*(expf(-.24f*(210-x))+expf(-.24f*y)+expf(-.19f*(297-y)));
    Color c={249.44f+l+1.87f*broad,249.36f+l,249.218f+l-1.103f*cloud};
    if(!reverseD.empty()){
     float under=through(x,y)*(.988f+.18f*cosf(.004f*y+page*4.86f)+.198f*broad+.14f*cloud+.09f*small+.08f*fabric+.044f*rng.norm());
     c=c+Color{-19.42f,-17.29f,-10.51f}*under;
    }
    float px=x-grx,py=y-gry;
    if(paper!=0){
     px+=.031f*noise(px*.04,py*.02,k+214);py+=.030f*noise(px*.02,py*.042,k+511);
     float pitch=paper==5?9.f:5.f;
     float xdist=fabs(px-5*roundf(px/5.f)),ydist=fabs(py-pitch*roundf(py/pitch));
     float gridclip=sat((px-9.83f)*10)*sat((200.17f-px)*10)*sat((py-9.85f)*10)*sat((285.18f-py)*10);
     if(paper==2 || paper==3)gridclip=1;
     float print=(1+.09f*cloud+.045f*fabric+.077f*small+.061f*rng.norm())*gridlevel;
     if(gridclip>0 && (xdist<.3f || ydist<.3f)){
       float ux=expf(-sq(xdist/.092f)),uy=expf(-sq(ydist/.089f));
       float strength=(ux+uy-.5f*ux*uy)*print*gridclip;
       if(paper==4)strength*=.62f;
       if(paper==5)strength=uy*print*gridclip;
       if(paper==3) strength*=.7f;
       c=c+Color{-38.4f,-19.8f,-2.78f}*strength;
     }
     if(paper==2 || paper==3 || paper==5 || paper==6){
       if(abs(px-20)<.37f) c=c+Color{-4,-61,-50}*(expf(-sq((px-20-marg*.12f)/.115f))*print*gridclip);
     }
    }
    // The folded gutter continues outside the scanner field. Light
    // reaches the valley from one side, with the highest shade there.
    if(inside<19.3f){
     float spine=inside-.16f-.38f*cosf(.035f*y+page)+.66f*noise(y*.013f,7.f,882+leaf);
     float pinch=.688f+.284f*cosf(.0224f*y+1.23f*page)+.28f*noise(y*.017f,0,878143+page);
     float narrow=expf(-.386f*abs(spine));
     float valley=expf(-sq(spine/1.76f));
     float shadow=(65.06f*valley+32.41f*narrow+13.81f*expf(-sq((spine-4.1f)/4.99f)))*(.338f+.663f*pinch);
     shadow+=expf(-sq((spine-.83f)/.435f))*13.48f;
     shadow+=2.45f*cloud*pinch+3.1f*noise(y*.055f,4.4f,11+page);
     if(spine<.7f)shadow+=max(0.f,1.f-abs(spine))*19.27f;
     c=c+Color{-1.015f,-1.021f,-1.088f}*(sat((19.3f-inside)*.231f)*shadow);
    }
    // A natural edge in the scanner gate.
    float oside=outside-(page%2==1?right:left);
    float edge=min(oside,min(y-top,297.f-y-bottom))+.027f*fabric+.013f*rng.norm()+.045f*small;
    edge+=.18f*noise(x*.054f,y*.076f,3898+leaf);
    edge+=.017f*noise(x*4.86f,y*6.05f,1393+leaf);
    if(edge<2.1f){
     float shadow=.83f*expf(-sq((edge+.085f)/.174f))+.28f*expf(-abs(edge)/.55f);
     c=c+Color{-48,-48,-44}*(shadow*(.86f+.15f*cloud));
     if(edge<-.07f){
       // The next two leaves in the stack partly overlap at the edge.
       float extent=1.38f+.817f*noise(.012f*x,.011f*y,57+page);
       float lip=-edge;
       float layer=lip-.356f-.39f*noise(.045f*x,.066f*y,337+page)-.034f*fabric;
       float gre=230.1f+l*.37f-15.31f*expf(-sq(layer/.123f))-9.24f*expf(-sq((layer-.59f)/.174f))+4.5f*broad+3.75f*cloud+2.03f*fibre;
       float thin=10.4f*expf(-sq((lip-.84f)/.17f));
       float sh=-32.f*expf(-sq((extent-lip+.1f)/.3f));
       Color extra=Color{gre+1.f,gre,gre-2.8f}+Color{1,1,1}*(sh+thin);
       if(lip>extent)extra=ler(extra,Color{199,200,198}+Color{1,1,1}*(9.6f*cloud+2.6f*small+6.6f*broad+.14f*l),sat((lip-extent)/.5f));
       c=ler(c,extra,sat((-edge-.07f)/.14f));
     }
    }
    // Scattered small flecks between the paper fibres.
    if(rng.u()<.00020f) c=c+Color{-1,-1,-1}*(rng.u()*60);
    for(auto &im:front)im.paint(c,x,y);
    rgb[row+i]=c;
   }
   row+=w;
  }
 }
 // Deposit ink for a line element whose radius and saturation can vary.
 void segment(V a,V b,int color){
   float dx=b.x-a.x,dy=b.y-a.y, il=1.f/max(.00001f,dx*dx+dy*dy);
   float ext=max(a.r,b.r)+1.2f;
   int x0=max(0,(int)(min(a.x,b.x)-ext)),x1=min(w-1,(int)(max(a.x,b.x)+ext));
   int y0=max(0,(int)(min(a.y,b.y)-ext)),y1=min(h-1,(int)(max(a.y,b.y)+ext));
   for(int y=y0;y<=y1;++y)for(int x=x0;x<=x1;++x){
     float t=sat(((x-a.x)*dx+(y-a.y)*dy)*il);
     float dist=sqrtf(sq(x-a.x-t*dx)+sq(y-a.y-t*dy));
     float r=ler(a.r,b.r,t);
     if(dist>r+1.05f)continue;
     int idx=y*w+x;
     float local=(int32_t)mixbits(idx+97121*color+int(seed));
     local*=4.65661287e-10f;
     float edge=r-dist+.5f+local*(.125f+ppm*.0081f);
     float cov=sat(edge);
     if(cov==0)continue;
     float v=cov*ler(a.d,b.d,t);
     if(color==0 || color==1 || color==4){
      // A film of ink is pushed toward the edges of the nib.
      float p=dist/(r+.04f);
      float speed=sat((.38f*(dy-.08f*dx)*sqrtf(il))+.5f);
      float drag=.143f*speed+(.127f+.049f*sinf(a.y*.153f))*sat(1.f-p*3.1f);
      float streak=.52f+noise(x*.072f,y*.11f,int(seed)+813);
      v*=(.957f+.148f*sat(p*1.83f)+.051f*local)*(1-.69f*drag*sat(streak));
      if(color==0 && p<.62f){
         float dust=noise(x*.237f,y*.27f,int(seed)+12);
         v*=1-.113f*sat(2.1f*dust);
      }
     }
     if(v>mask[idx]){
       if(mask[idx]<=0.f)used.push_back(idx);
       mask[idx]=v;
     }
   }
 }
 void path(int color, vector<V> &data){
   if(data.empty())return;
   bool pencil=(color==2 || color==8),hi=(color==5);
   Color pigment=pens[color];
   if(color==0){
    if(page<=3)pigment={27,37,148};
    else if(page<=6)pigment={23,39,151};
    else if(page<=8)pigment={25,39,143};
    else if(page==9)pigment={20,35,142};
    else if(page<14)pigment={31,32,151};
    else pigment={25,37,146};
   }
   if(color==1)pigment=page>11 ? Color{174,18,42} : Color{188,26,47};
   float tint=val(5.5);
   pigment.b+=tint;
   if(color==0){
    pigment=ler(pigment,Color{28.4f,56.f,142.8f},.614f);
    if(page>=7 && page<=11) pigment=ler(pigment,Color{42,36,119},.69f);
    if(page>=14) pigment=ler(pigment,Color{16,55,165},.56f);
    if(page>=4 && page<=5) pigment=ler(pigment,Color{16,39,119},.47f);
    float startx=data.front().x, starty=data.front().y;
    float f=noise(startx*.024f,starty*.053f,197+page);
    pigment.b+=15.5f*f+4.32f*sinf(.6f*page);
    pigment.g+=8.24f*f;
    pigment.r+=2.9f*sinf(.64f*page)+3.69f*f;
   }
   // Rolling ball. The tip slows at a return, then transfers less ink
   // along an upstroke. Vary the drag with the orientation of a curve.
   if((color==0||color==4||color==1)&&data.size()>7){
     std::vector<V> ori=data;
     int last=ori.size()-1;
     float s=0,spd=0,vibr=0,flow=0;
     float relief=noise(ori[0].x*.838f,ori[0].y*.966f,page*2121);
     float tiny=sin(ori[0].x*56.f+ori[0].y*39.4f);
     for(int i=0;i<=last;i++){
       V a=ori[max(0,i-3)],b=ori[i],q=ori[min(last,i+3)];
       float ax=b.x-a.x,ay=b.y-a.y,bx=q.x-b.x,by=q.y-b.y;
       float r1=sqrtf(ax*ax+ay*ay)+1.e-6f,r2=sqrtf(bx*bx+by*by)+1.e-6f;
       float curve=sat(.5f-.5f*(ax*bx+ay*by)/(r1*r2));
       float length=r1+r2;
       float down=(ay+by)/length,across=(ax+bx)/length;
       if(i>0)s+=sqrtf(sq(b.x-ori[i-1].x)+sq(b.y-ori[i-1].y));
       float dir=noise(.72f*s,b.x+b.y*.12f,311+int(seed));
       float moving=1.f-sat((length-.066f)*2.46f);
       spd=spd*.7f+.3f*(.226f*moving+.112f*curve-.098f*across+.15f*down-.041f);
       vibr=.661f*vibr+.339f*dir;
       flow=.44f*flow+.56f*(sat(1.37f*curve)+.38f*moving);
       float drag=1.f+spd*.81f+.082f*vibr+.096f*relief;
       float lift=(i<5?sat((4.f-i)/4.f):i>last-6?sat((i-last+5.f)/5.f):0.f);
       data[i].r*=drag*(1+.061f*flow+.042f*sin(3.21f*s+tiny))*(1-.18f*lift);
       data[i].d*=(.949f+spd*.49f+.13f*flow+.079f*vibr+.061f*tiny)*(1-.11f*lift);
       if(data[i].d>1.17f)data[i].d=1.17f;
       float glide=(.013f+.022f*relief)*(1-flow);
       data[i].x+=glide*across+.009f*down*vibr;
       data[i].y+=glide*down-.006f*across*vibr;
     }
   }
   V a;
   bool first=true;
   for(V v:data){
     uv(v.x,v.y,1);
     v.x=v.x*ppm-.5f;v.y=v.y*ppm-.5f;
     v.r*=ppm*.5f;
     if(first){first=false;a=v;}
     segment(a,v,color);a=v;
   }
   for(int m:used){
     float gain=mask[m];
     float nx=float(m%w)/ppm,ny=float(m/w)/ppm;
     float fleck=noise(8.76f*nx,8.52f*ny,int(seed)+7);
     float grain=rng.norm();
     if(!hi){
      gain*=1+(pencil?.24f:.088f)*grain+(pencil?.27f:.112f)*fleck;
      if(rng.u()<(pencil?.079f:.016f))gain*=.18f+.53f*rng.u();
     }
     if(color==0){
      float skip=noise(nx*3.647f,ny*3.1f,14755+page);
      gain*=1.072f-.446f*sat((skip-.413f)*2.185f);
     }
     float ink=sat(gain);
     if(color==0) ink=sat(ink*(1.016f+.067f*grain));
     Color lay=ler(rgb[m],pigment,ink);
     float over=sat((223.f-rgb[m].g)/170.f);
     if(color==1)over=sat((217.f-rgb[m].b)/153.f);
     // A second pass deepens the tone.
     lay=lay*(1-.22f*over*ink);
     if(hi)lay=Color{rgb[m].r*.99f,rgb[m].g*.93f,rgb[m].b*(1-.54f*ink)};
     rgb[m]=lay;
     mask[m]=0;
   }
   used.clear();
 }
 void render(const char *fname){
   // An optical point spread function, integrated before sensor readout.
   const float blur=(.05262f+.0053f*sinf(21.3f*page))*ppm;
   int wid=ceilf(blur*2.85f);
   float sum=0;
   vector<float> kern;
   for(int i=-wid;i<=wid;i++){float x=expf(-.5f*sq(i/blur));kern.push_back(x);sum+=x;}
   for(auto &x:kern)x/=sum;
   vector<Color> buf(rgb.size());
   for(int j=0;j<h;j++)for(int i=0;i<w;i++){
     Color p={0,0,0};
     for(int q=-wid;q<=wid;q++)p=p+rgb[j*w+clamp(i+q,0,w-1)]*kern[wid+q];
     buf[j*w+i]=p;
   }
   ofstream out(fname,ios::binary);
   if(!out)throw runtime_error("Cannot write page");
   vector<unsigned char> row(w*3);
   auto adc=[](float x){return (unsigned char)clamp(int(x+.5f),0,255);};
   for(int j=0;j<h;j++){
     for(int i=0;i<w;i++){
       Color p={0,0,0};
       for(int q=-wid;q<=wid;q++)p=p+buf[clamp(j+q,0,h-1)*w+i]*kern[wid+q];
       float grain=rng.norm()*1.67f;
       auto o=rgb[j*w+i];
       // Light in-scanner sharpening. The shadow has a small colour dependence.
       Color f=p*.907f+o*.093f;
       row[i*3]=adc(f.r+grain+rng.b()*.92f);
       row[i*3+1]=adc(f.g+grain+rng.b()*.74f);
       row[i*3+2]=adc(f.b+grain+rng.b()*1.3f);
     }
     if(!out.write((char*)row.data(),row.size()))throw runtime_error("Short RGB page write");
   }
 }
};
int main(int argc,char**argv){
 try {
  if(argc==3 && string(argv[1])=="--measure"){
    Ink g; g.start(atoi(argv[2]),72,0);
    float x,y;
    cout.precision(9);
    while(cin>>x>>y){g.uv(x,y,1);cout<<x<<" "<<y<<"\n";}
    return 0;
  }
  if(argc!=9)return 2;
  Ink job;
  int dpi=atoi(argv[4]);
  if(dpi<72 || dpi>450)return 2;
  job.start(atoi(argv[3]),dpi,atoi(argv[5]));
  if(string(argv[6])!="-")job.read_art(argv[6],job.front);
  if(string(argv[7])!="-")job.read_art(argv[7],job.back);
  if(string(argv[8])!="-")job.verso(argv[8]);
  job.sheet();
  ifstream file(argv[1]);
  if(!file)throw runtime_error("Missing strokes");
  int count,color;
  vector<V> line;
  while(file>>color>>count){
    if(count<1 || count>10000000 || color<0 || color>8)throw runtime_error("Invalid stroke");
    line.resize(count);
    for(V &v:line)if(!(file>>v.x>>v.y>>v.r>>v.d))throw runtime_error("Incomplete stroke");
    job.path(color,line);
  }
  job.render(argv[2]);
  return 0;
 }catch(const exception &err){cerr<<err.what()<<endl;return 3;}
}
