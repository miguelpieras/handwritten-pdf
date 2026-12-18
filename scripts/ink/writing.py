from math import *
import series
import random,unicodedata
from letters import FORMS
import flow as handwriting
import returns as hands
import movement,ductus,motiondata

BLUE,RED,PENCIL,BLACK,GREEN,YELLOW,NAVY,SKY,FAINT=range(9)
NORM=.321

def clamp(x,a,b):return max(a,min(b,x))
def offset(z):return complex(*z) if type(z) in (tuple,list) else complex(z)
from notation import parse

# Interpolating splines. The third flag disables smoothing at a corner.
def curve(seq,step=.088,tension=1):
    if len(seq)==1:return [seq[0][0]]
    out=[]
    for i in range(len(seq)-1):
        a,b=seq[i][0],seq[i+1][0];dd=b-a
        if abs(dd)<.00001:continue
        if i==0 or seq[i][1]:ta=dd
        else:
            c=seq[i-1][0]
            m=sqrt(abs(dd)/(abs(a-c)+.0001))
            ta=(((a-c)*m*m+dd)/(1+m))*tension
        if i==len(seq)-2 or seq[i+1][1]:tb=dd
        else:
            c=seq[i+2][0]
            m=sqrt(abs(dd)/(abs(c-b)+.0001))
            tb=((dd+(c-b)*m*m)/(1+m))*tension
        n=max(3,ceil(abs(dd)/step))
        co2=3*dd-2*ta-tb; co3=ta+tb-2*dd
        for j in range(n):
            t=j/n;out.append(a+(ta+(co2+co3*t)*t)*t)
    return out+[seq[-1][0]]
def pathlen(pts):
    return sum(abs(a-b) for a,b in zip(pts,pts[1:]))

def stpos(pts):
    ar=[0.]
    for i in range(1,len(pts)):ar.append(ar[-1]+abs(pts[i]-pts[i-1]))
    return ar

def underline(p,a,b,n=1,**kwargs):
    for i in range(n):
        p.line(a+.65j*i,b+.63j*i,**kwargs)
class Page:
    def __init__(self,num,seed=None,paper=0):
        self.num=num; self.seed=seed or (436255+num*8157)
        self.r=random.Random(self.seed); self.rn=self.r.random;self.paper=paper
        self.nib=.274+self.g(.008)
        self.dark=.892+self.g(.019)
        self.nib*=[1,1.019,.995,.982,.964,.975,.976,1.032,1.023,.999,.979,.963,.944,.982,1.006][(num-1)%14+1]
        self.dark+=[0,.006,-.022,-.007,.003,.026,-.036,.01,.03,.004,-.013,.018,-.015,.009,.021][(num-1)%14+1]
        self.slant=.163+self.g(.019)+[0,.01,.034,.028,.052,.045,.061,-.008,.026,.043,.054,.032,.057,.057,.023][(num-1)%14+1]
        self.wide=.993+self.g(.021)
        self.ink=[]
        self.own={};self.glyphgroup=None;self.runserial=0
        self.over=[]
        self.logs=[]
        self.lines=[]
        self.font=2.14
        self.inkcolor=BLUE
        self.rotation=0
        self.lastBounds=(0,0,0,0)
        self.flowphase=self.u(0,6.28)
        self.outward=random.Random(self.seed+87952)
        self.bendyn=0
        self.ygrid=.34*sin(2.712*num)
        self.margin=self.g(.841)+(.47 if num%2 else .16)
        self.tempo=self.u(.9,1.12)
        self.slope=self.u(-.019,.039)
        self.linepress=self.g(.022)
        self.timem=0
        self.exceptgrid=set()
        self.penn=random.Random(self.seed+69827)
        self.movement=random.Random(self.seed+23789)
        self.recents={}
        self.counttext=0
        self.presshistory=self.g(.013)
        self.handangle=self.g(.017)
        self.since=0
        self.sharpness=self.g(.008)
        self.arcvec=0
        self.headcount=0
        self.series=0
    def grid(self,y,wiggle=.15):
        return 5*round((y+.308)/5.)+self.ygrid-.325+self.g(wiggle)
    def g(self,d):
        return clamp(self.r.gauss(0,d),-2.37*d,2.37*d)
    def u(self,a,b):return self.r.uniform(a,b)
    def prob(self,p):return self.rn()<p
    def lay(self,pts,col=BLUE,w=None,d=None,kind='letter',wobble=1):
        if not pts:return
        if w is None:w=self.nib
        if d is None:d=self.dark
        self.presshistory=self.presshistory*.849+self.g(.010 if col==BLUE else .019)
        w*=1+self.g(.015)+self.presshistory
        d=clamp(d+self.g(.015)+.758*self.presshistory,.05,1.08)
        if col==RED:w*=.952
        if col==PENCIL or col==FAINT:d*=.735
        if col==YELLOW:d*=.77
        ar=stpos(pts);l=ar[-1]
        letter=kind=='letter'; dot=l<.55 and letter
        if dot:w*=self.u(1.05,1.3);d*=1.08
        taper=letter and not dot
        rise,fall=self.u(.12,.49),self.u(.22,.74)
        bend1=self.u(4,7.8);bend2=self.u(9.2,15.4)
        flow=self.u(1.2,2.7);ph1=self.u(0,6.28);ph2=self.u(0,6.28)
        start=self.u(.06,.38) if taper else self.u(.01,.13)
        end=self.u(.18,.65) if taper else self.u(.01,.22)
        puls=self.u(.87,1.45) if letter else .41
        drift=.015*wobble
        path=[]
        # Ballpoint pressure is higher on a downstroke and changes as the wrist turns.
        drypos=self.u(.1,l)
        dry=self.u(.069,.38) if self.prob(.39) else 0
        if not letter:dry*=.53
        for i,(pt,s) in enumerate(zip(pts,ar)):
            v=pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]
            v/=abs(v)+.00001
            press=(.097*v.imag-.013*v.real+.049*sin(s*flow+ph2)+.053*cos(s*3.3+ph1))*puls
            att=1-start*max(0,1-s/rise)-end*max(0,1-(l-s)/fall)
            bspot=max(0,1-abs(s-drypos)/.58)*dry
            noise=(self.rn()-.5)
            t=pt+drift*complex(sin(s*bend1+ph1)+.52*cos(s*bend2+ph2)+.71*noise,cos(s*bend1+ph2)+.35*sin(.91*s*bend2+ph1)+.87*(self.rn()-.5))
            width=w*att*(1+press+.059*noise-.24*bspot)
            sat=d*(1+.83*press+.034*sin(s*6.8+ph2)+.071*(self.rn()-.5)-bspot)*(.72+.28*att)
            path.append((t.real,t.imag,width,sat))
        if self.glyphgroup is not None:self.own[len(self.ink)]=self.glyphgroup
        self.ink.append((col,path))
    def pen(self,pts,col=BLUE,w=None,d=None,corners=False,step=.115,wobble=1):
        if not pts:return
        a=[(offset(z),corners) for z in pts]
        self.lay(curve(a,step=step,tension=self.u(.84,1.14)),col,w,d,'trace',wobble)
    def line(self,a,b,col=BLUE,w=.27,d=None,rough=.12,extra=0,rule=False):
        a=offset(a);b=offset(b);L=abs(b-a)
        if L<.001:return
        f=(b-a)/L; n=1j*f
        r=min(rough,(.038 if rule else .148)*sqrt(L*.23))
        a+=n*self.g(.63*r)-f*self.u(0,extra);b+=n*self.g(.62*r)+f*self.u(0,extra)
        m=max(3,round(L/self.u(6.6,14)))
        h=self.g(.8*r);phase=self.u(0,6.28)
        pts=[]
        for i in range(m+1):
            t=i/m
            pts.append(a+(b-a)*t+n*(h*sin(pi*t)+self.g(.51*r)+.39*r*sin(L*t*.69+phase)))
        self.pen(pts,col,w,d,step=.148,wobble=.41 if rule else 1)
    def dash(self,a,b,col=PENCIL,w=.21,d=.68,length=2.3,gap=1.3,rough=.067):
        a=offset(a);b=offset(b)
        # Pressure and intervals vary with each succession of dashes.
        L=abs(b-a);f=(b-a)/(L+.00001);s=0
        n=1j*f
        base=self.u(.81,1.42);sp=self.u(.72,1.68);skew=self.g(.07)
        method=self.r.choice(['stroke','stroke','stroke','dots','stubs','long','long','long','stroke','stroke'])
        if method=='stubs':base*=.648
        if method=='dots':base*=.49;sp*=1.33
        if method=='long':base*=1.419;sp*=.77
        bow=self.g(min(.147,L*.003))
        tempo=self.u(.85,1.26);stroke=self.u(.847,1.23)
        i=0
        while s<L-.2:
            tempo=clamp(tempo*.777+.223+ self.g(.197),.51,1.65)
            inc=tempo*base*length*self.u(.65,1.41)
            t=min(s+inc,L)
            vibration=(.26 if self.num==3 else .91)*(skew*sin(s/4.6)+bow*sin(pi*s/L))
            u=a+f*s+n*(vibration+self.g(.033 if self.num==3 else .072))
            v=a+f*t+n*(vibration+self.g(.043 if self.num==3 else .089))
            self.line(u,v,col,w*stroke*self.u(.851,1.154),d*self.u(.734,1.15),rough*.73)
            pause=(self.u(.59,1.47) if self.prob(.906) else self.u(1.46,2.4))*sp*gap
            s=t+pause
            i+=1
    def arc(self,z,r,t0,t1,col=BLUE,w=.266,d=None,rough=.08,ry=None,angle=0):
        z=offset(z);ry=ry or r
        ph=self.u(0,6.28);a=complex(cos(angle),sin(angle))
        length=max(r,ry)*abs(t1-t0)*pi/180
        n=max(7,int(length/1.76)+2);pts=[]
        for j in range(n+1):
            t=radians(t0+(t1-t0)*j/n)
            e=rough*(.8*sin(2*t+ph)+.46*cos(4*t+ph)+self.g(.42))
            pts.append(z+a*complex((r+e)*cos(t),-(ry+e)*sin(t)))
        self.pen(pts,col,w,d)
        return pts
    def circle(self,z,r,col=BLUE,w=.27,d=None,rough=.09,ry=None,angle=0):
        t=self.u(57,127)
        if r>2.42:
            t+=self.g(29.3)
            rot=angle+self.g(.135);ry=ry*self.u(.949,1.101) if ry else ry
            arcsize=self.r.choice([self.u(340,355),self.u(356,376),self.u(368,399),self.u(349,381)])
            vv=self.arc(z,r,t,t+arcsize,col,w,d,rough*1.1,ry,rot)
            key,path=self.ink[-1];axis=complex(cos(rot),sin(rot))
            dx=self.g(.045);dy=self.g(.032)
            self.ink[-1]=(key,[(xx+dx*(yy-z.imag)+.098*sin((yy-z.imag)/r*2.7),yy+dy*(xx-z.real),ww,op) for xx,yy,ww,op in path])
            return vv
        return self.arc(z,r,t,t+self.u(356,387),col,w,d,rough,ry,angle)
    def dot(self,z,r=.46,col=BLUE,d=.96):
        z=offset(z);self.lay([z,z+complex(.037,.042)],col,r*1.685,d,'trace')
        if r>.32:self.arc(z,r*.56,0,405,col,r*.84,d,.029)
        if r>.32 and col==GREEN:
            # Load the pen in a very small loop at the intersection.
            pr=random.Random(int(z.real*13133+z.imag*155))
            ang=pr.uniform(0,2*pi)
            scale=pr.uniform(.739,1.137)
            hand=pr.uniform(-.234,.23)
            thickness=pr.uniform(.926,1.191)
            tip=-.68+.54j
            for j in range(len(self.ink)-2,len(self.ink)):
                color,path=self.ink[j]
                q=[]
                for i,(a,b,sw,op) in enumerate(path):
                    t=i/(len(path)-1)
                    x=a-z.real;y=b-z.imag
                    if j==len(self.ink)-2:sw*=.458
                    else:
                        x+=.099*sin(6.28*t*2+ang)+.052*cos(17*t+ang)
                        y+=.041*cos(7*t+ang)+.091*sin(18.86*t+ang)
                    q.append((z.real+x*scale+y*hand,z.imag+y-.12*x,sw*thickness*(.96+.173*cos(11.9*t+ang)),op))
                self.ink[j]=(color,q)
    def head(self,z,f,col=BLUE,w=.3,d=.96,hl=2.4,hw=.87,fill=False):
        self.headcount+=1
        z=offset(z)
        q=random.Random(self.seed+self.headcount*2441)
        u=q.uniform
        f=offset(f)/(abs(f)+1e-8)
        f*=complex(1,u(-.071,.068))
        # The drawn vector has the calculated length. Each wing is a loose pen return.
        z+=1j*f*u(-.135,.119)+f*u(-.081,.146)
        l=hl*u(.733,1.289)
        a=hw*u(.632,1.23)
        left=z-f*l+1j*f*a
        right=z-f*l*u(.65,1.23)-1j*f*hw*u(.655,1.13)
        def arc(t):
            return z+(t-z)*u(.27,.789)+1j*f*u(-.14,.141)
        m1,m2=arc(left),arc(right)
        if q.random()<.41:
            self.pen([left,m1,z,m2,right],col,w*u(.88,1.07),d,True)
        else:
            self.pen([left,m1,z+1j*f*u(-.104,.097)],col,w*u(.78,1.1),d)
            self.pen([z+f*u(-.27,.1),m2,right],col,w*u(.823,1.12),d)
        if fill:
            choice=q.random()
            if choice<.22:
                self.pen([left*.91+z*.09,z-.27*f,right+(z-right)*.29],col,w*u(.94,1.18),d,True)
            elif choice<.84:
                self.pen([left+(z-left)*u(-.061,.433),right+f*u(-.02,.377),z-.5*f,left*.59+.41*z],col,w*u(.87,1.19),d,True)
                if choice<.516:
                    self.pen([left*.583+.417*z,right*.544+.456*z,z-.109*f,left],col,w*u(1.11,1.37),d,True)
            elif choice<.97:
                self.pen([right,z+f*u(-.36,.1),left,right+f*u(.1,.43)],col,w*u(.771,1.084),d,True)
    def plainhead(self,z,f,col=BLUE,w=.3,d=.96,hl=2.4,hw=.87,fill=False):
        f=offset(f)/(abs(f)+1e-8)
        z=offset(z);l=hl*self.u(.89,1.1);a=hw*self.u(.84,1.16)
        pts=[z-f*l+1j*f*a,z,z-f*l*self.u(.85,1.15)-1j*f*hw*self.u(.82,1.1)]
        if fill:pts.extend([pts[0],z-.4*f,pts[2],(pts[0]+pts[2])*.5,z-.31*f])
        self.pen(pts,col,w,d,True)
    def arrow(self,a,b,col=BLUE,w=.29,d=.95,hl=2.38,hw=.96,fill=False,rough=.1,rule=False):
        a=offset(a);b=offset(b)
        self.line(a,b,col,w,d,rough,0,rule)
        self.head(b,b-a,col,w,d,min(hl,abs(b-a)*.4),min(hw,abs(b-a)*.14),fill)
    def curved(self,pts,col=BLUE,w=.27,d=.91,hl=2.26,hw=.91):
        self.pen(pts,col,w,d);self.head(offset(pts[-1]),offset(pts[-1])-offset(pts[-2]),col,w,d,hl,hw)
    def box(self,x,y,ww,hh,col=BLUE,w=.29,d=.90,rough=.25):
        # A loop drawn in pen, often in two separate gestures.
        a=complex(x+self.g(.53),y+self.g(.31))
        b=complex(x+ww+self.g(.68),y+self.g(.39))
        c=complex(x+ww+self.g(.68),y+hh+self.g(.35))
        e=complex(x+self.g(.61),y+hh+self.g(.39))
        start=[a,b,c,e]
        init=len(self.ink)
        def bend(A,B,k=.16):
            delta=B-A
            return A+delta*self.u(.36,.69)+1j*delta/abs(delta)*self.g(k*min(1.43,.2*sqrt(abs(delta))))
        def long(A,B):
            return [A,bend(A,B,.244),B]
        roll=self.rn()
        if roll<.40:
            z=a+complex(self.u(-.31,.2),self.u(.08,1.05))
            self.pen([z,bend(z,e),e+.02j,bend(e,c,.292),c],col,w,d,True)
            self.pen([a+self.g(.46),bend(a,b,.292),b-.6,b+.03j,bend(b,c),c+1j*self.g(.63)],col,w*self.u(.87,1.05),d,True)
        elif roll<.75:
            r=.66*self.u(.65,1.54)
            # Round the inside of a quick turn.
            self.pen([a+self.g(.72),bend(a,b,.289),b-r*1.1,b,b+1j*r,bend(b,c),c-1j*r,c,c-1.6*r,bend(c,e,.35),e+r,e,e-1.8j*r,bend(e,a),a+1j*self.g(.46)],col,w,d)
        else:
            for pt,pq in ((a,b),(e,c),(a,e),(b,c)):
                dv=(pq-pt)/abs(pq-pt)
                self.line(pt+dv*self.g(.55),pq+dv*self.g(.35),col,w,d,rough*1.12,extra=.09)
        if self.prob(.23):
            self.line(e+.3j+self.u(1,3),e+(c-e)*self.u(.56,.92)+self.g(.29)*1j,col,w*.68,d*.66,.231)
    def brace(self,x,y,h,col=BLUE,w=.31,d=.92,right=False):
        off=self.g(.031)
        pts=[(2.4,0),(1,.05),(.5,.188),(.5,.4+off),(-.32,.48+off),(-1.6,.5+off),(-.3,.525+off),(.6,.64+off),(.5,.85),(.91,.957),(2.3,1)]
        if self.num==14:
            pts=[(2.8,0),(1.2,.042),(.75,.153),(.74,.318),(-.08,.487),(-2.31,.545),(-.372,.58),(1.06,.693),(1.36,.897),(1.81,.974),(3.38,1)]
        if self.num==10:
            pts=[(2.76,.006),(1.27,.079),(.832,.191),(.74,.316),(.36,.42),(-1.06,.486),(-.889,.506),(-.155,.548),(.74,.59),(.95,.83),(1.75,.933),(4.1,1)]
        if self.num==9:
            pts=[(3.1,-.005),(1.55,.032),(.925,.119),(.71,.289),(.46,.382),(-.14,.42),(-1.85,.448),(-.24,.473),(.58,.536),(.7,.788),(1.52,.962),(2.93,1.)]
        pts=[(a+self.g(.17),b+self.g(.008)) for a,b in pts]
        self.pen([complex(x+(a*(-1 if right else 1))*min(1.48,h/24),y+b*h) for a,b in pts],col,w,d)
        key,path=self.ink[-1]
        q=random.Random(self.seed+x*y)
        ang=q.uniform(-.041,.033)
        swell=q.uniform(-.31,.27)
        wd=q.uniform(.89,1.14)
        self.ink[-1]=(key,[(x+(a-x)*wd+(b-y-h*.5)*ang+swell*sin((b-y)*7.52/h),b,sw,op) for a,b,sw,op in path])
    def check(self,x,y,col=RED,s=1):
        self.pen([complex(x,y),complex(x+1.25*s,y+1.34*s),complex(x+3.45*s,y-2.21*s),complex(x+4.1*s,y-2.92*s)],col,.342,.95,True)
        key,path=self.ink[-1]
        n=random.Random(x*3+y+.3)
        wd=n.uniform(.87,1.285);dh=n.uniform(.77,1.12);ang=n.uniform(-.235,.133)
        self.ink[-1]=(key,[(x+(px-x)*wd+ang*(py-y),y+(py-y)*dh-.24*ang*(px-x),sw,op) for px,py,sw,op in path])
    def plan(self,seq,s,mathmode=False,slant=None,compact=1,flow=0):
        # Make the pen positions before writing. Random offsets are local to a word.
        x=0;slots=[]
        previous=' '
        slant=self.slant if slant is None else slant
        wordslant=slant+self.g(.041);height=1+self.g(.037)
        wide=self.wide+self.g(.06)
        lower='abcdefghijklmnñopqrstuvwxyzáéíóúü'
        word=0
        follow=0
        strokeang=self.g(.035)
        for idx,c in enumerate(seq):
            if isinstance(c,tuple):
                tag,a,b=c
                j=s*self.movement.uniform(.579,.838) if tag=='_' else (s*.936 if tag=='@' else s*.966)
                aa,wa=self.plan(a,j,mathmode,slant,compact,flow+1)
                bb,wb=self.plan(b,j,mathmode,slant,compact,flow+1)
                if tag=='_':
                    x+=.043*s;ww=max(wa,wb)+.12*s
                elif tag=='@':ww=max(wa,wb)+.89*s
                elif tag=='$':ww=wa+1.754*s
                else:
                    if previous=='J':x+=.389*s
                    ww=wa+.155*s
                slots.append((tag,x,ww,s,aa,wa,bb,wb))
                x+=ww
                previous=tag
                continue
            if c==' ':
                x+=s*((self.u(.627,1.601) if not mathmode else self.u(.463,1.24)) if c==' ' else self.u(.232,.442))
                previous=' ';word+=1
                wordslant=.566*wordslant+.434*slant+self.g(.029);wide=.24*wide+.76*self.wide+self.g(.061);height=.59*height+.41+self.g(.042)
                strokeang=self.g(.029);follow=0
                continue
            if c not in FORMS:raise ValueError((c,''.join(str(q) for q in seq)))
            f=self.r.choice(FORMS[c])
            if c=='E':f=FORMS[c][self.movement.choice([0,2])]
            if mathmode and c in 'srybgd' and len(FORMS[c])>1:f=FORMS[c][1 if c in 'rbodg' else 0]
            cw,paths=f
            num=c.isdigit()
            lc=c in lower
            script=lc and not mathmode
            join=False
            if previous in lower and lc and not mathmode:
                if previous in 'aábcdeéhíiklmnñopstuúüvy' and c in 'aceéghíilmnñoópqrstuváúübyd':
                    sy=paths[0][0][1]
                    py=slots[-1][3][0][-1][1]
                    if previous in 'opb' and py>4 and sy<4.2:ch=.05
                    elif previous in 'o' and py<5:ch=.053
                    elif c in 'aácdgóoq' and py<5.5:ch=.26
                    elif c in 'btph' and sy>11:ch=.12
                    elif c in 'íimnñruúüv':ch=.75
                    elif c in 'eél':ch=.84
                    elif c=='s' and sy<6:ch=.84
                    elif c in 's':ch=.13
                    else:ch=.47
                    join=self.prob(ch)
            if previous in 't' and c=='t':x+=.089*s
            if previous in 'r' and lc and not mathmode:
                x-=(.182 if c in 'aoóegáécd' else .093)*s
            elif previous in 'ov' and c in 'oaeécd' and not mathmode:x-=.095*s
            elif previous in 'b' and c in 'r' and not mathmode:x-=.072*s
            if c in 'ieé' and previous in 'gdlnhmta' and not join:x+=.067*s
            if c in 'sta' and previous in 'iupleem' and not join:x+=.053*s
            if previous in 'DOPQTVW' and c in 'oaeíu' and not mathmode:x-=.118*s
            if previous=='|' or c=='|':x+=.08*s
            ww=cw/10*wide*(1+self.g(.074 if num else .078))*compact
            ht=s*height*(1+self.g(.058 if num else .066))
            if num:ht*=1.011
            if previous==c=='0':
                ht=.72*slots[-1][4]+.28*ht
                ww=.437*slots[-1][5]*cw/s+.563*ww
            if c in '·,.;:':ht=s*(1+self.g(.046))
            if c in '+-=±≠<>≤≥≈→⇒':x+=s*.127
            if c in '(),[]':ww*=.86
            if c in '°':ww*=.86
            if c in '.,':ww*=.87
            if c=="'" and previous=="'":x+=.128*s
            if c=='·' or previous=='·':x+=.184*s
            if c=='·':dw=.359*s
            if c=='°':x-=.028*s
            if c in '.,;':x-=.021*s
            if c=='1':ww*=.99
            if c.isupper() and c not in 'IJ':ww*=.971
            if previous in 'iílrt' and c in 'aocdqeé':x-=.046*s
            if c in 't' and previous not in ' ':x+=.016*s
            gap=(.225 if script else .246)
            if num:gap=.308
            if c in "bdmnklahieucúp":gap+=.031
            if c in '+-<>≠=±≤≥≈→⇒':gap=.337
            if c in '·/':gap=.202
            if c=="'":gap=.166
            if c in '.,':gap=.175
            if c=='1':gap=.288
            if c==',' and idx+1<len(seq) and isinstance(seq[idx+1],str) and seq[idx+1].isdigit():gap=.198
            if c=='R' and previous=='R':x+=(.16+self.g(.088))*s
            if previous=='R' and c=='1':x+=.14*s
            if previous=='_' and c in ',.;':x+=.268*s
            if c=='0' and previous=='0':gap=.264
            if join:x-=s*self.u(.008,.066)
            if c in 'mw':ww*=.99
            follow=.73*follow+self.g(.026 if num else .037)
            sl=wordslant+self.g(.037 if not num else .032)+follow+self.slope
            if not script:
                sl*=.83 if num or mathmode else .86
            if c in '+-<=>±≈':sl*=.5
            if previous==c=='0':sl=.252*sl+.748*slots[-1][6]
            dw=ww*s
            oy=(self.g(.039 if lc else .045)+.27*follow)*s
            slots.append(('L',x,c,paths,ht,dw/cw,sl,oy,join,word))
            x+=dw+s*max(.049,(gap+self.g(.09 if num else .071))*compact)
            previous=c
        if not mathmode:return handwriting.phrases(self,slots,s,x,curve)
        return slots,x

    def text(self,x,y,txt,s=None,col=None,mathmode=False,align='l',mw=None,tilt=None,weight=1,opacity=None,force=None,compact=1,slant=None,under=False,style=None,wave=1,record=True,grid=None):
        s=self.font if s is None else s
        col=self.inkcolor if col is None else col
        if not txt or not txt.strip():return 0
        # The duration of one line does not alter the next diagram.
        self.counttext+=1
        outer=self.r,self.penn,self.movement,self.recents
        token=self.seed*16180339+73177*self.counttext+37
        self.r=random.Random(token)
        self.rn=self.r.random
        self.penn=random.Random(token+43089)
        self.movement=random.Random(token+773911)
        self.recents={}
        self.series=0
        if style=='cap':
            slant=self.slant*.62
        raw=unicodedata.normalize('NFC',txt)
        oldy=y
        if grid is None:grid=False
        if grid:
            y=self.grid(y,.242 if s>2 else .221)
            if align=='l' and x<36:x+=self.margin+self.g(.76)+.68*sin(y*.083+self.flowphase)
        if len(txt)>8 and wave==1 and not mathmode:s*=1+self.g(.022)
        if not mathmode and len(txt)>3 and wave>.79:
            rate=[1,.98,1.027,1.043,.965,1.001,1.012,1.069,1.101,.978,1.049,.966,.951,1.006,1.083][(self.num-1)%14+1]
            s*=1+(rate-1)*(.5 if s>2.376 else 1.)
            s*=1+.034*sin(self.counttext*.326+self.num*.713)
        if mathmode and len(txt)>6 and s>1.92:
            s*=1+.019*cos(self.counttext*.315+self.num*2.13)+[0,.006,-.005,.036,-.007,0,.029,.045,.018,-.026,.025,.021,-.014,-.006,.012][(self.num-1)%14+1]
        self.timem+=len(txt)
        self.linepress=.842*self.linepress+self.g(.021)
        self.handangle=.78*self.handangle+self.g(.035)
        if slant is None:slant=self.slant+.053*sin(self.timem/197)+self.handangle
        plan,width=self.plan(parse(raw,mathmode),s,mathmode,slant,compact)
        stretch=1 if force is None else force/width
        if mw is not None and width*stretch>mw:
            stretch=mw/width
            if stretch<.817:self.over.append(f'{y:5.1f}  {width:.2f} to {mw:.2f} ({stretch:.2f}) {raw}')
        left=x-stretch*width*{'l':0,'r':1,'c':.5}[align]
        begin=len(self.ink)
        baseline=self.g(.09)*wave
        if tilt is None:
            tilt=self.g(.0103 if width>82 else .0156)*wave-.00248
            if wave>.7 and (len(raw)>7 or y<22):
                # Page held obliquely to the desk, with a new reference
                # after the writer pauses to set up a construction.
                slope={1:-.009,2:.013,3:.017,4:-.002,5:.014,6:-.019,7:-.023,8:.024,9:-.025,10:.01,11:-.013,12:.017,13:-.017,14:.018,15:-.017,16:.021}.get(self.num,.0)
                drift=.019*cos(.0364*y+self.num*.78)+.012*sin(.072*y-self.num*.97)
                if self.num in (4,5,6,7,15) and len(raw)<24:drift*=.514
                mult=.93 if not mathmode else (.56 if '@' in raw else .737)
                tilt+=mult*(slope+drift)
        wx=self.u(.123,.267);px=self.u(.0,6.28);amp=self.u(.047,.112)*wave*s
        freq=self.u(.047,.094);phase=self.u(0,6.28)
        wt=weight*self.nib*(clamp((s/2.1)**.33,.79,1.25))*(1+self.g(.022)+self.linepress)
        if opacity is None:opacity=clamp(self.dark+self.g(.022)+self.linepress,.746,1)
        def lift(val):
            return baseline+tilt*(val-width*.32)+amp*(sin(wx*val+px)+1.2*sin(freq*val+phase)+.42*cos(.54*val+2*phase))
        def actual(h,v):return complex(left+stretch*h,y+v+lift(h))
        def do(slots,xx,yy,scale,sw):
            path0=[];others=[];lastword=-1;lastnum=scale;lastsla=slant
            choro=0;last=0
            prev=''; prevwx=None; prevsy=None; gapshift=0; wordedge=None;prevgl=[];numshift=0
            def deposit():
                if path0:self.lay(curve(path0,step=.074,tension=self.u(.956,1.22)),col,sw*(1+choro*.3),opacity+choro)
                for other in others:self.lay(curve(other,step=.079,tension=self.u(.9,1.185)),col,sw*self.u(.89,1.047),opacity+choro)
                path0.clear();others.clear();self.glyphgroup=None
            priorw=0;priorh=0;priordy=0;priorcw=0;pron=0;zerorun=[];runhead=0
            for current,item in enumerate(slots):
                if item[0]=='W':
                    deposit();prev='';prevwx=None;gapshift=0;wordedge=None
                    _,x1,traces,word,wordtext=item
                    z=xx+x1
                    ptone=self.g(.013)
                    for trace in traces:
                        poses=[(actual(z+val.real,yy-val.imag),k) for val,k in trace]
                        self.lay(curve(poses,step=.074,tension=self.u(.94,1.169)),col,sw*(1+ptone*.47),opacity+ptone)
                    continue
                if item[0]!='L':
                    deposit();prev='';prevwx=None;gapshift=0;wordedge=None
                    tg,x1,W,S,A,wa,B,wb=item
                    atx=x1+xx
                    if tg=='_':
                        do(A,atx+self.u(-.114,.204)*S,yy+self.u(.398,.877)*S,.712*S,sw*self.u(.827,.956))
                        do(B,atx+self.u(.014,.443)*S,yy-self.u(.846,1.353)*S,.712*S,sw*self.u(.753,.944))
                    if tg=='@':
                        def high(seq):
                            return any(type(c)==tuple and c[0] in ('@','$') for c in seq)
                        ty=2.97 if any(u[0]=='@' for u in A) else (2.03 if any(u[0]=='_' and u[4] for u in A) else 1.55)
                        by=3.14 if any(u[0]=='@' for u in B) else 2.56 if high(B) or any(t[0]=='_' and t[6] for t in B) else 1.628
                        cy=yy-.658*S
                        self.line(actual(atx+.103*S,cy+self.g(.036*S)),actual(atx+W-.103*S,cy+self.g(.029*S)),col,sw*.906,opacity,.081)
                        do(A,atx+(W-wa)*.5+self.g(.22),yy-ty*S,.936*S,sw*.966)
                        do(B,atx+(W-wb)*.5+self.g(.25),yy+by*S,.936*S,sw*.966)
                    if tg=='$':
                        z=2.713 if any(q[0] in '_$' and q[0]=='_' and q[2] for q in A if isinstance(q,tuple)) else 1.968
                        if any(q[0]=='@' for q in A if isinstance(q,tuple)):z=3.45
                        fx=hands.root(self,actual,atx,yy,W,sw,opacity,col,S,z)
                        do(A,atx+(fx+.443)*S,yy,.966*S,sw*.986)
                    if tg=='&':
                        do(A,atx,yy,.966*S,sw*.99)
                        z=2.215 if any(q in 'ABCDGHJKLMNOPRSTUVWXYZ' for q in A if isinstance(q,str)) else 1.65
                        self.arrow(actual(atx+.15*S,yy-z*S),actual(atx+.1*S+W,yy-z*S-.05*S),col,sw*.83,opacity,1.1,.54,False,.04)
                    continue
                _,x0,ch,paths,height,sx,sl,dy,join,word=item
                if not join:deposit()
                self.runserial+=1;self.glyphgroup=(self.runserial,ch,raw)
                newword=(word!=lastword)
                if newword:
                    lastword=word;choro=self.g(.015);prevwx=None;gapshift=0
                x0+=gapshift
                if newword or ch not in '0123456789,' or prev not in '0123456789,':
                    numshift=0
                x0+=numshift
                gl=[]
                traced=ch in motiondata.pool and ch not in 'l'
                if ch in series.forms:
                    paths=series.signs(self,ch)
                    if ch in '(),':sl*=.826
                    if ch=='/':sl*=.79
                    if ch in '=-+':sl*=.509
                if traced:
                    if ch.isdigit() or ch=='R':
                        startsg=prev!=ch or newword
                        if startsg:
                            runhead=current
                            pron=1
                            while current+pron<len(slots) and slots[current+pron][0]=='L' and slots[current+pron][2]==ch and slots[current+pron][-1]==word:pron+=1
                            if ch=='0' and pron>=3:zerorun=series.zeros(self,current)
                        pos=current-runhead
                        seq=None
                        if pron>=2:
                            groups={'1':[5,39,65,57,20],'8':[7,3,22,10],'9':[13,23,47],'R':[14,2,18]}
                            if ch in groups:
                                keys=groups[ch]
                                k=(pos+(0 if pron>2 or ch=='R' else (self.counttext+current-pos)%len(keys)))%len(keys)
                                seq=keys[k:k+1]
                        paths=motiondata.glyph(self,ch,seq)
                        if pron>=3 and ch=='0' and pos<3:
                            paths=zerorun[pos]
                            sl*=.928
                    else:paths=motiondata.glyph(self,ch)
                    if ch=='0':sl=.452*sl+.548*(slant+.026)
                    if ch.isdigit():
                        sl=(slant+.018)*.315+sl*.685
                        height=.167*scale+.833*height
                        if prev.isdigit() and not newword:
                            height=.625*height+.375*lastnum
                            sl=.503*sl+.497*lastsla
                            dy=.711*dy+.289*priordy
                        lastnum=height;lastsla=sl
                    if ch.isdigit() or ch=='R':
                        if pron>1 and pos>0:
                            sx=.83*sx+.17*priorw
                            dy=.73*dy+.27*priordy
                            sl=.56*sl+.44*priorsl
                            height=.81*height+.19*priorh
                        priorw=sx;priorh=height;priordy=dy;priorsl=sl;priorcw=FORMS[ch][0][0]
                bend=self.g(.299 if ch.isdigit() else .31)
                swing=self.g(.041 if ch.isdigit() else .046)
                for path in paths:
                    pen=[]
                    az,ay=self.g(.258),self.g(.29)
                    if len(path)==2 and len(paths)>1:az*=1.38;ay*=1.16
                    dxn=self.g(.35)
                    if traced or ch in series.forms:dxn*=.36;bend*=.424;swing*=.53;az*=.622;ay*=.682
                    for i,(cx,cy,hard) in enumerate(path):
                        ax=(cx+self.g(.037 if traced or ch in series.forms else .271)+az+dxn*sin(.33*cy)+bend*.015*cy*(15-cy))*sx
                        gy=(cy+self.g(.039 if traced or ch in series.forms else .31)+ay+cx*swing)*height/10
                        ax+=sl*gy
                        pos=actual(xx+x0+ax,yy+dy-gy)
                        pen.append((pos,hard))
                    gl.append(pen)
                if prevgl and ch.isdigit() and prev.isdigit() and not newword:
                    # Control the white space inside a single string of digits
                    # at the height of the nearest ink rather than by type width.
                    def boundary(paths,sign):
                        border={}
                        for stroke in paths:
                            for (a,k),(b,k2) in zip(stroke,stroke[1:]):
                                div=max(1,int(abs(a-b)*5.8))
                                for j in range(div+1):
                                    t=a+(b-a)*j/div
                                    row=round(t.imag*5)
                                    border[row]=max(border.get(row,-1e3),sign*t.real)
                        return border
                    old=boundary(prevgl,1);cur=boundary(gl,-1)
                    dist=min((-old[ln]-cur[ln] for ln in old if ln in cur),default=.33*scale)
                    rr0=random.Random(self.seed*31+self.counttext*12347+current*167)
                    # Use a varying beat for a long number. A pause before the
                    # second group of three is common when copying a result.
                    k=current
                    while k>0 and slots[k-1][0]=='L' and slots[k-1][2].isdigit() and slots[k-1][-1]==word:k-=1
                    digit=current-k
                    phrase=random.Random(self.seed*71+self.counttext*23927+k*185)
                    pause=phrase.choice((2,3,3,3,4,0))
                    base=phrase.uniform(.249,.363)
                    beat=rr0.uniform(-.113,.086)
                    if digit==pause:beat+=phrase.uniform(.06,.269)
                    if digit>pause:beat-=.03
                    lo=max(.37,scale*(base+beat))
                    if (prev+ch) in ('94','49','32','29','74','47'):lo+=.121
                    if prev==ch:lo=max(lo,scale*self.u(.144,.212))
                    hi=max(lo,lo+rr0.uniform(.015,.149)*scale) if ch!='1' and prev!='1' else max(lo,.612*scale)
                    if prev==ch:
                        hi=min(hi,max(lo,self.u(.346,.641)*scale))
                    push=0
                    if dist<lo:push=(lo-dist)*.965
                    if dist>hi:push=(hi-dist)*.879
                    push=clamp(push,-1.17*scale-numshift,(1.13 if current+1<len(slots) and slots[current+1][0]=='L' and slots[current+1][2].isdigit() else .921)*scale-numshift)
                    if abs(push)>.002:
                        gl=[[(a+push,k) for a,k in part] for part in gl]
                        numshift+=push/stretch
                prevgl=gl
                if newword and not mathmode and wordedge is not None:
                    leftedge=min(z.real for part in gl for z,_ in part)
                    inter=leftedge-wordedge
                    target=(.847+.092*cos(x0*.83+word)) * scale
                    need=max(0,min(.66*scale,target-inter))
                    if need>.003:
                        gl=[[(p+need,h) for p,h in e] for e in gl]
                        gapshift+=need/stretch
                # A partially joined hand. On an oval the connector stops at
                # the left shoulder, then travels around the top, not through the counter.
                if (not mathmode and ch.islower() and prevwx is not None and
                     prev.islower() and ch not in 't' and prev not in 't'):
                    selected=[z.real for z,_ in gl[0] if actual(x0+xx,yy).imag-.87*scale<z.imag<actual(x0+xx,yy).imag+.28*scale]
                    edge=min(selected,default=min(z.real for z,_ in gl[0]))
                    delta=edge-prevwx
                    goal=scale*(.115 if join else .235)
                    allowance=scale*(.099 if join else .08)
                    shift=clamp((goal-delta)*.78,-.235*scale,.19*scale) if abs(goal-delta)>allowance else 0
                    shift=clamp(shift,-.415*scale-gapshift,.457*scale-gapshift)
                    if abs(shift)>.004:
                        gl=[[(p+shift,h) for p,h in e] for e in gl]
                        gapshift+=shift/stretch
                selected=[z.real for z,_ in gl[0] if actual(x0+xx,yy).imag-.88*scale<z.imag<actual(x0+xx,yy).imag+.28*scale]
                prevwx=max(selected,default=max(z.real for z,_ in gl[0]))
                wordedge=max(z.real for part in gl for z,_ in part)
                prev=ch
                if ch in '·' and len(gl[0])>=2:
                    deposit()
                    ref=gl[0][0][0]
                    self.lay([ref-.044j,ref+.089-.071j,ref+.053+.091j,ref],col,sw*1.299,.989,'trace')
                    others.clear();continue
                if join and path0:
                    a=path0[-1][0];b=gl[0][0][0]
                    if ch in 'acdoógáq' and b.real-a.real>.539*scale:
                        far=min(z.real for z,_ in gl[0])
                        if a.real<far+.1*scale and b.imag<a.imag:
                            path0.append((complex(far+.165*scale,b.imag+.073*scale),False))
                            path0.append((complex(far+.388*scale,b.imag-.084*scale),False))
                            a=path0[-1][0]
                    e=b-a
                    if abs(e)>1.27*scale or (e.imag>.31*scale and e.real<.05*scale):
                        deposit()
                    else:
                        if e.imag<-.23*scale and e.real>.124*scale:
                            z=a+.48*e+complex(.043*scale,.063*scale)
                            path0.append((z,False))
                        if abs(e)<.112*scale and len(gl[0])>2:
                            path0.pop()
                path0+=gl[0];others.extend(gl[1:])
            deposit()
        do(plan,0,0,s,wt)
        movement.breathe(self,begin,left,y,width*stretch,s,raw,mathmode,col,tilt)
        series.settle(self,begin)
        if under is not False and under is not None:
            color=col if under is True else under
            depth=1.04 if any(c in "gjpqy" for c in txt) else .62
            z0=actual(.01,depth*s);z1=actual(width-.04,depth*s)
            self.line(z0+self.g(1.09),z1+self.g(1.07),color,wt*self.u(.75,1.027),opacity,self.u(.12,.291),extra=.38)
            self.underline_motion(writing=True)
            key,path=self.ink[-1]
            L=path[-1][0]-path[0][0]
            if abs(L)>.01:
                def match(px):return path[round(clamp((px-path[0][0])/L,0,1)*(len(path)-1))][1]
                adj=max([0]+[py-match(px)+.833 for c,trace in self.ink[begin:-1] for px,py,_,_ in trace])
                if adj>0:self.ink[-1]=(key,[(px,py+adj,sx,ox) for px,py,sx,ox in path])
        pts=[(px,py) for c,p in self.ink[begin:] for px,py,_,_ in p]
        if pts:
            x0=min(t[0] for t in pts);x1=max(t[0] for t in pts);y0=min(t[1] for t in pts);y1=max(t[1] for t in pts)
            self.lastBounds=(x0,y0,x1,y1)
            if x1>204 or x0<5 or y1>291 or y0<4:self.over.append(f'Out of bounds {(x0,y0,x1,y1)} {raw}')
            if record:
                self.logs.append(f'{x0:6.2f} {y0:6.2f} {x1:6.2f} {y1:6.2f} {stretch:5.2f} {col} {raw}')
                self.lines.append((self.lastBounds,raw,begin,len(self.ink)))
        self.r,self.penn,self.movement,self.recents=outer
        self.rn=self.r.random
        return width*stretch
    def m(self,x,y,txt,s=2.14,**kw):
        return self.text(x,y,txt,s,mathmode=True,**kw)
    def t(self,x,y,txt,s=2.12,**kw):
        return self.text(x,y,txt,s,**kw)
    def underline_motion(self,another=False,writing=False):
        color,pts=self.ink[-1]
        span=abs(pts[-1][0]-pts[0][0])
        if span<3:return
        r=random.Random((self.counttext*653269)+self.num*132791+int(another)*1327)
        phase=r.uniform(.2,6.1)
        u=r.uniform
        # The pen sweeps left to right then returns for part of the length.
        right=u(-1.07,1.81);left=u(-1.87,1.39)
        if another:
            right=u(-.213,.073)*span
            left=u(-.12,.37)*span
        bow=u(-.382,.771)*min(1,span/18)
        sh=u(-.18,.34) if not another else u(-.378,.406)
        ga=u(.863,1.158);peak=u(.07,.26);slip=u(.081,.97)
        lift=u(.28,.71)
        tap=u(.041,.329)
        out=[]
        for i,(x,y,w,d) in enumerate(pts):
            t=i/(len(pts)-1)
            short=1-lift*(t if not another else (1-t))**11
            base=1-tap*((1-t) if not another else t)**14
            f=(.918+peak*sin(5.18*t+phase)+.113*sin(2.84*t+phase*.6)+.096*cos(15.8*t+phase))*short*base
            if not another:f+=.104
            roll=sin(pi*t)*bow+sh*(2*t-1)+.094*sin(t*9.84+phase)
            pull=.87 if not writing else .48
            if another:roll+=.32*t+.18
            fade=1-.541*exp(-((t-slip)*span/1.94)**2) if span>22 else 1
            out.append((x+(1-t)*left+t*right,y+roll*pull+.182,max(.092,w*ga*f),d*(.58+.45*f*fade)))
        if another:out.reverse()
        self.ink[-1]=(color,out)
    def mark(self,x,y,txt,s=2.1,mode='line',accent=RED,mm=True,**kw):
        w=self.text(x,y,txt,s,mathmode=mm,**kw)
        a,b,c,d=self.lastBounds
        base=d+.17
        if mode=='line' or mode=='two':
            self.line(complex(a-.47,base+.93),complex(c+.3,base+.69),accent,.296,.855,.172,.51)
            self.underline_motion()
            if mode=='two':
                self.line(complex(a+1.3,base+1.59),complex(c-1.6,base+1.26),accent,.252,.825,.203,.28)
                self.underline_motion(True)
        if mode=='box':
            sx=self.u(1.9,3.8);sy=self.u(1.34,2.4)
            self.box(a-sx,b-sy,c-a+sx+self.u(1.9,3.9),d-b+sy+self.u(1.35,2.26),accent,self.u(.262,.336),.934,.251)
        if mode=='oval':self.circle(complex((a+c)/2,(b+d)/2),(c-a)/2+1.93,accent,.304,.87,.19,(d-b)/2+1.56,0)
        return w
