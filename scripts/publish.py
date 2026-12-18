"""Trace validation, local C++ scan rendering, and verified A4 PDF packaging."""
from pathlib import Path
import math, os, sys, re, subprocess, tempfile, hashlib, shutil, platform, json
from concurrent.futures import ThreadPoolExecutor
from reportlab import rl_config
rl_config.useA85=0
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from PIL import Image
from pypdf import PdfReader
from layout import Layout,PAPER

CREDIT=('Pen strokes adapted, normalized and combined from Consortium, Unipen train_r01_v07 '
        '(1999), https://doi.org/10.5281/zenodo.1195803 and Lambert Schomaker, PluColl (1996), '
        'https://doi.org/10.5281/zenodo.7894283. Data under CC BY 4.0, https://creativecommons.org/licenses/by/4.0/')

def compiler():
    source=Path(__file__).resolve().parent/'ink'/'press.cpp'
    digest=hashlib.sha256(source.read_bytes()+platform.machine().encode()+sys.platform.encode()).hexdigest()[:20]
    folder=Path(os.environ.get('XDG_CACHE_HOME') or (Path.home()/('Library/Caches' if sys.platform=='darwin' else '.cache')))/'handwritten-pdf'
    folder.mkdir(mode=0o700,parents=True,exist_ok=True)
    target=folder/('press-'+digest)
    if target.is_file() and os.access(target,os.X_OK):return target
    cxx=shutil.which(os.environ.get('CXX','c++')) or shutil.which('clang++') or shutil.which('g++')
    if not cxx:raise ValueError("The scan renderer needs a C++17 compiler on first use.")
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        prog=Path(temp)/'press'
        subprocess.run([cxx,'-std=c++17','-O3','-ffast-math',source,'-o',prog],check=True)
        prog.chmod(0o700)
        os.replace(prog,target)
    return target

def sha(path):
    with open(path,'rb') as f:
        h=hashlib.sha256()
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()

def write_json(obj,path):
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def overlap(p):
    # Avoid false alarms from adjacent lines with different slopes. Check the
    # distance between actual ink samples only in overlapping bounding boxes.
    ordered=sorted(p.lines,key=lambda q:q[0][1])
    for i,((x,y,r,d),label,a,b) in enumerate(ordered):
        for (u,v,s,t),label2,c,e in ordered[i+1:]:
            if v>d+.4:break
            if u>r+.43 or x>s+.43:continue
            left=max(x,u)-.5;right=min(r,s)+.5;top=v-.5;bottom=min(d,t)+.5
            def cloud(start,stop):
                for _,stroke in p.ink[start:stop]:
                    for ax,ay,w,_ in stroke:
                        if left<ax<right and top<ay<bottom:yield ax,ay,w
            cells={}
            for bx,by,bw in cloud(c,e):
                cells.setdefault((int(bx),int(by)),[]).append((bx,by,bw))
            for ax,ay,w in cloud(a,b):
                for ix in range(int(ax-.7),int(ax+.7)+1):
                    for iy in range(int(ay-.7),int(ay+.7)+1):
                        for bx,by,bw in cells.get((ix,iy),()):
                            if (ax-bx)**2+(ay-by)**2<(.5*(w+bw)+.07)**2:
                                raise ValueError(f'Page {p.num}, text touches near {ax:.1f}, {ay:.1f} mm. Move {label!r} away from {label2!r}.')

def check_lengths(p,exe):
    if not p.measures:return []
    endpoints=[]
    for start,stop,target,name,x,y,u,v in p.measures:
        for xx,yy in ((x,y),(u,v)):
            pair=min(((ax,ay) for _,path in p.ink[start:stop] for ax,ay,w,d in path),
                     key=lambda z:(z[0]-xx)**2+(z[1]-yy)**2)
            endpoints.append(pair)
    result=subprocess.check_output([exe,'--measure',str(p.num)],text=True,
             input=''.join(f'{x} {y}\n' for x,y in endpoints))
    q=[complex(*map(float,line.split())) for line in result.splitlines()]
    if len(q)!=len(endpoints):raise ValueError('Measurement count mismatch')
    values=[]
    for spec,a,b in zip(p.measures,q[::2],q[1::2]):
        length=abs(b-a);target=spec[2]
        if abs(length-target)>.65:
            raise ValueError(f'Page {p.num}, expected {target} mm, measured {length:.3f} mm.')
        values.append({'kind':spec[3],'nominal_mm':target,'ink_mm':round(length,3)})
    return values

def export(p,folder,exe):
    overlap(p)
    stem=folder/str(p.num)
    with stem.with_suffix('.pen').open('w',encoding='ascii') as f:
        for col,points in p.ink:
            if not points:continue
            f.write(f'{col} {len(points)} ')
            f.write(''.join('%.4f %.4f %.4f %.4f '%pt for pt in points)+'\n')
    if p.inserts:
        with stem.with_suffix('.art').open('wb') as f:
            f.write(f'{len(p.inserts)}\n'.encode())
            for x,y,w,h,src in p.inserts:
                im=ImageReader(str(src));iw,ih=im.getSize()
                data=im.getRGBData()
                if len(data)==iw*ih:
                    # ReportLab exposes a gray insert as one channel.
                    data=b''.join(bytes([v])*3 for v in data)
                if len(data)!=iw*ih*3:raise ValueError('Use an RGB or gray insert.')
                f.write(f'{x} {y} {w} {iw} {ih}\n'.encode())
                f.write(data)
    return {'page':p.num,'blocks':p.blocks,'content':p.mapper,
            'lines':[{'text':s,'box_mm':[round(v,2) for v in box]} for box,s,_,_ in p.lines],
            'inserts':len(p.inserts),'lengths':check_lengths(p,exe)}

def render_page(folder,n,exe,options):
    page=folder/str(n)
    def f(num,suffix):
        path=(folder/str(num)).with_suffix(suffix)
        return path if path.exists() else '-'
    rev=0 if options.simplex else (n+1 if n%2 else n-1)
    raw=page.with_suffix('.rgb')
    dpi=options.dpi
    subprocess.run([exe,page.with_suffix('.pen'),raw,str(n),str(dpi),str(PAPER[options.paper]),
                    f(n,'.art'),f(rev,'.art'),f(rev,'.pen')],check=True)
    dims=(round(210*dpi/25.4),round(297*dpi/25.4))
    if raw.stat().st_size!=3*math.prod(dims):raise ValueError(f'Page {n} has incomplete scan data')
    # Encode the renderer's original RGB output without resampling or processing.
    with Image.frombytes('RGB',dims,raw.read_bytes()) as im:
        im.save(page.with_suffix('.jpg'),quality=92,subsampling=0,dpi=(dpi,dpi),optimize=True)
    raw.unlink()

def build_pdf(path,folder,book,opts,title):
    c=Canvas(str(path),pagesize=A4,pageCompression=1,lang=opts.lang,pdfVersion=(1,5),invariant=True)
    c.setTitle(title)
    c.setSubject('Digitally simulated handwriting on A4 paper. Created from supplied content.')
    c.setAuthor('');c.setCreator('OpenAI Codex | Handwritten PDF')
    c.setKeywords(CREDIT)
    titles={}
    for s,n,k in book.bookmarks:titles.setdefault(n,[]).append((s,k))
    have_title=False
    for i in range(1,book.n+1):
        jpg=folder/f'{i}.jpg'
        # Use the pixel digest as the image key, independent of temporary paths.
        with jpg.open('rb') as data:
            c.drawImage(ImageReader(data),0,0,width=A4[0],height=A4[1],preserveAspectRatio=False)
        for j,(s,k) in enumerate(titles.get(i,[])):
            token=f'section-{i}-{j}'
            c.bookmarkPage(token)
            c.addOutlineEntry(s,token,level=1 if have_title and k!='title' else 0,closed=False)
            if k=='title':have_title=True
        c.showPage()
    c.save()
    rd=PdfReader(path)
    if len(rd.pages)!=book.n:raise ValueError('Page count changed during PDF generation')
    for i,p in enumerate(rd.pages,1):
        box=p.mediabox
        if abs(float(box.width)-A4[0])>.01 or abs(float(box.height)-A4[1])>.01:
            raise ValueError('PDF page size changed')
        objs=p['/Resources']['/XObject'].get_object()
        if len(objs)!=1 or next(iter(objs.values())).get_object().get_data()!=(folder/f'{i}.jpg').read_bytes():
            raise ValueError(f'Page {i} was recompressed or lost.')
    return sha(path)

def preview(path,out,pages=None):
    """Export the final PDF through an independent reader for visual quality checks."""
    pp=shutil.which('pdftoppm')
    if not pp:raise ValueError("Install Poppler for --proof and review, or render PDF pages in your viewer.")
    out.mkdir(mode=0o700,parents=True,exist_ok=True)
    rd=PdfReader(path)
    count=len(rd.pages)
    def one(i):
        base=[pp,'-f',str(i),'-l',str(i),'-singlefile','-png']
        subprocess.run(base+['-scale-to','1460',str(path),str(out/f'page-{i:02d}')],check=True)
        if pages:
            choices=pages[i-1]['lines']
            main=[q for q in choices if len(q['text'])>=7] or choices
            focus=max(main,key=lambda q:len(q['text'])+min(11,sum(c.isdigit() for c in q['text']))-.07*abs(145-q['box_mm'][1])) if main else None
            if focus:
                a,b,c,d=focus['box_mm']
                mx=max(0,min(68,(a+c)/2-71));my=max(0,min(222,(b+d)/2-37.5))
            else:mx=33;my=104
        else:mx=33;my=104
        k=300/25.4
        subprocess.run(base+['-r','300','-x',str(round(mx*k)),'-y',str(round(my*k)),
                             '-W',str(round(142*k)),'-H',str(round(75*k)),str(path),str(out/f'detail-{i:02d}')],check=True)
    with ThreadPoolExecutor(max_workers=3) as pool:list(pool.map(one,range(1,count+1)))

def publish(plan,source,path,opts):
    exe=compiler()
    with tempfile.TemporaryDirectory(prefix='handwritten-') as name:
        d=Path(name)
        pages=[]
        def accept(p):
            pages.append(export(p,d,exe))
        book=Layout(plan,source.parent,opts,accept)
        n=book.compose()
        present={i for p in pages for i in p['blocks']}
        required={i for i,b in enumerate(plan['blocks'],1) if isinstance(b,str) or b['kind'] not in ('page','space','rule')}
        if required-present:raise ValueError(f'Unrendered content blocks: {sorted(required-present)}')
        print(f'{n} A4 page(s), {len(required)} content blocks. Rendering at {opts.dpi} dpi.',flush=True)
        with ThreadPoolExecutor(max_workers=opts.jobs) as pool:
            list(pool.map(lambda i:render_page(d,i,exe,opts),range(1,n+1)))
        title=opts.title or str(plan.get('title') or source.stem)
        digest=build_pdf(path,d,book,opts,title)
        if opts.proof:
            proof=Path(opts.proof).expanduser().resolve()
            preview(path,proof/'views',pages)
            report={'sha256':digest,'pages':pages,'page_count':n,'dpi':opts.dpi,'paper':opts.paper,'ink':opts.ink,
                    'seed':opts.seed,'warnings':plan.get('warnings',[]),
                    'checks':['block coverage','reflow text','ink bounds','label spacing','declared lengths','A4','exact page streams']}
            write_json(report,proof/'report.json')
        return digest
