"""Gather local source views, reusable plates and original vector paths in paper mm."""
from pathlib import Path
import json,shutil,subprocess
from pypdf import PdfReader

def inspect_source(path,out):
    if path.suffix.lower()!='.pdf':raise ValueError('--inspect takes a PDF source')
    if not shutil.which('pdftoppm'):raise ValueError('Poppler is needed to inspect original pages.')
    try:import pdfplumber
    except ImportError as ex:raise ValueError('--inspect needs pdfplumber') from ex
    out.mkdir(mode=0o700,parents=True,exist_ok=True)
    rd=PdfReader(path)
    subprocess.run(['pdftoppm','-scale-to','1500','-jpeg','-jpegopt','quality=95',path,out/'page'],check=True)
    summary=[]
    with pdfplumber.open(path) as doc:
        for i,p in enumerate(doc.pages,1):
            page=rd.pages[i-1]
            factor=25.4*float(page.get('/UserUnit',1))/72
            def mm(x):return round(float(x)*factor,4)
            def point(z):return [mm(a) for a in z]
            def box(a):return [mm(a[k]) for k in ('x0','top','x1','bottom')]
            data={'page':i,'size_mm':point((p.width,p.height)),'origin':'top left, y down',
                  'words':[],'vectors':[],'image_boxes':[],'files':[]}
            for w in p.extract_words(extra_attrs=['size','fontname']):
                data['words'].append({'text':w['text'],'box':box(w),'size_pt':round(w['size'],2),'font':w['fontname']})
            for g in p.lines+p.rects+p.curves:
                parts=[[cmd[0],*(point(u) for u in cmd[1:])] for cmd in (g.get('path') or [])]
                if not parts:parts=[['m' if not j else 'l',point(z)] for j,z in enumerate(g.get('pts',[]))]
                data['vectors'].append({'kind':g['object_type'],'box':box(g),'path':parts,
                    'pen':g.get('stroking_color'),'width_mm':mm(g.get('linewidth') or 0),
                    'fill':g.get('non_stroking_color') if g.get('fill') else None})
            for im in p.images:
                data['image_boxes'].append({'box':box(im),'name':im.get('name'),'pixels':im.get('srcsize')})
            for j in range(len(page.images)):
                try:
                    im=page.images[j]
                    ext=Path(im.name).suffix.lower()
                    if ext not in ('.png','.jpg','.jpeg','.jp2','.tiff','.bmp'):continue
                    f=out/f'insert-{i:02d}-{j+1:02d}{ext}'
                    f.write_bytes(im.data)
                    data['files'].append({'file':f.name,'name':im.name,'pixels':im.image.size})
                except (ValueError,OSError,NotImplementedError,AttributeError) as err:
                    print(f'Page {i}, insert {j+1} needs manual review. {err}')
            name=f'map-{i:02d}.json'
            (out/name).write_text(json.dumps(data,ensure_ascii=False,default=str),encoding='utf-8')
            summary.append({'page':i,'map':name,'size_mm':data['size_mm'],'words':len(data['words']),
                            'vectors':len(data['vectors']),'inserts':len(data['files'])})
            p.close()
    (out/'index.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
    print(f"Source atlas in {out}. {len(summary)} pages, {sum(t['vectors'] for t in summary)} vector objects and {sum(t['inserts'] for t in summary)} image files.")
