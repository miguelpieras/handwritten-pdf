"""Shapes within a calculation. Uses UNIPEN 1d and 7 gesture data under CC BY 4.0."""
from math import *
import random, json
from pathlib import Path
forms,zero3=json.loads((Path(__file__).resolve().parents[2]/'assets'/'gesture.json').read_text())
box={'=':(10.67,4.14,8.52),'+':(11.02,1.08,11.86),'-':(9.979,5.92,7.04),'(':(5.02,-3.38,16.9),')':(4.94,-3.22,17.04),',':(2.07,-3.61,1.88),'/':(7.82,-1.96,16.248),'<':(10.47,1.22,12.27),'>':(10.49,.78,12.61)}
def rng(p,tag):
    return random.Random(p.seed*7963+87124*p.counttext+34759*tag)
def centre(seq):
    return (min(seq)+max(seq))*.5
def normangle(points):
    v=[(a,b) for a,b in points]
    upper=[x for x,y in v if y>.69]
    lower=[x for x,y in v if y<.31]
    if not upper or not lower:return 0
    return (centre(upper)-centre(lower))/.77
def limit(a,x,b):return max(a,min(b,x))
def signs(p,ch):
    p.signcount=getattr(p,'signcount',0)+1
    r=rng(p,p.signcount)
    med,choices=forms[ch]
    n=len(choices)
    if not hasattr(p,'signmemory'):p.signmemory={}
    memory=p.signmemory.get(ch,[])
    j=r.choice([v for v in range(n) if v not in memory])
    p.signmemory[ch]=[j]+memory[:14]
    ratio,paths=choices[j]
    width,lo,hi=box[ch]
    mid=(hi+lo)/2
    yaw=r.uniform(-.041,.051)
    slide=r.uniform(-.438,.39)
    size=limit(.736,1+(ratio/med-1)*.52,1.23)
    stretch=limit(.847,1.46-size*.46,1.115)
    if ch=='-':size=1
    if ch in '(),':size=1+(size-1)*.47
    final=[]
    for tr in paths:
        trail=[]
        for i,(x,y) in enumerate(tr):
            j=min(len(tr)-1,i+1);k=max(0,i-1)
            h=.52*x+.24*(tr[k][0]+tr[j][0])
            v=.52*y+.24*(tr[k][1]+tr[j][1])
            u0=mid+(v-.5)*(hi-lo)*stretch+(h-.5)*width*yaw+slide
            x0=(.5+(h-.5)*size)*width
            if ch=='(':x0+=.117
            trail.append((x0,u0,False))
        final.append(trail)
    return final
def zeros(p,count):
    r=rng(p,count)
    which=r.choice([0,1,3,4,5,6])
    runs=zero3[which]
    h=[max(y for x,y in run)-min(y for x,y in run) for run in runs]
    w=[max(x for x,y in run)-min(x for x,y in run) for run in runs]
    m=sum(h)/3
    motion=[]
    for i,points in enumerate(runs):
        xo=centre([x for x,y in points]);yo=centre([y for x,y in points])
        ww=8.137*(1+.536*(w[i]/(sum(w)/3)-1))
        ht=14.85*(1+.59*(h[i]/m-1))
        track=[]
        yy=.813*(yo-centre([centre([y for x,y in t]) for t in runs]))*10.24/m
        for k,(x,y) in enumerate(points):
            a=4.47+ww*(x-xo)/w[i]
            b=7.41+ht*(y-yo)/h[i]+yy
            if k>42:
                # The last small change of pressure as the oval closes
                pull=.63*((k-42)/10)**2
                a+=pull*(points[0][0]-points[-1][0])*ww/w[i]
                b+=pull*(points[0][1]-points[-1][1])*ht/h[i]
            track.append((a,b,False))
        top=normangle([(x/14.81,y/14.81) for x,y,k in track])
        motion.append([[(x-(y-7.5)*top*.83,y,k) for x,y,k in track]])
    return motion


def settle(p,first):
    # For cramped expressions only. Measure against actual ink, including the
    # thickness of the ballpoint. Leave a small but visible gap at pinch points.
    last=len(p.ink)
    if last-first<2:return
    tags={}
    for i in range(first,last):
        if i not in p.own:continue
        one=p.own[i][0]
        tags.setdefault(one,[]).append(i)
    if len(tags)<2:return
    rects={}
    for tag,ids in tags.items():
        vec=[pt[:2] for i in ids for pt in p.ink[i][1]]
        a,b=zip(*vec)
        rects[tag]=min(a),min(b),max(a),max(b)
    todo=[]
    for j in tags:
        x0,y0,x1,y1=rects[j]
        for k in range(j+1,j+6):
            if k not in tags:continue
            u0,v0,u1,v1=rects[k]
            if u0-x1>.69 or y0-v1>.61 or v0-y1>.61:continue
            if u0+u1<x0+x1:continue
            if u0-x1<-2.37:continue
            todo.append((j,k,x1,u0))
    if not todo:return
    corrections={j:0 for j in tags}
    for repeat in range(3):
        for j,k,x1,u0 in todo:
            maxover=0
            xj=corrections[j];xk=corrections[k]
            pl=[(x+xj,y,w) for a in tags[j] for x,y,w,d in p.ink[a][1][::2] if x>u0-.91]
            pr=[(x+xk,y,w) for b in tags[k] for x,y,w,d in p.ink[b][1][::2] if x<x1+.91]
            goal=.126 if all(p.own[tags[t][0]][1].isdigit() for t in (j,k)) else .079
            for x,y,w in pl:
                for u,v,d in pr:
                    dy=abs(y-v)
                    if dy>.68 or abs(u-x)>.718:continue
                    radius=(w+d)*.5+goal
                    if dy<radius and hypot(x-u,dy)<radius:
                        maxover=max(maxover,sqrt(radius*radius-dy*dy)-(u-x))
            if maxover<.003:continue
            r=min(.42,maxover)*.534
            corrections[j]=max(-.402,corrections[j]-r)
            corrections[k]=min(.397,corrections[k]+r)
    for j,dx in corrections.items():
        if abs(dx)<.001:continue
        for i in tags[j]:
            c,path=p.ink[i]
            p.ink[i]=c,[(x+dx,y,w,d) for x,y,w,d in path]
