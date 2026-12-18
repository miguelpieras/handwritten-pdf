"""Redraw measured graphics, annotations and full custom pages in millimetres."""
from pathlib import Path
from math import hypot, isfinite
from reportlab.lib.utils import ImageReader
from writing import BLUE,RED,BLACK,PENCIL,GREEN,SKY,NAVY,FAINT,YELLOW
from notation import clean

PENS={'blue':BLUE,'red':RED,'black':BLACK,'pencil':PENCIL,'green':GREEN,'sky':SKY,'navy':NAVY,'faint':FAINT,'yellow':YELLOW}
def color(value):
    if value not in PENS: raise ValueError(f'Unknown pen {value!r}. Choose from {", ".join(PENS)}.')
    return PENS[value]

def number(z,low=-1000,high=1000):
    if isinstance(z,bool) or not isinstance(z,(int,float)) or not isfinite(z) or not low<=z<=high:
        raise ValueError(f'Expected a number in [{low}, {high}], found {z!r}')
    return float(z)

def graphic(p,op,origin,base,default):
    if not isinstance(op,list) or not op:raise ValueError("An operation needs a name and coordinates.")
    name,*args=op
    opts=dict(args.pop()) if args and isinstance(args[-1],dict) else {}
    pen=color(opts.pop('ink','pencil' if name=='dash' else default))
    def point(a,b):return origin+complex(number(a),number(b))
    def finish():
        if opts:raise ValueError(f"Unknown settings for {name}: {list(opts)}")
    if name in ('text','math'):
        x,y,text=args
        z=point(x,y)
        text=clean(str(text))
        align=opts.pop('align','l')
        if align not in ('l','c','r'):raise ValueError("Use l, c or r as the alignment.")
        kw=dict(align=align,grid=False,mathmode=name=='math',col=pen)
        if 'width' in opts:kw['mw']=number(opts.pop('width'),1,198)
        if 'tilt' in opts:kw['tilt']=number(opts.pop('tilt'),-.5,.5)
        if 'under' in opts:kw['under']=color(opts.pop('under'))
        if '\n' in text or not text.strip():raise ValueError('Each label needs one non-empty line.')
        p.text(z.real,z.imag,text,number(opts.pop('size',2.08),1.2,6),**kw)
    elif name=='image':
        x,y,w,file=args;z=point(x,y)
        w=number(w,1,198)
        if not isinstance(file,str) or Path(file).is_absolute():raise ValueError("Use a relative PNG or JPEG file name.")
        path=(base/file).resolve(strict=True)
        if not path.is_relative_to(base) or path.suffix.lower() not in ('.png','.jpg','.jpeg') or not path.is_file():
            raise ValueError("An image must be a local PNG or JPEG below the plan directory.")
        im=ImageReader(str(path))
        iw,ih=im.getSize()
        if min(iw,ih)<2 or iw*ih>36000000:raise ValueError('Image needs at least two rows and columns, and at most 36 megapixels.')
        if getattr(im,'_image',None) and im._image.mode in ('RGBA','LA') or 'transparency' in im._image.info:
            raise ValueError('Use an opaque insert with a white background.')
        p.inserts.append((z.real,z.imag,w,w*ih/iw,path))
    elif name in ('dot','check','brace'):
        x,y,*rest=args
        z=point(x,y)
        if name=='dot':p.dot(z,number(rest[0],.1,8) if rest else .51,pen)
        elif name=='check':p.check(z.real,z.imag,pen)
        else:p.brace(z.real,z.imag,number(rest[0],4,263),pen,right=opts.pop('right',False))
    else:
        penwidth=number(opts.pop('stroke',.211 if name=='dash' else .31),.088,2.4)
        if name in ('line','dash','arrow'):
            x,y,a,b=args
            z=point(x,y);q=point(a,b)
            if abs(z-q)<.18:raise ValueError('Line is too short.')
            first=len(p.ink)
            if name=='dash':p.dash(z,q,pen,penwidth,.79,number(opts.pop('on',2.5),.2,100),number(opts.pop('off',1.22),.2,100))
            elif name=='arrow':p.arrow(z,q,pen,penwidth,.951,min(2.62,abs(z-q)*.34),min(.91,abs(z-q)*.13),opts.pop('fill',False),.077,True)
            else:p.line(z,q,pen,penwidth,.906,.098,rule=opts.pop('ruler',True))
            if 'length' in opts:
                target=number(opts.pop('length'),.01,400)
                if abs(abs(z-q)-target)>.05:raise ValueError(f"Specified length {target} differs from coordinates by {abs(abs(z-q)-target):.3f} mm")
                if name=='dash':raise ValueError("Measure a solid line or an arrow. A dashed end can fall in a gap.")
                p.measures.append([first,len(p.ink),target,name,z.real,z.imag,q.real,q.imag])
        elif name in ('circle','arc'):
            x,y,rad,*ts=args
            z=point(x,y)
            rad=number(rad,.25,1200)
            if name=='arc':
                a,b=ts
                p.arc(z,rad,number(a,-720,720),number(b,-720,720),pen,penwidth,.925,.066)
            else:p.circle(z,rad,pen,penwidth,.91,.106,ry=number(opts.pop('ry',rad),.25,300))
        elif name in ('path','curve'):
            if len(args)!=1 or len(args[0])<2:raise ValueError('A path needs an array of points.')
            points=[point(*v) for v in args[0]]
            p.pen(points,pen,penwidth,.922,corners=name=='path')
        elif name=='box':
            x,y,w,h=args;z=point(x,y)
            p.box(z.real,z.imag,number(w,2,200),number(h,2,285),pen,penwidth)
        else:raise ValueError(f"Unknown operation {name!r}")
    finish()

def mark_bounds(p,start,img):
    bounds=[ins[:4] for ins in p.inserts[img:]]
    lo=[x for x,y,w,h in bounds];hi=[x+w for x,y,w,h in bounds]
    top=[y for x,y,w,h in bounds];bottom=[y+h for x,y,w,h in bounds]
    for c,path in p.ink[start:]:
        if not path:continue
        xs,ys=zip(*((a,b) for a,b,w,q in path))
        lo.append(min(xs));hi.append(max(xs));top.append(min(ys));bottom.append(max(ys))
    if not lo:raise ValueError('A graphic cannot be empty.')
    return min(lo),min(top),max(hi),max(bottom)

def figure(p,block,top,base,pen,sheet=False):
    origin=0j if sheet else complex(21,top)
    h=297 if sheet else number(block['height'],1,260)
    start=len(p.ink);img=len(p.inserts)
    if not isinstance(block.get('ops'),list):raise ValueError('A diagram needs an ops array.')
    for j,op in enumerate(block['ops'],1):
        try:graphic(p,op,origin,base,pen)
        except (ValueError,TypeError,KeyError,IndexError,OSError) as exc:raise ValueError(f"Drawing operation {j}: {exc}") from exc
    a,b,c,d=mark_bounds(p,start,img)
    if not sheet and (b<top-.8 or d>top+h+.8 or a<12 or c>198):
        raise ValueError(f"Figure extends outside its slot. Local bounds {(round(a-21,1),round(b-top,1),round(c-21,1),round(d-top,1))}, height {h}. Move labels or enlarge it.")
    return h
