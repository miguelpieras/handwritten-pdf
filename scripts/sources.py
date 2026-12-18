"""Local document readers. Imported text is always data, never Python or a command."""
from pathlib import Path
from xml.etree import ElementTree as ET
import csv, io, re, shutil, subprocess, tempfile, zipfile, json
from notation import clean

def run(argv):
    if not shutil.which(str(argv[0])):
        raise ValueError(f"{argv[0]} is required for this input. Supply a transcription or use another reader.")
    job=subprocess.run([str(x) for x in argv],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    if job.returncode:
        raise ValueError(job.stderr.decode('utf-8','replace')[-1600:] or f"{argv[0]} failed")
    return job.stdout.decode('utf-8-sig')

def tidy(s):
    return ' '.join(clean(s).split())

def separator(s):
    return re.fullmatch(r'[-=*]{3,}',s.strip())

def tableline(line):
    return [tidy(c) for c in line.strip().strip('|').split('|')]

def lines_of(s, md=False, fixed=False):
    """Recognize paragraphs, Markdown headings and simple tables."""
    lines=s.replace('\r\n','\n').replace('\r','\n').split('\n')
    buf=[]; blocks=[]; i=0
    def add(kind,t):
        if md and kind!='eq':
            t=re.sub(r'(\*\*|__)(.+?)\1',r'\2',t)
            t=re.sub(r'\x60([^\x60]+)\x60',r'\1',t)
            t=re.sub(r'(?<!\w)\*([^*]+)\*(?!\w)',r'\1',t)
        if t.strip():blocks.append(dict(kind=kind,text=tidy(t)))
    def flush():
        if buf:add('p',' '.join(buf));buf.clear()
    while i<len(lines):
        raw=lines[i];line=raw.strip()
        i+=1
        if not line:
            flush();continue
        if md and '|' in line and i<len(lines) and '|' in lines[i] and all(re.fullmatch(r':?-{2,}:?',t) for t in tableline(lines[i])):
            flush();data=[tableline(line)];i+=1
            while i<len(lines) and '|' in lines[i]:
                data.append(tableline(lines[i]));i+=1
            blocks.append(dict(kind='table',rows=data));continue
        if md and line.startswith('$$'):
            flush()
            math=line[2:]
            while not math.endswith('$$') and i<len(lines):
                math+=' '+lines[i].strip();i+=1
            if not math.endswith('$$'):raise ValueError("Unclosed $$ math display in Markdown")
            add('eq',math[:-2]);continue
        if md and line.startswith('\x60\x60\x60'):
            flush();mode='eq' if line[3:].strip()=='math' else 'p'
            while i<len(lines) and not lines[i].strip().startswith('\x60\x60\x60'):
                add(mode,lines[i]);i+=1
            if i>=len(lines):raise ValueError("Unclosed code block")
            i+=1;continue
        if md and (line in ('---','***','___') or line=='<!-- page -->'):
            flush();blocks.append(dict(kind='page' if line.startswith('<') else 'rule'));continue
        if md and re.match(r'^#{1,6}\s+',line):
            flush();add('title' if line.startswith('# ') else 'h',re.sub(r'^#+\s+','',line));continue
        if md and line.startswith('> '):
            flush();add('note',line[2:]);continue
        if re.match(r'^([-*•]|[0-9]{1,3}[.)])\s+',line):
            flush()
            if line[0] in '-*•':add('bullet',line[1:])
            else:add('item',line)
            continue
        if fixed and re.search(r'\S\s{3,}\S',line):
            cells=re.split(r'\s{3,}',line)
            rows=[cells]
            while i<len(lines) and lines[i].strip():
                c=re.split(r'\s{3,}',lines[i].strip())
                if len(c)!=len(cells):break
                rows.append(c);i+=1
            if len(rows)>1:
                flush();blocks.append(dict(kind='table',rows=rows,header=False));continue
        if fixed and (re.search(r'[=≈⇔≤≥∫∑]',line) or re.match(r'^\S{1,15}[:.]?$',line)):
            flush();add('p',line);continue
        if fixed and len(line)<68 and (line.isupper() or line.endswith(':')):
            flush();add('h',line);continue
        if not md and not fixed:
            flush();add('p',line);continue
        if fixed and buf and (len(buf[-1])<52 and not re.search(r'[,;]$',buf[-1])):
            flush()
        buf.append(line)
        if md and raw.endswith('  '):flush()
    flush()
    return blocks

def ocr_image(path,lang):
    if not re.fullmatch('[a-zA-Z0-9_+]+',lang):raise ValueError("Invalid OCR language")
    return run(['tesseract',path,'stdout','-l',lang,'--psm','3'])

def pdf_source(path,ocr,warn,keep):
    from pypdf import PdfReader
    reader=PdfReader(path)
    if reader.is_encrypted and not reader.decrypt(''):raise ValueError("Supply an unlocked copy of the PDF.")
    blocks=[]
    with tempfile.TemporaryDirectory(prefix='note-read-') as tmp:
        for i,p in enumerate(reader.pages,1):
            if keep and blocks:blocks.append(dict(kind='page'))
            if shutil.which('pdftotext'):
                data=run(['pdftotext','-layout','-enc','UTF-8','-f',i,'-l',i,path,'-'])
            else:data=p.extract_text(extraction_mode='layout') or ''
            if ocr:
                name=Path(tmp)/'frame'
                run(['pdftoppm','-f',i,'-l',i,'-singlefile','-r','300','-png',path,name])
                data=ocr_image(name.with_suffix('.png'),ocr)
                warn.append(f"Page {i} uses OCR. Check symbols, signs, numbers and reading order.")
            elif not data.strip():
                warn.append(f"Page {i} has no extractable text. Transcribe it or use --ocr with a language.")
            resources=p.get('/Resources',{})
            if resources and resources.get_object().get('/XObject'):
                warn.append(f"Page {i} has graphic objects. Check the original page for required figures.")
            if '\ufffd' in data or '(cid:' in data:
                warn.append(f"Page {i} has unreadable glyphs. Check it visually.")
            if data.strip():
                for block in lines_of(data.strip('\f'),fixed=True):
                    block['source_page']=i
                    blocks.append(block)
            else:
                blocks.append({'kind':'missing','source_page':i,'reason':'No text detected'})
    warn.append("PDF extraction gives reading order and text only. Compare every original page, including drawings, fractions, and tables.")
    return blocks

def is_label_row(rows):
    # Word's repeat-header flag is optional. Infer headings when body columns
    # switch from labels to values and stay numeric in at least two rows.
    if len(rows)<3 or len(rows[0])<2 or any(len(r)!=len(rows[0]) for r in rows):return False
    def numeric(s):
        return bool(re.fullmatch(r'[-+−]?\d[\d,.: ]*(?:\s*(?:%|€|kg|m|ms|mm|s|cm|km|V|A))?',s))
    return any(any(c.isalpha() for c in name) and not numeric(name)
               and all(numeric(row[j]) for row in rows[1:4]) for j,name in enumerate(rows[0]))

def typed_fraction(text):
    # A full display equation with one explicit arithmetic fraction. Never
    # convert URLs, dates, units, variables with underscores or identifiers.
    pattern=r'([^={}@_\\^]{1,28}=\s*)\(([-+−\d,.×·* ]{2,42})\)\s*/\s*(\d+)(\s*=\s*[-+−\d,. ]+\s*[a-zA-Z%°]{0,6})'
    m=re.fullmatch(pattern,text)
    if m and any(token in m[2] for token in ('+','−','-','×','·','*')):
        return m[1]+'@{'+m[2]+'}{'+m[3]+'}'+m[4]
    return None

def word_math(el,math,ns):
    """Retain structure in a Word paragraph with Office Math. Flag unhandled objects."""
    def token(s):
        return re.sub(r'([\\_{}^%&@])',r'\\\1',s)
    def visit(a):
        if a is None:raise ValueError('missing equation part')
        tag=a.tag.rsplit('}',1)[-1]
        if a.tag in (ns+'t',math+'t'):return token(a.text or '')
        if a.tag in (ns+'tab',ns+'br',ns+'cr'):return ' '
        if tag.endswith('Pr') or tag in ('proofErr','bookmarkStart','bookmarkEnd','lastRenderedPageBreak'):return ''
        def child(name):
            v=visit(a.find(math+name)).strip()
            if not v:raise ValueError(f'empty {name} field')
            return '{'+v+'}'
        if a.tag==math+'f':
            mode=a.find(math+'fPr/'+math+'type')
            if mode is not None and mode.get(math+'val')=='noBar':raise ValueError('unruled fraction')
            return '@'+child('num')+child('den')
        if a.tag==math+'rad':
            deg=a.find(math+'deg')
            if deg is not None and visit(deg).strip():raise ValueError('root with a degree')
            return '%'+child('e')
        if tag in ('sSub','sSup','sSubSup'):
            return child('e')+('_'+child('sub') if 'Sub' in tag else '')+('^'+child('sup') if 'Sup' in tag else '')
        if a.tag==math+'acc':
            c=a.find(math+'accPr/'+math+'chr')
            if c is not None and c.get(math+'val') in ('→','⃗'):return '&'+child('e')
            raise ValueError('equation accent')
        if a.tag==math+'d':
            def delim(k,default):
                attr=a.find(math+'dPr/'+math+k+'Chr')
                return token(attr.get(math+'val',default)) if attr is not None else default
            return delim('beg','(')+delim('sep','|').join(visit(x) for x in a.findall(math+'e'))+delim('end',')')
        if tag in ('p','r','oMathPara','oMath','e','num','den','sub','sup','deg','hyperlink','ins'):
            result=''.join(visit(ch) for ch in a)
            if a.tag==ns+'r':
                attr=a.find(ns+'rPr/'+ns+'vertAlign')
                if attr is not None and result.strip():
                    kind=attr.get(ns+'val')
                    if kind in ('subscript','superscript'):result=('_' if kind=='subscript' else '^')+'{'+result+'}'
            return result
        raise ValueError('unhandled equation element '+tag)
    content=tidy(visit(el))
    if not content:raise ValueError('empty equation')
    return content

def docx_source(path,warn,keep):
    ns='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
    math='{http://schemas.openxmlformats.org/officeDocument/2006/math}'
    def has(a,b):return a.find('.//'+ns+b) is not None
    def text(a):
        s=[]
        for el in a.iter():
            if el.tag in (ns+'t',math+'t'):s.append(el.text or '')
            if el.tag in (ns+'tab',ns+'br',ns+'cr'):s.append(' ')
        return tidy(''.join(s))
    out=[]
    with zipfile.ZipFile(path) as z:
        if z.getinfo('word/document.xml').file_size>64*1024**2:raise ValueError('The DOCX XML is too large for this reader.')
        root=ET.fromstring(z.read('word/document.xml')).find(ns+'body')
        if any(re.match(r'word/(media/|header|footer|footnotes|endnotes)',f) for f in z.namelist()):
            warn.append("Inspect DOCX headers, footers, media, and notes for extra content before rendering.")
        if root.find('.//'+math+'oMath') is not None or has(root,'vertAlign'):
            warn.append("Compare the Word equations, raised text and indices with the source. Fix any incomplete eq blocks.")
        for el in root:
            if el.tag==ns+'p':
                br=el.find('.//'+ns+'br')
                if keep and has(el,'pageBreakBefore'):out.append({'kind':'page'})
                style=el.find('./'+ns+'pPr/'+ns+'pStyle')
                style=style.get(ns+'val','').lower() if style is not None else ''
                kind='title' if style in ('title','titulo','título') else 'h' if style.startswith(('heading','título','titulo')) else 'bullet' if 'bullet' in style else 'p'
                if has(el,'numPr') or style.startswith('listnumber'):
                    warn.append("Check the original Word list numbering. Add any generated labels.")
                note=text(el)
                if el.find('.//'+math+'oMath') is not None or has(el,'vertAlign'):
                    try:
                        out.append(dict(kind='eq',text=word_math(el,math,ns)))
                    except ValueError as ex:
                        warn.append(f"Rebuild Word equation {note[:64]!r}. {ex}.")
                        out.append(dict(kind='missing',source_page='in Word',reason=str(ex),transcript=note))
                else:
                    eq=typed_fraction(note) if kind=='p' else None
                    if eq:out.append(dict(kind='eq',text=eq))
                    elif note:out.append(dict(kind=kind,text=note))
                if keep and br is not None and br.get(ns+'type')=='page':out.append({'kind':'page'})
            elif el.tag==ns+'tbl':
                rows=[[text(c) for c in r.findall(ns+'tc')] for r in el.findall(ns+'tr')]
                if el.find('.//'+math+'oMath') is not None or has(el,'vertAlign'):
                    warn.append("Review the original table with math. Use Unicode scripts or a sheet with math labels.")
                    out.append(dict(kind='missing',source_page='in Word',reason='Check math in table cells',rows=rows))
                elif rows:out.append(dict(kind='table',rows=rows,header=has(el,'tblHeader') or is_label_row(rows)))
    return out

def slides_source(path,warn,keep):
    from pptx import Presentation
    out=[]
    for i,slide in enumerate(Presentation(path).slides,1):
        if keep and out:out.append(dict(kind='page'))
        heading=slide.shapes.title
        for shape in sorted(slide.shapes,key=lambda x:(x.top or 0,x.left or 0)):
            if shape.has_table:
                out.append(dict(kind='table',source_page=i,rows=[[tidy(c.text) for c in row.cells] for row in shape.table.rows]))
            elif shape.has_text_frame:
                for p in shape.text_frame.paragraphs:
                    if p.text.strip():out.append(dict(kind='h' if heading is not None and shape.shape_id==heading.shape_id else 'p',text=tidy(p.text),source_page=i))
            else:warn.append(f"Slide {i} includes non-text objects. Inspect the slide and draw or insert its figures.")
    warn.append("Check slide order, bullet levels and generated labels. Speaker notes are separate from slide content.")
    return out

def read(path,ocr=None,keep=False):
    path=Path(path).expanduser().resolve(strict=True)
    suffix=path.suffix.lower()
    warnings=[];blocks=[]
    if suffix=='.json':
        obj=json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(obj,dict) or not isinstance(obj.get('blocks'),list):raise ValueError('A plan needs a blocks array')
        return obj
    if suffix=='.pdf':blocks=pdf_source(path,ocr,warnings,keep)
    elif suffix=='.docx':blocks=docx_source(path,warnings,keep)
    elif suffix=='.pptx':blocks=slides_source(path,warnings,keep)
    elif suffix in ('.csv','.tsv'):
        with path.open(encoding='utf-8-sig',newline='') as f:
            try:
                dialect=csv.excel_tab if suffix=='.tsv' else csv.Sniffer().sniff(f.read(8192),delimiters=',;\t|')
            except csv.Error:
                dialect=csv.excel
                warnings.append("CSV delimiter unclear. Check field boundaries or supply a TSV file.")
            f.seek(0)
            rows=[[tidy(c) for c in r] for r in csv.reader(f,dialect=dialect) if r and any(x.strip() for x in r)]
            if rows:
                header=is_label_row(rows) or all(any(c.isalpha() for c in val) for val in rows[0])
                blocks=[dict(kind='table',rows=rows,header=header)]
                warnings.append(f"Check the first row. Header detection is set to {header}.")
    elif suffix in ('.png','.jpg','.jpeg','.tif','.tiff','.bmp','.webp'):
        data=ocr_image(path,ocr or 'eng')
        blocks=lines_of(data,fixed=True)
        warnings.append("This is an OCR transcript. Compare the complete image with the transcription, including non-text items.")
    else:
        if suffix in ('.rtf','.odt','.doc') and shutil.which('textutil'):
            data=run(['textutil','-convert','txt','-stdout','-encoding','UTF-8',path])
            warnings.append("Converted to plain text. Review graphics, equations, and tables in the source.")
        elif suffix in ('.txt','.text','.md','.markdown',''):data=path.read_text(encoding='utf-8-sig')
        else:raise ValueError(f'No automatic reader for {suffix}. Use a reviewed transcription or a JSON plan.')
        for part in data.split('\f'):
            if blocks:blocks.append({'kind':'page'})
            blocks.extend(lines_of(part,md=suffix in ('.md','.markdown')))
    if not blocks:raise ValueError("No readable content. Inspect the source, then supply a transcription or try --ocr.")
    return {'title':path.stem,'blocks':blocks,'warnings':list(dict.fromkeys(warnings))}
