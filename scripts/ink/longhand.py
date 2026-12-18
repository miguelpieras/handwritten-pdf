"""Cursive runs. Pen coordinates measure the horizontal stroke advance,
and height above a writing line. The final pen position of a stroke
determines the approach to the next oval or staff."""
from math import *
import random
from letters import FORMS

abc='abcdefghijklmnñopqrstuvwxyzáéíóúü'
strip=str.maketrans('áéíóúüñ','aeiouun')
body={}
def lay(c,a,*examples):
    for line in examples:
        dots=[]
        for s in line.split():
            x,y=s.strip('!').split(',')
            dots.append((float(x),float(y),int(s.endswith('!'))))
        body.setdefault(c,[]).append((a,dots))
# First movement of the oval round to the left. The stroke to its crown
# is generated as part of the end of the preceding letter.
lay('a',10.58,
 '7.8,7.8 6,9.5 2.4,8.8 .2,5.3 .4,1.3 2.6,.1 5.7,2 7.7,6.6 8.3,9.5! 7.9,3.2 8.4,.6 9.9,.4',
 '7.6,7.2 6.7,9.6 4,9.6 1.2,7 .2,2.1 2,.2 4.8,1.3 7.2,4.8 8.7,9.5! 8,3.4 8.4,1 9.9,.1',
 '8,8.1 6,9.4 2.9,8.3 .4,4 .8,1 3.2,.1 6.9,3.8 8.4,9.8! 7.8,2 8.4,.4 10.1,.4')
lay('b',10.8,
 '0,5.2 3.1,13.3 3.4,17.4 2.3,18 .9,15.2 0,7.9 .2,.7! 3,7 6.2,9.1 8.6,8.2 8.8,5.1 6.3,1.6 3.5,.4 1.4,1.6 3.9,.8 7.7,1.8 9.7,3.1',
 '-.5,3 2.3,12.7 2.5,17.4 1.4,16.9 .4,11.3 .2,1.4! 2.8,6.9 6,9.4 8.8,8.7 9.1,4.1 5.9,.7 3.2,.1 1.6,1.6 5.6,.5 9.8,2.5')
lay('c',9.87,
 '7.3,7 6,9.4 3.6,9.6 .8,6.7 .1,3.1 1,.8 3.6,.1 6.9,.9 8.3,1.8',
 '7.3,8.2 6.8,9.4 4.2,9.8 .8,6.5 0,2.4 1.8,.4 5.1,.2 8.2,1.8',
 '7,7.8 6,9.6 2.9,9 .2,4.4 .7,1.3 3,.2 6,.5 8.3,1.9')
lay('d',10.97,
 '7.9,7.3 6.2,9.7 2.8,8.9 .1,4 .7,1 2.9,.1 6.8,4 9.3,11.7 10.2,17.7 9.1,17.2 7.9,10.6 7.7,3.4 8.5,.6 10,.4',
 '7.3,7.6 5.2,9.3 2,7.6 0,3.8 .9,.6 3.2,.4 6.6,3.8 9.1,12.5 9.6,17.5! 8.4,10.3 7.6,4.8 8.1,.9 9.8,.2',
 '7.8,7.7 6.7,9.8 3.2,9.2 .1,5.2 .6,1.3 2.2,.3 5.2,1.8 8,7.7 10,17.2! 8.9,12.1 7.9,5.3 8.3,1.1 10.1,0')
lay('e',9.68,
 '-.4,4.4 3.2,5.3 6.5,7.4 6.7,9.3 4.4,9.8 1.6,7.9 .3,4.4 .9,1.7 3.2,.2 6.5,.6 8.5,1.8',
 '-.6,4.5 3.5,5.8 6.9,8 6,9.8 2.5,8.7 .1,4.6 .9,1.3 3.5,0 6.7,.3 8.4,1.2',
 '-.4,4.7 4.9,6.2 7.1,8.6 5.9,9.7 2.1,8.2 .2,4.6 .4,2.4 2.9,.2 6.9,.6 8.7,1.7',
 '-.2,4.5 3.4,5.1 6.6,7.6 6.1,9.7 3.7,9.3 1,6.8 .1,3.4 1.7,.7 5.1,.1 8.3,1.1')
lay('f',8.44,
 '-.2,5.7 2.6,12.7 5,16.7 6,16.8 5.6,14.4 2.3,8.8 1.8,1.8 2.5,-5.7 4.1,-7.3 5.2,-4.4 4.1,-.8 2,1.8! 4.7,.2 7,.8',
 '.1,5.3 3.6,14.3 5.1,17.4 6.2,16.6 4.2,11 2.3,5.9 2,1 2.1,-5.6 4,-6.8 4.3,-2.4 2.7,.8! 6,.4 7,1')
lay('g',11.29,
 '7.7,7.1 6.3,9.4 3.2,9 .6,6.4 .7,1.8 2.8,.2 6.3,3.1 8.1,9.6! 8.3,2.2 7.7,-4.3 5.5,-7.5 2.1,-8.2 .5,-6.3 1.8,-4.7 6.8,-1.7 9.6,.6',
 '7.6,7.2 6.3,9.3 2.5,8.4 .1,4.3 1,1.1 3.9,1.1 7.4,5.8 8.5,9.6! 7.7,-2.1 6.7,-6.1 3.6,-8.6 .6,-7.9 -.2,-6.2 2.4,-3.9 9.5,.5')
lay('h',11.07,
 '-.1,4.9 2.5,12.7 2.8,16.7 2,17.8 .9,15.2 .1,9.2 .2,.1! 2.7,7.1 5.7,9.6 7.7,8.3 8.6,2.4 9.2,.5 10.2,.3')
lay('i',4.79,
 '1,9! .1,2.8 .6,.9 2,.2 3.6,.6',
 '.8,9.3! .2,4.7 .3,1.6 1.3,.3 3.2,.7',
 '.6,9.6! 0,3.1 1.1,.2 3.3,.5')
lay('j',6.7,'2.1,9.4! 2.2,.9 1.5,-5.3 -.8,-8 -3.1,-7.4 -3.2,-5.9 -.8,-3.2 4.9,1.1')
lay('l',5.51,
 '-.3,4.7 2.5,11.9 3.1,16.3 2.2,17.7 .7,15 .1,8.4 .4,2.7 1.6,.3 3.9,.7',
 '-.4,5.1 2.8,13.7 2.9,17.2 2,17.7 .4,13.5 .2,5 .8,1.2 2.1,.1 4.1,.6',
 '-.3,5.2 2,12.8 2.7,17.6 1.5,16.8 .4,10.1 0,4.1 .8,.8 3.9,.8')
lay('m',16.32,
 '.3,9! .4,.4! 2.1,5.9 4.1,9.1 5.8,8.3 6.4,4.8 6.5,.6! 8.3,6.9 10.7,9.2 12.4,8.6 13.3,5 13.1,1.7 14.2,.4 15.4,.9',
 '.6,9.6! .4,1! 3.7,8.2 5.4,9.1 6.4,6.1 6.6,.1! 8.9,7.5 11.6,9.6 13.2,7.7 13.6,2.2 14,.4 15.3,.4')
lay('n',11.35,
 '.6,9.2! .2,.4! 2.7,6.7 5.2,9.4 7.1,9.1 8.4,6.2 8.6,2.1 9.4,.5 10.7,.4',
 '.3,9! .4,.1! 3.4,7.7 6,9.4 7.9,7.9 8.1,3.2 8.9,.7 10.4,.4',
 '.2,9.8! .2,1! 3.2,7.3 5.5,9.8 7.4,9.2 8.4,6.6 8.4,1.7 9.5,.1 10.6,.8')
lay('o',10.92,
 '7.1,8.3 5.8,9.6 2.8,9 .2,5.5 .4,2 2.4,.1 5.8,.8 8.1,4.2 7.9,8.2 6,9.7 4.6,9.3 5.8,7.9 8.3,7.2 10,7.8',
 '7.7,7.8 5.5,9.5 2.2,8.8 .1,4.2 .8,1.4 3.1,.4 6.7,1.6 8.3,5.4 7.7,8.7 4.5,9.6! 7.1,7.5 9.9,7.2',
 '7.3,7.1 6.2,9.3 3.1,9.5 .7,6.4 .8,2.2 3.5,.1 6.6,1.6 8.2,5.3 7,9.2 5,9.5 6.7,7.6 10.2,7.6')

lay('p',11.61,
 '1,9.3! .5,2 .3,-6.8! .9,2.1 3.2,7.3 6,9.8 8.5,9.3 9.6,6 8,2.5 4.7,.1 1.8,.4 1.4,1.9 5,.2 8.1,.4 10.1,1.2',
 '1.1,9.5! .7,3 .1,-7.3! 1.2,1.5 3.5,7.2 6.4,9.7 9,8.6 9.1,4.8 7.3,1.4 4.6,.6 2,1.9 6.5,.4 10.4,1.5')
lay('q',11.77,
 '7.5,8.4 5.2,9.5 2,7.6 .1,3.8 1.1,1 3.7,.4 7.1,4.4 8.8,9.7! 8,2 7.1,-7.2! 8.3,-3.3 10.2,1.4')
lay('r',8.63,
 '.5,9.5! .2,.4! 1.6,5.9 4.4,9.5 6.9,9.1 7.3,8.4',
 '.3,8.7! .1,.7! 1.9,6.6 4.5,9.4 7.3,8.5',
 '-.5,5.4 1.1,9 2,10.6 3.1,9.3 5.1,8.2 6.6,8.6! 5.6,5.1 5.8,1.6 6.6,.4 8,.9')
lay('s',9.59,
 '7.1,9 5.2,9.8 1.9,8.7 .6,6.5 2.8,5.2 6.3,4 7.4,2.1 5.9,.7 2.2,.1 .3,1.3',
 '6.9,9.9 4,9.4 .8,7.2 1.8,5.3 5.7,3.9 6.9,2.4 4.7,.5 1,.4',
 '-.4,4.3 2.1,8.2 3.9,10.3! 4.3,8.2 6.8,4.7 6.9,2.5 5.1,.4 1.7,.5 .9,1.5 3,.3 6.9,.4 8.6,1.4',
 '-.3,4.7 2.4,8 3.5,10.2! 4,7.5 7.3,4 6.4,1.4 3.9,.3 .3,.9 1.3,1.8 5.8,.2 8.8,1.1')
lay('t',6.82,
 '1.8,14.4! 1.3,6.7 1.8,1.5 3.2,.2 5.4,1.1',
 '2.5,13.8! 1.6,7.4 1.3,2.6 2.1,.7 4.9,.5')
lay('u',11.39,
 '.7,9.3! .1,4 .6,.9 2.9,.4 5.6,3 8.4,9.5! 8,4.1 8.6,1 10.3,.4',
 '.3,9.1! .4,3.1 1.7,.3 4.2,1.1 6.8,5.1 8.4,9.9! 7.9,2.8 8.9,.5 10.1,.6')
lay('v',10.91,
 '.3,9.2! .9,3.9 2.6,.9 4.7,.3 7.6,3.6 8.3,8.2 7.3,9.6 6.4,9.4 7.5,8 10.4,7.3',
 '.6,9.3! 1.5,5.8 4.2,.1! 6.8,4.6 8.6,9.8! 9.9,8.1')
lay('y',11.53,
 '.5,9.6! .9,4.3 2.2,1.6 4.2,1.2 6.9,4.2 8.8,9.4! 8,1.9 6.2,-4.8 2.8,-8.2 -.1,-7.4 .3,-5.5 4.2,-3 9.9,.9',
 '.3,9.6! 1.3,3.5 3,1.1 5,.9 7.8,6 8.3,9.5! 7.1,-1.7 5.2,-5.9 2.2,-8.4 -.8,-7.3 -.3,-5 3.4,-2.9 9.7,.8')
lay('z',10.3,
 '0,8.1 3.5,9.4 8.1,9.3! 5.1,5.4 .3,.1! 3.8,.5 7.9,.1 9.5,1.8')
def limit(x,b):return max(-b,min(b,x))
def penmove(page,word,s,original,width):
    text=''.join(v[2] for v in word)
    if len(text)<4 or len(text)>24 or any(ch not in abc for ch in text[1:]):return original,width
    codes=text.translate(strip)
    if not all(c in body for c in codes.lower()):return original,width
    capital=text[0].isupper()
    if capital and text[0] not in FORMS:return original,width
    r=random.Random(page.seed*124+page.counttext*19081+word[0][-1]*9393)
    u=r.uniform
    def g(sigma):return limit(r.gauss(0,sigma),sigma*2.236)
    if text in ('fija','fijo','fijan','fijos'):return original,width
    if len(text)<5 and r.random()<.329:return original,width
    if text not in ('aceleración','velocidad','vectores','posiciones','aceleraciones','velocidades','acoplador','Escribo','comprobación','transmisión') and r.random() < (.2 if len(text)<7 else .078):return original,width
    traces=[]
    marks=[]
    x=0
    q=[]
    started=False
    bias=g(.19)
    caps=1+g(.051)
    press=1+.1*g(.35)
    scale=1+g(.033)
    angle=g(.037)+sum(v[6] for v in word)/len(word)+.076
    speed=u(.974,1.139)
    h0=(.68*s+.32*sum(v[4] for v in word)/len(word))*.1
    w0=s*.1*(1+g(.049))
    v0=g(.032)
    slant=angle
    move=g(.029)
    rid=g(.27)
    # Continuous writing follows a common axis and a drifting line of small letters.
    k1=u(.062,.123);k2=u(.069,.15);p1=u(0,6);p2=u(0,6)
    if capital:
        cw,tr=r.choice(FORMS[text[0]])
        cang=angle*.775+g(.032)
        for trail in tr:
            pt=[]
            for a,b,h in trail:pt.append((complex(a+g(.22)+cang*b,b*caps+g(.23)+rid),h))
            traces.append(pt)
        x=cw+u(2.1,4.2)
    prev=''
    high=False
    for i in range(int(capital),len(text)):
        c=codes[i]
        n=codes[i+1] if i<len(text)-1 else ''
        z=r.choice(body[c])
        if c=='s':
            # In running text this hand rounds the final s, usually
            # after a short lift. A half-joined s starts on the rising
            # diagonal and comes down in a curve, without the pointed foot.
            z=r.choice(body[c][2:]) if (not high and prev and prev in 'eauilto' and r.random()<.511) else r.choice(body[c][:2])
            if not n:
                if prev and prev in 'eiuáa' and not high and r.random()<.214:
                    x0,y0=u(3.2,5.5),u(9.1,10.48)
                    z=(9.67,[(0,4.1,0),(x0-1.6,y0-2.1,0),(x0,y0,0),(x0+.2,y0-1.4,0),(6,5.4,0),(u(5.96,7.37),2.65,0),(5.15,.84,0),(1.6,u(-.5,1.1),0),(u(-.2,.82),1.6,0)])
                else:
                    z=9.36,r.choice([FORMS['s'][i] for i in [0,1,2,4,5,7,8,10,11,12,13,14]])[1][0]
                    lc=r.uniform(.916,1.053)
                    ly=r.uniform(.773,1.096)
                    z=z[0],[(a*lc+.46*sin(.55*b),b*ly+max(0,(6-b)*.16)*g(.33),v) for a,b,v in z[1]]
            elif not high and prev:
                z=9.52,r.choice([FORMS['s'][i] for i in [0,2,3,4,5,7,8,10,11,12,13,14]])[1][0]
        if c=='r' and n and n in 'aeu' and r.random()<.58:z=r.choice(body[c][0:2])
        adv,trail=z
        if c=='o':
            # Release the oval where the pen stops. Only a following
            # high shoulder needs the short tangent across the top.
            roll=r.random()
            idle=(not n or n in 'coazdefglbq')
            if (idle and roll<.91) or (n=='s' and roll<.62) or roll<.249:
                which=r.choice([0,1,2,3])
                if text in ('vástago','Conozco','respecto') and not n:
                    which={'vástago':0,'Conozco':2,'respecto':1}[text]
                trail=FORMS['o'][which][1][0]
                adv=10.4
            elif not n:
                trail=trail[:-2]+[(trail[-2][0]+g(.6),trail[-2][1]+g(.4),0),(trail[-1][0]+g(.941),trail[-1][1]+g(.964),0)]
        top=trail[-1][1]>6
        oval=c in 'acdoqg'
        plain_s=c=='s' and trail[0][0]>3
        jump=not prev or high and (oval or c in 'ehbliy')
        if not jump:
            prob=.928
            if prev=='s' and q and (q[-1][0]-q[-2][0]).real<0:prob=0
            if c=='f' or prev=='f':prob=.71
            if c=='t':prob=.433
            if high:prob=.538 if c!='s' else .781
            if oval:prob=.65
            if c in 'ei' and prev in 'dacihulmn':prob=.993
            if plain_s:prob=.166 if high else 0
            jump=r.random()>prob
        slant=angle+.73*(slant-angle)+g(.014)
        scale=.83*scale+.17+g(.019)
        rid=.77*rid+g(.244)
        move=.81*move+g(.021)
        h=scale*(1+.038*sin(x*k1+p1))
        w=1+.032*sin(x*k2+p2)+move
        curl=g(.031)
        upper=g(.079)
        desc=g(.105)
        def local(a,b,e=1.):
            a=a+g(.191)*e
            b=b+g(.196)*e
            b+=max(0,b-10)*upper+min(b,0)*desc
            vx=a*w
            vy=b*h+rid+v0*(a-5)+.195*sin(x*.13+a*.27+p2)
            return complex(x+vx+vy*slant+curl*vy*(1-.073*vy),vy)
        line=[(local(a,b),k) for a,b,k in trail]
        if c=='z' and prev=='o':
            x+=.6
            line=[(zz+.6,kk) for zz,kk in line]
        if jump and i==int(capital) and c in 'ilhbtp' and trail[0][1]<7:
            line.insert(0,(local(-.7,u(1,3.1)),0))
        if not jump:
            tip=q[-1][0]
            fst=line[0][0]
            dd=fst-tip
            if oval:
                # The pen rides up to the shoulder and reverses there. It
                # returns along a short portion of the arc, with a second
                # stroke slightly on the inside of the first.
                back=[z[0] for z in line[1:4] if z[0].imag>4.512+rid and z[0].real>tip.real+.197]
                if not back or (back[-1]-tip).real<.981:jump=True
                else:
                    sh=back[-1]+complex(-.335,.129)
                    d=sh-tip
                    if d.imag>3.5:q.append((tip+complex(.534*d.real,.383*d.imag),0))
                    q.append((sh,0))
                    for corner in back[-2::-1]:
                        q.append((corner+complex(-.211,.363),0))
                    line[0]=(fst,1)
            elif high:
                if dd.real<.31: jump=True
                elif plain_s:jump=True
                else:q.append((tip+complex(.59*dd.real,.33*dd.imag-.42),0))
            elif dd.real>1.61 and dd.imag>2.66:
                if c=='e':
                    q.append((tip+complex(dd.real*.565,dd.imag*.337),0))
                elif c in 'inmuprtyj':
                    q.append((tip+complex(dd.real*.58,dd.imag*.446),0))
                else:q.append((tip+complex(dd.real*.529,dd.imag*.378),0))
            elif abs(dd)<1.9 and len(q)>1:q.pop()
        if jump and q:
            if len(q)>4 and q[-1][0].imag<3.2 and q[-1][0].real>q[-2][0].real+.16:
                q[-1]=(q[-1][0]+complex(u(-.617,1.282),g(.649)),0)
            traces.append(q)
            q=[]
        q.extend(line)
        if c in 'ij':
            xbase=1.13 if c=='i' else 2.13
            d=local(xbase+g(.709),13.56+g(.72))
            marks.append([(d,0),(d+complex(u(-.35,1.021),u(.294,1.333)),0)])
        if c=='t':
            yb=u(8.35,9.88)
            marks.append([(local(u(-1.7,-.64),yb),0),(local(1.7,yb+.31),0),(local(u(4.8,6.2),yb+u(.04,1.18)),0)])
        if c=='f':
            yb=u(7.21,8.76)
            marks.append([(local(-.432,yb),0),(local(u(5.2,6.2),yb+.6),0)])
        if text[i] in 'áéíóú':
            if text[i]=='í':marks.pop()
            k=1.1 if c=='i' else 4.4
            marks.append([(local(k-1.42,12.41),0),(local(k+u(1.35,3.13),u(14.55,16.18)),0)])
        if text[i]=='ñ':
            marks.append([(local(1,12.3),0),(local(3.2,13.7),0),(local(6,12.5),0),(local(9,13.8),0)])
        if text[i]=='ü':
            for m in (1,7):
                marks.append([(local(m,13.7),0),(local(m+.62,14.21),0)])
        if c=='z' and r.random()<.83:
            marks.append([(local(1.5,4.1),0),(local(7,4.5),0)])
        if not n and not high and line[-1][0].real>line[-2][0].real and c!='s':
            q[-1]=(q[-1][0]+complex(u(-.431,2.116),u(-.564,1.661)),0)
        x+=adv*w+g(.475)+(1.272 if c=='s' and plain_s else 0)+(.45 if top else 0)
        high=top
        if top and c=='r' and n=='i':x-=1.214
        if prev=='o' and c=='z':x+=.91
        if c=='z':x+=.547
        prev=c
    if q:traces.append(q)
    traces+=marks
    left=min(z.real for tr in traces for z,k in tr)
    right=max(z.real for tr in traces for z,k in tr)
    size=right-left
    natural=size*w0
    kk=min(1.145,max(.913,(width/natural)**.569))
    def warp(z):
        f=z.real-left
        return complex(f*w0*kk,(z.imag+bias+.159*sin(.17*f+p1))*h0)
    return [[(warp(z),k) for z,k in tr] for tr in traces],natural*kk
