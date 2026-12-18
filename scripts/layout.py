"""Flow notes at ordinary pen size, with a precise drawing mode for technical material."""
from math import sin,cos,ceil
import random,re
from writing import Page,BLUE,RED,PENCIL
from notation import clean,parse,FORMS
from draw import color,figure,number,mark_bounds

PAPER={'plain':0,'grid':4,'ruled':5}
def compact(s):return ''.join(clean(str(s)).split())
def width(s,size,math=False):
    def w(seq):
        total=0
        for c in seq:
            if isinstance(c,tuple):
                tag,a,b=c
                total+=max(w(a),w(b))*(.74 if tag=='_' else .967)+{'_':.19,'@':.9,'$':1.76,'&':.23}[tag]
            elif c==' ':total+=.86 if math else 1.09
            else:total+=FORMS[c][0][0]/10+(.30 if c.isdigit() else .246)
        return total
    return size*w(parse(s,math))

def wrap(text,limit,size,math=False):
    if math:
        parse(text,True)
        return [text]
    out=[];run=[];used=0
    words=[]
    for token in text.split():
        if (words and re.search(r'\d$',words[-1]) and
            re.fullmatch(r'(?:[kdcmunpMGTµμ]?(?:g|m|s|L|l|Pa|J|N|W|V|A|Hz|Wh|Ω|mol)|h|min|rpm|rad|€|%|°[CF]?|kg|lb|ft|km/h|m/s|rad/s|mL|mmHg|USD|EUR)(?:[²³⁴])?[.?,!;:)]?',token)):
            words[-1]+=' '+token
        else:words.append(token)
    for i,word in enumerate(words):
        length=width(word,size)
        if length>limit*1.17:
            raise ValueError(f'Token too wide for {limit:.0f} mm. Split it or use a wider layout: {word[:75]}')
        more=length+(size*1.085 if run else 0)
        if run and used+more>limit:
            out.append(run)
            run=[];used=0;more=length
        run.append(word);used+=more
    if run:out.append(run)
    if len(out)>1 and len(out[-1])==1 and len(out[-2])>2:
        if width(' '.join(out[-2][-1:]+out[-1]),size)<limit*.84:
            out[-1].insert(0,out[-2].pop())
    return [' '.join(x) for x in out]

class Layout:
    def __init__(self,plan,base,options,emit):
        self.plan=plan;self.base=base;self.opt=options;self.emit=emit
        self.n=0;self.p=None;self.block_id=0
        self.pen=options.ink
        self.paper=PAPER[options.paper]
        self.seed=options.seed
        self.r=random.Random(92173+self.seed*19171)
        self.bottom=280.5
        self.sources=[]
        self.page_map=[]
        self.bookmarks=[]
        self.i=0
    def new(self):
        self.n+=1
        self.p=Page(self.n,436255+self.n*8157+self.seed*130373,paper=self.paper)
        self.p.inserts=[];self.p.measures=[];self.p.blocks=[];self.p.mapper=[]
        self.at=17.7 if not self.opt.no_folio else 15.6
        self.phase=self.r.uniform(0,6.283)
        self.left=(24.9 if self.paper==5 else 20.25)+self.r.uniform(-1.61,1.58)
        self.rake=self.r.uniform(-.015,.014)
        self.last=0;self.lastkind=''
        self.suppress_number=False
    def finish(self):
        if self.p is None:return
        p=self.p
        if not p.ink and not p.inserts:
            self.p=None;self.n-=1
            return
        if not self.opt.no_folio and not self.suppress_number:
            x=self.r.uniform(190.8,195.6);y=self.r.uniform(12.1,14.4)
            p.m(x,y,str(self.n),1.82,align='c',col=color(self.pen),weight=.95,opacity=.874,grid=False,wave=.5)
            a,b,c,d=p.lastBounds
            if ((self.n-1)//4+self.seed)%3!=1:
                p.circle(complex((a+c)*.5,(b+d)*.5),max(3.21,(c-a)/2+1.23),color(self.pen),self.r.uniform(.22,.287),.86,.19,self.r.uniform(2.94,3.37))
            else:
                p.line(complex(a-.83,d+.98),complex(c+1.12,d+.78),color(self.pen),.23,.86,.143)
        a,b,c,d=mark_bounds(p,0,0)
        if a<5 or b<5 or c>205 or d>292:
            raise ValueError(f'Page {self.n} extends outside the safe area. Ink bounds {a:.1f}, {b:.1f}, {c:.1f}, {d:.1f} mm.')
        if p.over:raise ValueError(f'Page {self.n}, cramped text or overflow: {p.over[0]}. Split the line or widen the column.')
        self.emit(p)
        self.p=None
    def room(self,h):
        if self.p and self.at+h>self.bottom:self.finish()
        if self.p is None:self.new()
        if self.at+h>self.bottom+1:raise ValueError(f'Block needs {h:.1f} mm on one page. Split it.')
    def stamp(self,k,txt='',src=None):
        p=self.p
        if not p.blocks or p.blocks[-1]!=self.i:p.blocks.append(self.i)
        p.mapper.append({'block':self.i,'kind':k,'source_page':src,'text':txt})
    def topup(self,dist):
        if self.p and self.p.blocks:self.at+=dist
    def style(self,b):
        k=b['kind']
        size={'title':2.99,'h':2.51,'note':2.055,'eq':2.215}.get(k,2.156)
        size=number(b.get('size',size),1.5,4.2)
        pen=b.get('ink','pencil' if k=='note' else self.pen)
        return size,color(pen)
    def write(self,b):
        k=b['kind'];src=b.get('source_page')
        math=k=='eq';heading=k in ('h','title')
        txt=clean(str(b['text'])).strip()
        if not txt:raise ValueError("Empty text block")
        size,pen=self.style(b)
        under=b.get('under',('red' if k=='title' else self.pen) if heading else None)
        if under is not None:under=color(under)
        pad={'p':1.83,'h':4.22,'title':5.34,'note':1.73,'eq':2.63,'item':1.13,'bullet':.42}[k]
        indent={'eq':5.62,'note':7.01,'bullet':8.95,'item':2.5}.get(k,0)
        self.topup(pad)
        stretch=1+(.5 if heading else 1)*([.0,-.02,.027,.043,-.035,.001,.012,.069,.101,-.022,.049,-.034,-.049,.006,.083][(self.n-1)%14+1] if self.n else -.02)
        lines=wrap(txt,(159.3-indent)/stretch if not math else 165,size,math)
        rich=math and any(t in txt for t in ('@{','%{','&{'))
        i=0;result=[]
        while lines:
            text=lines.pop(0)
            inside=indent+(4.5 if k=='item' and i else 0)
            reserve=size*(7.8 if rich else 5.34 if math else 4.77)
            if heading and not i:reserve+=min(len(lines),2)*11.5+11.15
            if not i and len(lines)==1 and not heading:reserve+=9.9
            self.room(reserve)
            p=self.p
            rise=size*(3.52 if rich else 2.67 if math else 2.28)
            if '@{@' in text or '@{%' in text:rise+=3.8
            y=self.at+rise
            x=self.left+inside+1.61*sin(self.phase+y*.042)+self.r.gauss(0,.68)
            if self.paper==5:
                y=9*round((y-p.ygrid)/9)+p.ygrid-.18+self.r.gauss(0,.19)
                if y-rise+.52<self.last:y+=9
                if y>self.bottom-3:
                    self.finish();lines.insert(0,text);continue
            if heading and i:x+=1.67
            if math:x+=self.r.uniform(-1.05,3.71)
            end=self.r.uniform(189,194.64)
            tilt=self.rake+.011*cos(y*.047+self.phase)+self.r.gauss(0,.0057)
            if self.paper:tilt*=.38
            if k=='note':tilt-=.017
            start=len(p.ink);a0=len(p.lines);o0=len(p.over)
            p.text(x,y,text,size,mathmode=math,col=pen,grid=False,tilt=tilt,
                   weight=1.09 if heading else 1,under=under if under is not None else False,mw=end-x)
            a,top,c,d=p.lastBounds
            squeeze=float(p.logs[-1].split(maxsplit=6)[4])
            def revert():
                for j in range(start,len(p.ink)):p.own.pop(j,None)
                del p.ink[start:];del p.lines[a0:];del p.logs[a0:];del p.over[o0:]
            if not math and squeeze<.922 and len(text.split())>1:
                revert()
                shorter,tail=text.rsplit(' ',1)
                if lines and width(tail+' '+lines[0],size)<(end-x)*.98:lines[0]=tail+' '+lines[0]
                else:lines.insert(0,tail)
                lines.insert(0,shorter);continue
            if math and squeeze<.847:
                raise ValueError(f'Equation is too wide ({squeeze:.0%} of natural width). Break it at an equals sign or give it its own drawing.')
            dy=max(0,self.last+.94-top)
            if d+dy>284.2:
                revert()
                if not p.blocks:raise ValueError('A single line cannot fit on a page')
                self.finish();lines.insert(0,text);continue
            if dy>0:
                for j in range(start,len(p.ink)):
                    col,pts=p.ink[j]
                    p.ink[j]=col,[(x1,y1+dy,q,r) for x1,y1,q,r in pts]
                bounds=(a,top+dy,c,d+dy)
                p.lines[-1]=(bounds,*p.lines[-1][1:])
                p.lastBounds=bounds;d+=dy;y+=dy
            if k=='bullet' and not i:
                z=complex(x-5.3,y-.731*size)
                if self.n%3==2:p.dot(z,.483,color(self.pen))
                else:p.line(z-1.6,z+self.r.uniform(1,2.44)-.19j,color(self.pen),.317,.943,.131)
            if heading and not i:self.bookmarks.append((txt,self.n,k))
            self.stamp(k,text,src)
            self.last=d;self.lastkind=k
            self.at=max(d+1.22,y+size*(2.99 if rich else 2.31 if heading else 1.88)+self.r.gauss(.16,.29))
            if self.paper==5 and not rich:self.at=max(d+.74,y+size*1.79)
            result.append(text);i+=1
        if compact(''.join(result))!=compact(txt):raise ValueError('Reflow changed the text')
    def table(self,b):
        data=b.get('rows');header=b.get('header',True)
        if not isinstance(data,list) or not data or not isinstance(data[0],list) or not data[0]:raise ValueError('A table needs rows of cell values.')
        n=len(data[0])
        if n>12:raise ValueError('Split wide tables into groups that repeat the identifying column.')
        if any(not isinstance(row,list) or len(row)!=n for row in data):raise ValueError('Check for merged or missing cells. All rows must have the same number of cells.')
        size=number(b.get('size',2.03),1.5,3.3)
        rows=[[clean(str(t if t is not None else '')).strip() for t in r] for r in data]
        # Keep a table's ruling consistent when it runs onto another page.
        rules=b.get('rules','auto')
        if rules=='auto':
            rules='columns' if n>=4 or len(data)>8 else 'open'
        if rules not in ('stub','open','columns','none'):
            raise ValueError('Table rules must be auto, open, columns, stub or none.')
        maxw=164 if self.paper!=5 else 161
        if 'widths' in b:
            widths=[number(w,7,167) for w in b['widths']]
            if len(widths)!=n or sum(widths)>maxw:raise ValueError(f'Give one width per column with a total at most {maxw} mm.')
        else:
            minimum=[max(10,max((width(word,size) for row in rows for word in row[i].split()),default=0)+5.5) for i in range(n)]
            desired=[max(minimum[i]+1,max((width(row[i],size) for row in rows),default=0)+6.25) for i in range(n)]
            if sum(minimum)>maxw:raise ValueError("Table is too wide. Split columns, shorten headings, or adjust size.")
            remaining=min(maxw-sum(minimum),sum(desired)-sum(minimum))
            widths=[v+remaining*(w-v)/(sum(desired)-sum(minimum)) for v,w in zip(minimum,desired)]
            space=min(maxw-sum(widths),max(0,134-sum(widths)))
            widths=[v+space/n for v in widths]
        cells=[[wrap(t,w-4.9,size) or [''] for t,w in zip(row,widths)] for row in rows]
        pitch=4*size+.21
        # Allow small changes in row spacing within a short run of measurements.
        steps=[0.0]*len(rows)
        if rules!='stub' and not self.paper:
            rng=random.Random(301*self.i+391*self.seed)
            pace=0.
            for j in range(len(rows)):
                pace=max(-.71,min(.85,pace*.54+rng.gauss(0,.40)))
                steps[j]=pace
        def height(row):return pitch*max(map(len,cells[row]))+2.18+steps[row]
        self.topup(3.29)
        first_h=height(0)+(height(1) if header and len(data)>1 else 0)
        self.room(first_h+2.3)
        base=color(b.get('ink',self.pen))
        def init():
            return (self.left+self.r.uniform(-.9,1.6),[self.r.uniform(-.89,1.21) for _ in widths],self.at)
        left,slide,beg=init()
        def end():
            if n<2 or rules not in ('stub','columns'):return
            x=left
            for w in widths[:1 if rules=='stub' else n-1]:
                x+=w
                drift=.43 if rules=='stub' else self.r.uniform(-.45,.46)
                self.p.line(complex(x,beg-.56),complex(x+drift,self.at-1.13),base,.236,.84,.127,rule=True)
        def row(i):
            p=self.p
            top=self.at
            x=left;lines_y=0
            tilt=self.r.uniform(-.009,.008)
            is_head=i==0 and header
            p.table_cells=rules!='stub'
            for j,(parts,w) in enumerate(zip(cells[i],widths)):
                slide[j]=max(-1.23,min(1.51,slide[j]*.77+self.r.gauss(0,.61)))
                y=top+size*2.35+self.r.uniform(-.19,.25)+tilt*(x-left-52)
                for k,txt in enumerate(parts):
                    if txt:
                        numeric=bool(re.fullmatch(r'[-+\d\s.,%±()°]+',txt))
                        cx=x+2.75+slide[j]+self.r.gauss(0,.26)
                        if numeric and j and w>16:cx+=min((w-10)*.17,4.2)
                        p.text(cx,y+k*pitch,txt,size*(1.015 if is_head else .983),mathmode=numeric,mw=x+w-cx-1.63,
                               grid=False,col=base,weight=(1.075 if rules=='stub' else 1.012) if is_head else 1,tilt=tilt+self.r.gauss(0,.014))
                        lines_y=max(lines_y,p.lastBounds[3])
                if compact(''.join(parts))!=compact(rows[i][j]):raise ValueError('Cell text changed during line wrap.')
                x+=w
            p.table_cells=False
            ys=max(lines_y+1.21,top+height(i)-1.48)
            if is_head and rules!='none':
                p.line(complex(left-.932,ys),complex(x+1.5,ys+self.r.gauss(0,.27)),base,.256,.89,.147,rule=True)
                ys+=.87
            self.at=ys+self.r.uniform(.87,1.88)
            self.last=ys
            self.stamp('table',rows[i],b.get('source_page'))
        for i in range(len(rows)):
            if self.at+height(i)+1.2>self.bottom:
                end();self.finish();self.room(height(i)+(height(0) if header else 0)+3.6)
                left,slide,beg=init()
                if header and i:row(0)
            row(i)
        end()
        self.at+=1.56
    def compose(self):
        for self.i,b in enumerate(self.plan['blocks'],1):
            try:
                if isinstance(b,str):b={'kind':'p','text':b}
                k=b['kind']
                if k=='page':self.finish()
                elif k=='table':self.table(b)
                elif k in ('figure','sheet'):
                    sheet=k=='sheet'
                    if sheet:self.finish();self.new();self.suppress_number=b.get('no_folio',False)
                    else:self.topup(2.8);self.room(number(b['height'],1,260))
                    h=figure(self.p,b,self.at,self.base,b.get('ink',self.pen),sheet)
                    if b.get('title'):self.bookmarks.append((str(b['title']),self.n,'h'))
                    self.stamp(k,b.get('title',''),b.get('source_page'))
                    self.at+=h+2.52;self.last=self.at-2.52
                    if sheet:self.finish()
                elif k=='rule':
                    if self.p:
                        self.room(6)
                        self.p.line(complex(self.left,self.at+1.46),complex(self.r.uniform(146,191),self.at+1.25),PENCIL,.208,.751,.12)
                        self.at+=5.84
                elif k=='space':self.topup(number(b['mm'],0,255))
                elif k=='missing':
                    raise ValueError(f"Unresolved source page {b.get('source_page')}. {b.get('reason')}. Inspect the page and replace this marker.")
                elif k in ('title','h','p','note','eq','bullet','item'):self.write(b)
                else:raise ValueError(f'Unknown block {k!r}')
            except (TypeError,KeyError,ValueError,IndexError) as exc:
                raise ValueError(f'Block {self.i}, {b.get("kind") if isinstance(b,dict) else "text"}: {exc}') from exc
        self.finish()
        if not self.n:raise ValueError("The plan contains no ink or inserts.")
        return self.n
