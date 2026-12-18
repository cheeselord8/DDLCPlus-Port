from compile_game import *
from PIL import Image,ImageFont,ImageDraw
import io,hashlib
art=w/'art'
meta=json.load(open(w/'misc.json'))
dst=w/'media.bin'
out=dst.open('wb')
out.write(b'DDLP1000')
tex={}
snd={}
glyphs={}
cache={}
def write(data):
    h=hashlib.sha256(data).digest()
    if h not in cache:
        cache[h]=[out.tell(),len(data)]
        out.write(data)
    return cache[h]
def store(key,im,exact=False):
    im=im.convert('RGBA')
    width,height=im.size
    x,y,r,b=(im.getbbox() or (0,0,1,1)) if not exact else (0,0,width,height)
    cut=im.crop((x,y,r,b))
    buf=io.BytesIO()
    if cut.getchannel('A').getextrema()[0]>=254 and (r-x)*(b-y)>48000 and not exact:
        cut.convert('RGB').save(buf,'JPEG',quality=91,subsampling=0)
    else:cut.save(buf,'PNG',compress_level=4)
    tex[key]=write(buf.getvalue())+[width,height,x,y,r-x,b-y]
def font(key,name,size,stroke=0,edge='#563f57',fill='white'):
    f=ImageFont.truetype(str(w/'fonts'/(name+'.ttf')),size)
    atlas=Image.new('RGBA',(1024,1024))
    draw=ImageDraw.Draw(atlas)
    chars={}
    x=y=row=0
    charset=''.join(chr(c) for c in range(32,127))+''.join(chr(c) for c in range(160,256))+'“”‘’—–…♥♪•→←×★♡□△○▸◆↵'
    for ch in charset:
        l,t,r,b=f.getbbox(ch,anchor='ls',stroke_width=stroke)
        width,height=max(1,r-l+2),max(1,b-t+2)
        if x+width+1>1024:y+=row+1;x=row=0
        assert y+height<=1024
        draw.text((x-l+1,y-t+1),ch,fill=fill,font=f,anchor='ls',stroke_width=stroke,stroke_fill=edge)
        chars[ch]=[x,y,width,height,l-1,t-1,round(f.getlength(ch),2)]
        x+=width+1;row=max(height,row)
    glyphs[key]=[size,chars]
    store('font/'+key,atlas.crop((0,0,1024,y+row)),True)
font('say','Aller_Rg',22,2,'#683e58')
font('dark','Aller_Rg',22)
font('round','RifficFree-Bold',30,2,'#d369a1')
font('hot','RifficFree-Bold',30,2,'#a93372','#ffe7f5')
font('menu','RifficFree-Bold',30)
font('ui','HKGrotesk-SemiBold',21)
font('head','HKGrotesk-Bold',30)
font('small','HKGrotesk-Medium',17)
font('mono','VerilySerifMono',19)
font('pen','DrewHandwriting2',29)
for name in ['s1','n1','y1','m1','y2','y3']:font(name,name,32)
for p in sorted(art.glob('*.png')):
    k=p.stem.replace('~','/')
    if 'atlas' in k or 'sdf' in k or k.startswith('menu/'):continue
    with Image.open(p) as im:store(k,im)
for i,g in enumerate(meta['Gallery']):
    with Image.open(art/(g[2].replace('/','~')+'.png')) as im:
        store('th/'+str(i+1),im.resize((164,92),Image.Resampling.LANCZOS))
for p in sorted((w/'audio').glob('*.ogg')):
    snd[p.stem.lower()]=write(p.read_bytes())
out.close()
print('textures',len(tex),'audio',len(snd),'MB',dst.stat().st_size/1e6)
print('missing audio',set(t[0] for t in meta['Audio'].values())-set(snd))
with open(build/'assets.lua','w',encoding='utf8') as f:
    for name,value in [('MediaSize',dst.stat().st_size),('Tex',tex),('Snd',snd),('Fonts',glyphs)]:print(name+'='+lua(value),file=f)
json.dump(tex,open(w/'textures.json','w'))
print(hashlib.sha256(dst.read_bytes()).hexdigest())
