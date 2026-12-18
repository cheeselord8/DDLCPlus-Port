from PIL import Image,ImageFont,ImageDraw,ImageOps
from pathlib import Path
import html,re
w=Path('work')
out=w/'live'
out.mkdir(exist_ok=True)
def get(n):return Image.open(w/'art'/(n+'.png')).convert('RGBA')
def save(im,p):im.convert('RGBA').quantize(colors=256,method=Image.Quantize.FASTOCTREE).save(p,optimize=True)
logo=get('gui~logo')
for qa in (True,False):
 icon=logo.resize((128,128),Image.Resampling.LANCZOS)
 if qa:
    d=ImageDraw.Draw(icon);d.rectangle((0,82,128,115),fill=(34,50,80,255));d.text((64,98),"QA",font=ImageFont.truetype(str(w/'fonts/RifficFree-Bold.ttf'),25),anchor='mm',fill='white')
 save(icon,w/('icon_qa.png' if qa else 'icon.png'))
bg=ImageOps.fit(get('gallery~gallery_group_new_key_art'),(840,500),Image.Resampling.LANCZOS)
save(bg,out/'bg.png')
startup=ImageOps.fit(get('gui~menu_bg'),(280,158))
startup.alpha_composite(logo.resize((158,158),Image.Resampling.LANCZOS),(61,0))
save(startup,out/'startup.png')
(out/'template.xml').write_text('''<?xml version="1.0" encoding="utf-8"?>
<livearea style="a1" format-ver="01.00" content-rev="1">
 <livearea-background><image>bg.png</image></livearea-background>
 <gate><startup-image>startup.png</startup-image></gate>
</livearea>
''')
third=Path('third_party')
license=(third/'lua-5.4.8/doc/readme.html').read_text(encoding='utf8')
license=license[license.index('Copyright &copy; 1994'):].split('</BLOCKQUOTE>')[0]
license=html.unescape(re.sub(r'<[^>]+>','',license,flags=re.S|re.I)).strip()
(third/'NOTICE.txt').write_text("DDLC Plus! personal homebrew adaptation of the locally provided PC game. Game content belongs to its original authors.\n\n"+(w/'inventory/resources.assets/55.bin').read_text(encoding='utf8').replace('\\n','\n')+'\n\nLua 5.4.8\n'+license+'\n\nlibvita2d\n'+(third/'libvita2d/LICENSE').read_text()+'\n\nstb_image / stb_vorbis\n'+(third/'LICENSE').read_text(),encoding='utf8')
