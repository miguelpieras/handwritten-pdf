#!/usr/bin/env python3
"""Command-line entry point. Run the sibling handwrite launcher."""
import argparse, sys, os, shutil, tempfile, subprocess
from pathlib import Path
from contextlib import contextmanager
root=Path(__file__).resolve().parent
sys.path[:0]=[str(root),str(root/'ink')]
from layout import PAPER
from sources import read
from publish import compiler, publish, preview, write_json

@contextmanager
def output_file(out,source,suffix,force=False):
    if out.suffix.lower()!=suffix:raise ValueError(f'Use an output file ending in {suffix}')
    if out.resolve()==source or out.is_symlink() or (out.exists() and out.samefile(source)):
        raise ValueError('Choose a separate output. The original must stay intact.')
    if out.exists() and not force:raise ValueError(f'{out} exists. Choose a new name or use --replace for a previous output.')
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent,prefix='.handwritten-') as name:
        tmp=Path(name)/('result'+suffix)
        yield tmp
        if force:os.replace(tmp,out)
        else:os.link(tmp,out)

def empty_folder(folder):
    if folder is not None:
        p=Path(folder).expanduser().absolute()
        if p.is_symlink() or p.exists() and (not p.is_dir() or any(p.iterdir())):
            raise ValueError(f'Use an empty folder for proofs: {p}')
        return p

def main():
    parser=argparse.ArgumentParser(description='Compose a scanned-style handwritten A4 PDF locally.')
    modes=parser.add_subparsers(dest='command',required=True)
    modes.add_parser('doctor',help='Check the renderer and optional readers')
    prep=modes.add_parser('prepare',help='Extract content to an editable JSON plan')
    prep.add_argument('--inspect',type=Path,help='Export PDF previews, inserts and source paths in mm to a new folder')
    render=modes.add_parser('render',help='Render a document or JSON plan to PDF')
    review=modes.add_parser('review',help='Render pages and close-ups for inspection')
    for s in (prep,render,review):
        s.add_argument('source',type=Path)
        s.add_argument('-o','--output',type=Path,required=s is not render)
    for s in (prep,render):
        s.add_argument('--ocr',metavar='LANG',help='Read all PDF pages or a local image with Tesseract, e.g. spa+eng')
        s.add_argument('--keep-pages',action='store_true',help='Start a new sheet at each source page break')
        s.add_argument('--replace',action='store_true',help='Replace an existing output at the requested path')
    render.add_argument('--paper',choices=PAPER,default='plain')
    render.add_argument('--ink',choices=('blue','black'),default='blue')
    render.add_argument('--seed',type=int,default=0,help='Select a repeatable handwriting variation')
    render.add_argument('--lang',default='und',help='PDF language code, e.g. es-ES')
    render.add_argument('--title',help='PDF title in properties')
    render.add_argument('--no-folio',action='store_true',help='Omit handwritten page numbers')
    render.add_argument('--simplex',action='store_true',help='Omit writing visible through the reverse side')
    render.add_argument('--dpi',type=int,default=320,help='72 to 450. Use 140 for working proofs.')
    render.add_argument('--jobs',type=int,default=2,choices=range(1,5))
    render.add_argument('--proof',type=Path,help='Write an inspection report and page images into a new directory')
    args=parser.parse_args()
    if args.command=='doctor':
        import importlib.util
        print('Python',sys.executable,'\nRenderer',compiler())
        for s in ('pdftoppm','pdftotext','tesseract','textutil'):
            print(s,shutil.which(s) or 'optional, unavailable')
        for package in ('pptx','pdfplumber'):
            print(package,'available' if importlib.util.find_spec(package) else 'optional, unavailable')
        if shutil.which('tesseract'):
            check=subprocess.run(['tesseract','--list-langs'],capture_output=True,text=True)
            print('OCR languages',', '.join(check.stdout.splitlines()[1:]) or 'check Tesseract language data')
        print("Core dependencies ready.")
        return
    path=args.source.expanduser().resolve(strict=True)
    if args.command=='review':
        preview(path,empty_folder(args.output))
        print('Proofs',args.output)
        return
    if args.command=='render':
        if not 72<=args.dpi<=450:raise ValueError('Use 72 to 450 dpi')
        args.proof=empty_folder(args.proof)
    plan=read(path,ocr=args.ocr,keep=args.keep_pages)
    for w in plan.get('warnings',[]):print('Review:',w,file=sys.stderr)
    out=(args.output or path.with_name(path.stem+' - Handwritten.pdf')).expanduser().absolute()
    with output_file(out,path,'.json' if args.command=='prepare' else '.pdf',args.replace) as tmp:
        if args.command=='prepare':
            if args.inspect:
                from inspect_pdf import inspect_source
                inspect_source(path,empty_folder(args.inspect))
            write_json(plan,tmp)
            print(len(plan['blocks']),'blocks')
        else:
            digest=publish(plan,path,tmp,args)
            print('Checked PDF, SHA256',digest)
    print(out)
if __name__=='__main__':
    try:main()
    except (ValueError,TypeError,RuntimeError,FileNotFoundError,OSError,subprocess.CalledProcessError,ImportError) as err:
        sys.exit(f'handwrite: {err}')
