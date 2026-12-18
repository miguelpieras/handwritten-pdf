from math import *
from random import Random

def bound(x,d):
    return min(d,max(-d,x))

def gcap(p,orig):
    # A G is a C with a varying width, a turn and a short bar.
    p.seq_g=getattr(p,'seq_g',-1)+1
    r=Random(967*dseed(p)+p.seq_g*1673)
    u=r.uniform
    wide=u(9.8,12.76)
    high=u(14.24,15.92)
    c=u(3.21,6.8);leg=u(6.11,8.49)
    end=u(4.5,8.14)
    order=p.seq_g%3
    r0=u(9.49,11.31)
    first=[(r0,u(11.3,14.4),0),(u(8.13,9.3),high-.24,0),
           (c,high,0),(1.4,u(9.84,12.64),0),(u(-.24,1.14),u(3.31,6.31),0),
           (u(1.63,3.98),u(.11,.87),0),(u(5.36,6.76),u(-.33,.68),0),
           (wide-.94,u(1.39,3.66),0)]
    if order==0:
        first+=[(wide,leg,1),(.62*wide,leg-.14,0),(end-1.,leg-.2,0)]
        return [first]
    if order==1:
        first+=[(wide,leg-.79,0)]
        return [first,[(end,leg+.8,0),(wide*.76,leg+.96,0),(wide+.8,leg,0)]]
    first +=[(wide+.1,leg-.48,0),(wide-.27,leg+.34,0),(.72*wide,leg,0),(end,leg-u(.07,.88),0)]
    return [first]
def dseed(page):
    return page.seed*341+page.counttext*5171


def phrase(p,word,s,traces,w):
    # Work in units of one lower-case letter height above the line.
    r=Random(dseed(p)*109+word[0][-1]*763)
    u=r.uniform
    def g(dev):return bound(r.gauss(0,dev),2.18*dev)
    text=''.join(v[2] for v in word)
    t0=word[0][1]
    end=(t0+w)
    h=max(.44,w/s)
    motion=getattr(p,'motion',0)
    # A release at punctuation, then a different slope at the next attack.
    pace=.634*motion+g(.31)+.063*min(4,len(word)-4)
    if t0<1:pace=pace*.43-.122
    p.motion=bound(pace,1.08)
    rhythm=.219*sin(p.num*.41+p.counttext*.28)+.183*cos(t0*.079+1.86*p.num)
    slant=bound(g(.042)+.048*pace+.064*rhythm,.118)
    k=1+bound(.042*rhythm-.061*pace+g(.047),.139)
    span=1+bound(.024*pace+g(.041),.108)
    # Increase the downstroke for initial capitals. An ascender or a
    # descender often reaches further than the other strokes in the word.
    first=text[0].isupper()
    low=g(.104);high=g(.094)+.019*pace
    flutter=g(.038);press=g(.042)
    reach=g(.058)
    skew=g(.058)
    starts=g(.027)
    lead=g(.063)
    ph=u(.01,2*pi)
    f=u(.83,1.86)
    f2=u(1.71,2.978)
    amp=u(.041,.094)
    init=.04+g(.036)
    drift=g(.108)
    final=bound(g(.105)+.08*pace,.199)
    # Opening and closing pressure are not the same. The two sides
    # of loops drift relative to one another over a long stroke.
    moves=[]
    for j,tr in enumerate(traces):
        if not tr:continue
        one=[]
        m=len(tr)
        mark=m<=3 and all(z.imag>1.08*s for z,_ in tr)
        tmp=g(.051) if not mark else g(.1)
        curl=g(.048)
        for t,(z,b) in enumerate(tr):
            x=z.real/s
            y=z.imag/s
            q=x/h
            leadin=max(0,1.06-x)
            endrun=max(0,min(1.,x-h+1.27))
            u0=sin(.61*ph+f*x)
            u1=cos(f2*x+ph)
            yd=y*(k+.038*u0+flutter*u1+.063*skew)+.038*u1+.056*drift
            if len(text)<4:yd+=.014*sin(ph+2.03*x)
            yd+=.052*tmp*3.1+press*min(1,x)
            if y>1.04:yd+=(y-1.04)*(high+lead*leadin+(init if first and x<1.46 else 0))
            if y<0:yd+=low*y
            if y>1.02 and j>.1 and m<4:yd+=tmp*.39
            yd+=min(1,x*.7)*(.086*u0*pace+starts*(1.97*q-1))
            yd+=endrun*final*min(1,q*q)
            xd=x*span+(.054+amp*pace)*u0-.021*u1+.028*sin(2.84*y+ph+.59*x)
            xd+=y*(slant+tmp*.62+reach*q+skew*(1.8-y)*.37)
            xd+=curl*y*(1-y)*.44+(.044*sin(ph+x*2.7))*(1.28-y)*y
            xd+=.021*endrun*pace*y
            if t==0 and m>4 and not mark:
                xd+=g(.032)
                yd+=g(.046)
            if t==m-1 and m>=5 and x>h-.81:
                yd+=g(.064)
                if xd>one[-1][0].real:
                    xd+=g(.08)+.053*pace
            if text=='de':
                # The pen leaves d in a longer curve when going back up the e.
                xd+=.077*cos(x*2.1-.1)*pace+.082*sin(ph+x*.98)*y
                yd+=g(.013)+high*max(0,y-.8)*.7+endrun*reach*.94
            one.append((complex(xd,yd),b))
        # Join the outgoing upward motion with the next incoming one if
        # the hand is already moving in that direction.
        if moves and not mark and m>=4 and len(moves[-1])>=4:
            left=moves[-1]
            prev=left[-1][0]
            slope=prev-left[-2][0]
            new=one[0][0]
            start=one[1][0]-new
            rr=new-prev
            dist=abs(rr)
            aim=(slope.conjugate()*rr).real/(abs(slope)*dist+1e-5)
            if (.025<dist<1.12 and aim>.18 and -.106<rr.imag<1.08 and .012<rr.real<.76 and
                    prev.imag<.67 and slope.real>.006 and r.random()<.814):
                if dist>.281:
                    pt=prev+complex(.62*rr.real,.354*rr.imag)
                    left.append((pt,False))
                if (start.conjugate()*rr).real<0:one[0]=new,True
                left.extend(one)
                continue
        moves.append(one)
    lo=min(z.real for tr in moves for z,k in tr)
    hi=max(z.real for tr in moves for z,k in tr)
    ww=(hi-lo)*s
    newwid=w+bound((ww-w)*.897,.084*w)
    return [[(complex((z.real-lo)*newwid/(hi-lo),z.imag*s),k) for z,k in tr] for tr in moves],newwid
