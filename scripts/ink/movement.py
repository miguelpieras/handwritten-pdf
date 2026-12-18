from math import *
import random

def limit(x,b):return max(-b,min(b,x))
def breathe(p,first,x,y,w,s,raw,math,col,tilt):
    # A line is made in runs, beginning after the writer repositions
    # their hand. Correlated pace and angle across a few words.
    if len(p.ink)<=first:return
    r=random.Random(632713*p.seed+9981*p.counttext)
    u=r.uniform
    def g(sigma):return limit(r.gauss(0,sigma),sigma*2.348)
    frac='@' in raw or '%{' in raw
    realtext=not math and len(raw)>2
    table=getattr(p,'table_cells',False) and len(raw)<=10
    height=(.899 if table else 1.0 if realtext else .784 if not frac else .457)
    sway=(.977 if realtext else .821 if not frac else .607)
    speed=u(.854,1.255)
    roll=u(.7,1.1)
    t0=u(0,6.284)
    t1=u(0,6.284)
    t2=u(0,6.284)
    t3=u(0,6.284)
    t4=u(0,6.284)
    a0=u(.134,.274);a1=u(.29,.585);a2=u(.052,.109)
    bump=u(.86,1.23)
    baseline=y
    # Curve over the pivot of the forearm. The angle of the strokes
    # follows the local reach rather than resetting after each blank.
    tabledrift=0
    if table:
        tabledrift=.067*sin(.21*y+.37*x)+.035*speed*cos(.113*y+.19*x)+g(.036)
    scale_bias=(.047*sin(p.num*11.229+p.counttext*.213) if not table and realtext else 0)
    common=0
    # Letter size changes with pressure and speed over a run, and with
    # other calculations written at the same time.
    bendangle=.056*cos(.0519*y+p.num*.8436)+.041*sin(.1064*y+p.num*2.166)
    pressure=.059*cos(.044*y-p.num*.887)+.037*sin(.079*y+.846*p.num)
    shape=(.058*cos(.051*y+.731*p.num)+.044*sin(.075*y-1.11*p.num))
    scale_bias+=shape*(1 if realtext else .891 if not frac else .48)
    if realtext or len(raw)>6:scale_bias+=g(.026)
    if not realtext and not frac:scale_bias+=.027
    if realtext:scale_bias+=.034
    free=1.38 if len(raw)>7 and not frac else 1.169
    punch=r.random()
    index=u(.08,.92)*w
    lean=(.035 if realtext else .009)+ (g(.022)+bendangle*.58 if p.num in (11,14) else g(.028)+bendangle)
    emph=u(.11,.189)
    stress=1.0+g(.013)
    # Retrace certain stops. The unloaded part of the nib leaves a
    # fine dry streak before the turn and a heavier pool after it.
    for i in range(first,len(p.ink)):
        colour,path=p.ink[i]
        common=.785*common+g(.013)
        stroke0=path[0][0]
        speedbias=.018*cos(a0*stroke0+1.015*t0)+g(.012)
        xx0,yy0=path[0][0],path[0][1]
        xx1,yy1=path[-1][0],path[-1][1]
        long=abs(xx0-xx1)>4.47 and abs(yy0-yy1)<1.9
        if long and (max(y0 for x0,y0,_,_ in path)-min(y0 for x0,y0,_,_ in path))>1.28:long=False
        if long:
            drop=u(-.207,.207)
            bow=u(-.135,.145)
        length=len(path)
        # Response of the pen to changes of speed.
        trailing=g(.049)
        jag=g(.026)
        jmax=max(length-1,1)
        leave=r.random()<.047 and length>33
        pause=r.random()<.093 and length>18 and colour==0
        raised=r.random()<.129
        res=[]
        for j,(xx,yy,nib,dark) in enumerate(path):
            q=xx-x
            dt=j/jmax
            v=yy-(baseline+q*tilt)
            sv=sin(t0+q*a0);cv=cos(t1+q*a1)
            sw=sin(t3+q*a2)
            band=cos(.345*q+t2)
            # Width of the word and height of its arches change together.
            # Downstrokes tend to lean slightly more with a longer reach.
            dh=height*(.038*sv+.021*cv+.040*sw)+tabledrift+scale_bias
            da=sway*(.041*sw+.022*sv-.017*cv+lean)
            dx=.226*sv+.097*cv+.055*band
            dy=bump*free*(.122*band-.212*sw+.094*cv)
            if frac:dy*=.71
            if len(raw)<4:dx*=.415;dy*=.51
            px=xx+dx-.87*v*da
            py=yy+dy+v*dh
            if long:
                py+=dt*drop+sin(dt*pi)*bow
            weight=common+.047*sw+speedbias+.039*band+.027*sv+pressure
            if punch<.254 and len(raw)>15:
                l=(q-index)/7.6
                weight-=.071*exp(-l*l)
            aa=max(j-3,0);bb=min(length-1,j+3)
            vx=path[bb][0]-path[aa][0]; vy=path[bb][1]-path[aa][1]
            sp=hypot(vx,vy)+.01
            nz=min(.6,max(0.,(.369-sp)*2.1))
            side=(vy+.146*vx)/sp
            if not long:
                weight+=.034*side+.087*nz
                if leave and j<4:weight+=.28*(4-j)/4
                if pause and j>jmax-3:weight+=.37*(j-jmax+3)/3
                if raised and j>jmax-11:weight-=.193*(j-jmax+11)/11
            ink=nib*(1.013+.95*weight)
            dep=dark*(1+.462*weight)
            res.append((px,py,max(ink,.031),max(.04,min(1.37,dep))))
        p.ink[i]=(colour,res)
