from math import *
from letters import FORMS
import quick, longhand, ductus, running

abc='abcdefghijklmnñopqrstuvwxyzáéíóúü'
latin=abc+abc.upper()
def limit(v,lo,hi):return max(lo,min(hi,v))
def shift(seq,d):return [[(v+d,k) for v,k in path] for path in seq]

def body(gl,ch,st):
    # Horizontal extent as a function of the perpendicular distance to the writing line.
    left={};right={}
    for i,part in enumerate(gl):
        if i and ch in 'ióéíáñúüjítf':continue
        for (z,k),(b,k2) in zip(part,part[1:]):
            n=max(1,int(abs(z-b)*11.8+.76))
            for j in range(n+1):
                p=z+(j/n)*(b-z)
                h=round(p.imag*11)
                if h<-2 and ch in 'gjpyfq':continue
                if h>14 and not ch.isupper():continue
                x=p.real+p.imag*st
                left[h]=min(x,left.get(h,100));right[h]=max(x,right.get(h,-100))
    return left,right

def relative(prev,nxt):
    required=-1e2
    for hh,x in prev.items():
        required=max(required,x-nxt.get(hh,20),
                     x-nxt.get(hh+1,20)-.018,x-nxt.get(hh-1,20)-.018,
                     x-nxt.get(hh+2,20)-.078,x-nxt.get(hh-2,20)-.078)
    return required

def sketch(page,word,s,curve):
    # Place and link a complete word in pen coordinates. Each control point is
    # measured in x-heights, with the baseline at zero and the axis up.
    r=page.penn
    u=r.uniform
    def g(sigma): return limit(r.gauss(0,sigma),-2.37*sigma,2.37*sigma)
    text=''.join(v[2] for v in word)
    sl=sum(v[6] for v in word)/len(word)
    run=word[0][4]/s
    run=limit(.53*run+.47*sum(v[4] for v in word)/len(word)/s,.82,1.193)
    st=sl+.022
    mean=0
    letters=[]
    prev=''
    prevright=None
    speed=u(.882,1.134)
    joinp=u(.648,.975)
    drift=page.slope+.12*sin(sl*9+word[0][1]/31)
    current_speed=g(.046)
    myo=u(.816,.989)
    size=1+g(.04)
    lean=g(.016)
    pace=g(.036)
    ride=g(.024)
    crook=g(.035)
    for it,(_,pos,c,paths,height,sx,tilt,dy,join,wid) in enumerate(word):
        nxt=text[it+1] if it+1<len(word) else ''
        if c=='y':paths=FORMS[c][r.choice([0,2,3,4,5,6,8])][1]
        if c=='s':
            take=r.choice([0,1,2,4,5,7,8,10,11,12,13,14])
            if prev and prev in 'eáaliíunm' and nxt and r.random()<.30:
                take=r.choice([3,6,9])
            paths=FORMS[c][take][1]
        if c in 'oó':
            linked=nxt and nxt in 'nrumsviítléa' and r.random()<.63
            k=r.choice([4,5,6,7]) if linked else r.choice([0,1,2,2,3,3,1,0,6])
            paths=FORMS[c][k][1]
        if c=='l':
            if not prev and r.random()<.681:paths=FORMS[c][r.choice((0,1,6))][1]
            if prev and prev in 'btp' and r.random()<.58:paths=FORMS[c][r.choice((2,3))][1]
            elif prev and r.random()<.826:paths=FORMS[c][r.choice((0,1,4,6))][1]
        if c=='b' and prev and r.random()<.664:
            paths=FORMS[c][2][1]
        if c in 'ií' and prev=='f':
            paths=FORMS[c][1][1]
        if c=='r' and prev in 'btp' and r.random()<.775:paths=FORMS[c][r.choice((1,3,4))][1]
        # Correlated speed, angle, height, and reach across this word.
        current_speed=.787*current_speed+g(.041)
        size=.771*size+.229+g(.019)
        lean=lean*.807+g(.019)
        pace=.79*pace+g(.03)
        ride=.72*ride+g(.029)
        crook=.54*crook+g(.03)
        h=(run*.81+.19*height/s)*(size-.178*current_speed)
        wide=sx/s*(1+.326*current_speed+pace)
        slant=lean+st*.841+tilt*.159+.021+drift*.164+.173*current_speed
        bend=g(.054)
        slip=g(.079)
        righttail=u(.72,1.255)
        gl=[]
        for i,path in enumerate(paths):
            seq=[]
            ax=g(.078 if i else .013);ay=g(.071 if i else .022)
            if c=='t' and i:ax+=g(.083)
            if c=='i' and prev=='f' and i:ax+=.037;ay+=.055
            for j,(xx,yy,sharp) in enumerate(path):
                tang=(.39 if j in [0,len(path)-1] else .142)
                x=xx*wide+(g(.023)+ax)
                y=yy*.1*h+g(.024)+ay
                if (y>1.15 or y<-.16):
                    y+=(y-(1 if y>1 else 0))*slip
                if j==len(path)-1 and c in 'acdeghilmnñut' and len(path)>3:
                    x+=.24*(righttail-1)
                    y+=g(.056)
                if c in 'oó' and j==0:
                    y+=g(.047)
                if j==len(path)-1 and len(path)>3 and i==0 and not nxt and c in 'acdeghilmnñutvsr':
                    x+=u(-.049,.318)*(1 if c!='s' or xx>3 else -.358)
                    y+=g(.094)
                if c in 's' and j==0:
                    x+=g(.054)
                    y+=g(.071)
                y+=ride+crook*(x-.35)
                x+=slant*y + y*(1.3-y)*bend
                seq.append((complex(x,y),sharp))
            gl.append(seq)
        if c=='0':raise ValueError('digit inside word')
        if c in 'dhuüúanñmcéí' and nxt and len(gl[0])>3 and gl[0][-1][0].imag<.28 and (gl[0][-1][0]-gl[0][-2][0]).real>.181 and r.random()<myo:
            tail=gl[0][-1][0];piv=gl[0][-2][0]
            gl[0][-1]=(piv+(.51+.33*r.random())*(tail-piv),False)
        if c in 'tiílruú' and prev and prev in 'mnhiaáeéutrcóod':
            if c in 'tií' and gl[0][0][0].imag>1:
                lift=gl[0][0][0]
                gl[0][0]=(lift,True)
        l,rgt=body(gl,c,-st)
        canjoin=False
        if it>0:
            end=letters[-1][1][0][-1][0];start=gl[0][0][0]
            prevext=end.real-st*end.imag
            begin=start.real-st*start.imag
            bowl=(c in 'acdoóáqgé' and begin>min(l.values())+.335 and start.imag>.57)
            shape_ok=(prev in abc and c in abc and prevext>max(prevright.values())-.188 and
                      c not in 'fzkx' and (start.imag<1.251 or c=='t') and
                      (begin<min(l.values())+.375 or bowl) and start.imag>end.imag-.20)
            canjoin=False
            if shape_ok:
                ch=joinp
                if c in 'eéliís':ch+=.315
                if c in 'uúmn':ch+=.06
                if c in 'tr' and start.imag>1.17:ch*=.375
                if prev in 'vrs' and end.imag>.63:ch*=.591
                if prev in 'oó':ch*=.89
                if end.imag>.55 and c in 'nmr':ch=.51
                if bowl:
                    ch*=.782
                    if prev in 'rsoó' or end.imag>.536:ch*=.24
                    if r.random()<ch:canjoin='bowl'
                elif r.random()<ch:canjoin='stroke'
            gap=(.162+g(.036) if canjoin else .289+g(.049))/speed
            if prev in 'rvt' and not canjoin:gap*=.894
            if prev in 'aehcinmstuld' and not canjoin and end.imag<.46:gap*=.992
            if prev in 'Oo' and c in 'oedlac':gap+=.022
            if prev=='f':gap+=.462
            if prev in 'íi' and c=='j':gap+=.331;canjoin=False
            if prev in 'mpbj' and c in 'tr':gap+=.08
            # First fit two facing outlines, then account for the overall rhythm.
            minx=relative(prevright,l)
            if prev in 'TYVF' and c in abc:minx+=.031
            ext=max(prevright.values())-min(l.values())
            xx=max(minx+limit(gap,.092,.777 if prev=='f' else .451),ext-(.16 if prev.isupper() else .061))
            if prev=='f':xx+=.098
            if not canjoin:
                xx=max(xx,minx+.166)
            if canjoin and abs(end-(start+xx))>(1.886 if canjoin=='bowl' else 1.53):
                canjoin=False; xx+=.071
        else:xx=0
        gl=shift(gl,xx); l={h:x+xx for h,x in l.items()};rgt={h:x+xx for h,x in rgt.items()}
        letters.append((c,gl,canjoin))
        prev=c;prevright=rgt
    traces=[]
    marks=[]
    for i,(c,paths,link) in enumerate(letters):
        par=paths[0][:]
        if link:
            end=traces[-1][-1][0]
            start=par[0][0]
            a=start-end
            if link=='bowl':
                # The pen rises into the oval, reverses direction on its
                # shoulder, and travels around the same turn to close the bowl.
                j=min(range(1,min(4,len(par)-1)),key=lambda t:par[t][0].real-st*par[t][0].imag+.5*abs(par[t][0].imag-.644))
                band=[p for p,k in par[:j+1] if p.imag>.442]
                if len(band)>1 and band[-1].real-end.real>.039:
                    shoulder=band[-1]-.048+.019j
                    if (shoulder-end).imag>.427 and (shoulder-end).real>.229:
                        traces[-1].append((end+.47*(shoulder-end)+complex(.027,-.058),False))
                    traces[-1].append((shoulder,False))
                    for top in band[-2:0:-1]:
                        traces[-1].append((top+complex(g(.034),g(.044)+.043),False))
                    par[0]=(start,True)
                    traces[-1].extend(par)
                else:traces.append(par)
                link=False
            elif abs(a)<.191:
                traces[-1][-1]=((end+start)*.5,False)
                par.pop(0)
            elif a.imag>.31:
                if c in 'nmñpuíiurjtv' and abs(par[1][0]-start)>.307:
                    par[0]=(start,True)
                if c in 'éelbs':
                    if len(traces[-1])>2 and a.real<.31:
                        traced=traces[-1]
                        pt=traced[-2][0]
                        if abs(pt-end)<.316 and (start-pt).real>.28:
                            traced.pop()
                            end=pt
                            a=start-end
                    mid=end+complex(.601*a.real,.337*a.imag)+complex(g(.021),g(.019))
                    if abs(a)>.361:traces[-1].append((mid,False))
                else:
                    mid=end+complex(.56*a.real,.492*a.imag)+complex(-.034,g(.021))
                    traces[-1].append((mid,False))
                    if c in 'íiumñnjtr' and a.imag>.398:
                        cap=start+complex(-u(.007,.065),-.12)
                        traces[-1].append((cap,False))
            if link:traces[-1].extend(par)
        else:
            traces.append(par)
        for part in paths[1:]:
            if c in 'íáéóúñüiftjz':marks.append(part)
            else:traces.append(part)
    # Stroke order leaves the marks above i, t, and accented letters for last.
    traces+=marks
    left=min(p.real for tr in traces for p,k in tr)
    right=max(p.real for tr in traces for p,k in tr)
    # Small changes of pen direction over the width of one word.
    slope=g(.016);lift=g(.046)
    def warp(p):
        x=p.real-left
        y=p.imag+slope*(x-(right-left)*.333)+lift
        return complex(x,y)*s
    return [[(warp(z),k) for z,k in tr] for tr in traces], (right-left)*s

def phrases(page,slots,s,width,curve):
    def istext(item):
        return item[0]=='L' and item[2] in latin
    i=0;x=0;out=[]
    while i<len(slots):
        item=slots[i]
        if not istext(item):
            out.append((item[0],item[1]+x,*item[2:]));i+=1
            continue
        j=i+1
        while j<len(slots) and istext(slots[j]) and item[-1]==slots[j][-1]:j+=1
        if j==i+1:
            out.append((item[0],item[1]+x,*item[2:]));i+=1
            continue
        run=slots[i:j];end=run[-1]
        wid0=end[1]-item[1]+end[5]*FORMS[end[2]][0][0]
        paths,w=sketch(page,run,s,curve)
        paths,w=quick.write(page,run,s,paths,w)
        paths,w=longhand.penmove(page,run,s,paths,w)
        paths,w=ductus.phrase(page,run,s,paths,w)
        paths,w=running.running(page,run,s,paths,w)
        delta=limit(wid0/w,.91,1.13)
        mult=1+.56*(delta-1)
        if abs(mult-1)>.0001:paths=[[(complex(z.real*mult,z.imag),k) for z,k in tr] for tr in paths]
        out.append(('W',item[1]+x,paths,item[-1],''.join(a[2] for a in run)))
        x+=w*mult-wid0
        i=j
    return out,width+x
