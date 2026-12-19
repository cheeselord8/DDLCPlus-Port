"""Compile optional text packs from this install's Unity language bundles.

The embedded text section contains data only. It never contains executable
code or user-provided filenames. All languages share the same story bytecode.
"""
import io,struct,unicodedata
from PIL import Image,ImageFont,ImageDraw
from fontTools.ttLib import TTFont
from inventory import load,base
from compile_game import clean,lua,build
from textkeys import keys,L

codes=['en-us','de-de','fr-fr','it-it','pt-br','spa','spa-m9','pyc','ja','ko','zh-cn','zh-tw']
labels=['English','Deutsch','Français','Italiano','Português (Brasil)','Español','Español (Latinoamérica)','Русский','日本語','한국어','简体中文','繁體中文']
short=['English','Deutsch','Français','Italiano','Português (Brasil)','Español','Español (Latinoamérica)','Russian','Japanese','Korean','Simplified Chinese','Traditional Chinese']
groups=['latin']*8+['ja','ko','zh-cn','zh-tw']
fonts={'latin':'NotoSansCJKjp-Regular','ja':'NotoSansCJKjp-Regular','ko':'NotoSansCJKkr-Regular','zh-cn':'NotoSansCJKsc-Regular','zh-tw':'NotoSansCJKtc-Regular'}
def read(code):
    p=next(base.rglob('lang'+code+'.cy'))
    lang=next(o.read_typetree() for o in load(p).objects if o.type.name=='MonoBehaviour')
    data={q['label']:dict(zip(q['keys'],q['values'])) for q in lang['linesdict']}
    missing=[(b,k) for b,k in keys if k not in data[b]]
    assert all(not L[b][k] and b=='ch0_main' for b,k in missing)
    return [unicodedata.normalize('NFC',clean(data[b].get(k,L[b][k]))).replace('\u00a0',' ') for b,k in keys]
def load_fonts():
    d=build/'fonts'
    d.mkdir(exist_ok=True)
    if not all((d/(f+'.otf')).exists() for f in fonts.values()):
        for obj in load(next(base.rglob('gui.cy'))).objects:
            if obj.type.name!='Font' or obj.peek_name() not in fonts.values():continue
            f=obj.read()
            (d/(f.m_Name+'.otf')).write_bytes(bytes(f.m_FontData))
    return {k:d/(f+'.otf') for k,f in fonts.items()}
def atlas(path,charset,group):
    size=24
    with TTFont(path,lazy=True) as f:cmap=f.getBestCmap()
    face=ImageFont.truetype(str(path),size,layout_engine=ImageFont.Layout.BASIC)
    w=2048 if len(charset)>900 else 1024
    im=Image.new('RGBA',(w,2048))
    d=ImageDraw.Draw(im)
    x=y=row=0
    metrics=[]
    missing=[]
    for ch in sorted(charset):
        if ord(ch)<32:continue
        if ord(ch) not in cmap:
            missing.append(ch)
            continue
        l,t,r,b=face.getbbox(ch,anchor='ls')
        glyphwidth=max(1,r-l+2)
        glyphheight=max(1,b-t+2)
        if x+glyphwidth+1>w:y+=row+1;x=row=0
        assert y+glyphheight<2048,(group,ch,y)
        d.text((x-l+1,y-t+1),ch,font=face,anchor='ls',fill='white')
        metrics.append(struct.pack('<IHHHHhhf',ord(ch),x,y,glyphwidth,glyphheight,l-1,t-1,face.getlength(ch)))
        x+=glyphwidth+1
        row=max(row,glyphheight)
    buf=io.BytesIO()
    im.crop((0,0,w,y+row)).save(buf,'PNG',compress_level=4)
    print(group,len(metrics),'glyphs',w,y+row,len(buf.getvalue()),'unmapped',ascii(''.join(missing)),flush=True)
    return size,w,y+row,b''.join(metrics),buf.getvalue()
def generate():
    paths=load_fonts()
    # Include Western names and punctuation with every typeface.
    basechars=set(''.join(chr(i) for i in range(32,127))+'“”‘’—–…♪•!?«»♥')|set(''.join(labels))
    chars={k:basechars.copy() for k in groups}
    tables=[]
    with (build/'locales.bin').open('wb') as out:
        out.write(b'DDLPLOC1')
        def append(data):
            pos=out.tell()
            out.write(data)
            return pos,len(data)
        for i,k in enumerate(codes):
            pack=read(k)
            assert len(pack)==len(keys)
            chars[groups[i]].update(''.join(pack))
            buf=io.BytesIO()
            if i:
                for t in pack:
                    raw=t.encode()
                    buf.write(struct.pack('<I',len(raw)))
                    buf.write(raw)
            p,n=append(buf.getvalue())
            print(k,len(pack),n,len(chars[groups[i]]),flush=True)
            tables.append([k,labels[i],short[i],groups[i],p,n])
        sets={}
        for g,charset in chars.items():
            if g!='latin':charset.update(chars['latin'])
            size,w,height,m,b=atlas(paths[g],charset,g)
            sets[g]=[size,w,height,*append(m),*append(b)]
        print('Locale archive',out.tell(),flush=True)
    with (build/'languages.lua').open('w',encoding='utf8') as f:
        print('Languages='+lua(tables),file=f)
        print('Lettersets='+lua(sets),file=f)
if __name__=='__main__':generate()
