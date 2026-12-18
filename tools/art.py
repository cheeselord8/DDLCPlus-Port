from inventory import *
import gc,re,io,os
from PIL import Image,ImageFont,ImageDraw
out=Path('work/art')
out.mkdir(exist_ok=True)
fonts=Path('work/fonts')
fonts.mkdir(exist_ok=True)
meta=json.load(open('work/meta.json'))
def sprite(s):
    atlas=s.m_SpriteAtlas.read() if s.m_SpriteAtlas else None
    d=next(v for k,v in atlas.m_RenderDataMap if k==s.m_RenderDataKey) if atlas else s.m_RD
    im=s.image.convert('RGBA')
    size=(round(s.m_Rect.width),round(s.m_Rect.height))
    if im.size==size:return im
    x,y=map(round,(d.textureRectOffset.x,d.textureRectOffset.y))
    canvas=Image.new('RGBA',size)
    canvas.paste(im,(x,size[1]-y-im.height))
    return canvas
def write(name,im,scale=.5):
    name=name.lower()
    im=im.convert('RGBA')
    if scale!=1:
        im=im.resize(tuple(max(1,round(a*scale)) for a in im.size),Image.Resampling.LANCZOS)
    path=out/(name.replace('/','~')+'.png')
    im.save(path,compress_level=2)
def part(n):
    print(n,flush=True)
    env=load(next(base.rglob(n+'.cy')) if not n.endswith('assets') else base/n)
    paths={}
    if not n.endswith('assets'):
        for path,ptr in next(o.read() for o in env.objects if o.type.name=='AssetBundle').m_Container:
            if '/images/' in path:paths[ptr.asset.m_PathID]=path.split('/images/')[-1].rsplit('.',1)[0].lower()
    seen=set()
    for o in env.objects:
        on=o.type.name
        if on=='Font' and n=='gui':
            f=o.read()
            if len(f.m_FontData)<2000000:(fonts/(f.m_Name+'.ttf')).write_bytes(bytes(f.m_FontData))
        if on!='Sprite' and not (on=='Texture2D' and n.startswith('shared')):continue
        s=o.read()
        name=s.m_Name.lower()
        prefix=n
        scale=0.5
        if n.startswith('shared'):
            if 'sdf' in name or name in ('font texture','background','uisprite','knob') or 'sactx' in name:continue
            prefix='os'
            if getattr(s,'m_Width',100)<96:scale=1
        if n=='gui':
            if name not in 'logo,menu_art_m,menu_art_s,menu_art_y,menu_art_n,menu_art_s_break,menu_bg,menu_bg_m,main_menu,game_menu,namebox,textbox,textbox_monika,choice_hover_background,choice_idle_background,ctc,slot_idle_background,notify,skip_arrow,confirm,window_icon,devcommentary_textbox,devcommentary_namebox'.split(',') and 'sticker' not in name and 'ghost' not in name:continue
            if name in ('logo','namebox','textbox','textbox_monika','ctc','devcommentary_textbox','devcommentary_namebox') or 'sticker' in name:scale=.75
        if n=='gallery_images':
            if re.search('_(?:ja|ko|spa.*|zh-..|de-de|it-it|fr-fr|pt-br|pyc)$',name):continue
            prefix='gallery'
            if name.endswith('_en-us'):name=name[:-6]
            elif name+'_en-us' in gallerynames:continue
        if n in ('sayori','natsuki','yuri','monika'):scale=.4
        if n=='poem_special' and re.search('_(?:ja|ko|spa.*|zh-..|de-de|it-it|fr-fr|pt-br|pyc)$',name):continue
        if n=='poem_special' and name.endswith('_en-us'):name=name[:-6]
        key=prefix+'/'+name
        if o.path_id in paths and n not in ('gui','gallery_images','poem_special'):key=paths[o.path_id]
        if key in seen:continue
        seen.add(key)
        try:
            im=sprite(s) if on=='Sprite' else s.image
            if im.width*im.height<5:continue
            if n in ('sayori','natsuki','yuri','monika') and im.size==(960,960):scale=.6
            if im.size==(1280,720):scale=.75
            if max(im.size)*scale>1600:scale=1600/max(im.size)
            write(key,im,scale)
            if n in ('gallery_images','poem_special','sharedassets1.assets','sharedassets2.assets','gui'):s.assets_file._cache.clear()
        except Exception as e:print('ERR',key,e,flush=True)
    print(n,len(seen),flush=True)
gallerynames={s.split(' ',3)[3].lower() for s in (Path('work/inventory/gallery_images.cy.txt')).read_text(encoding='utf8').splitlines() if s.startswith('Sprite ')}
for n in sys.argv[1:] or 'sayori natsuki yuri monika gui bg cg plus_cg menu nf1 nf2 poem_special y_kill yuri_eyesfull yuri_hack stab_censor stab sharedassets1.assets sharedassets2.assets jukebox_images credits gallery_images'.split():
    part(n);gc.collect()


