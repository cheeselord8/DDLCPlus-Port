from pathlib import Path
import math,io,sys,functools
from PIL import Image,ImageDraw,ImageChops
from lupa.lua54 import LuaRuntime
w=Path('work')
out=w/'host'
out.mkdir(exist_ok=True)
class Host:
    def __init__(self,qa=True,verbose=False,source=False):
        self.lua=LuaRuntime(unpack_returned_tuples=True)
        self.g=self.lua.globals()
        self.media=(w/'media.bin').open('rb')
        self.locale=(w/'game/locales.bin').open('rb')
        self.g.languageBytes=self.language_bytes
        self.img=None
        self.t=123.456
        self.calls=0
        self.lua.execute('''logs={} storage={} curr={} function alog(s) logs[#logs+1]=s end
function voice(ch,off,len,loop,start,ending,repeatAt,fade) curr[ch]=off end function mixvol() end function audioState(ch) return 1, (curr[ch] or 0)>0 end
function writefile(k,d) storage[k]=d return true end
function readfile(k,backup) return storage[backup and (k..".bak") or k],backup end
function walltime() return "2026-12-18  21:15",21,15,37 end
''')
        if verbose:self.g.alog=print
        self.g.blit=self.blit
        self.g.rect=self.rect
        self.g.ArchiveLength=(w/'media.bin').stat().st_size
        self.g.Version='01.00-QA' if qa else '01.00'
        self.g.T=self.t
        if source:
            names=['work/game/assets.lua','work/game/script.lua','work/game/languages.lua','src/state.lua','src/locale.lua','src/vm.lua','src/draw.lua','src/desktop.lua','src/menu.lua','src/effects.lua','src/play.lua']
            if qa:names+=['src/qa.lua']
            names+=['src/app.lua']
            self.lua.execute('\n'.join(Path(n).read_text(encoding='utf8') for n in names))
        else:
            self.lua.execute((w/('DDLPQ0001' if qa else 'DDLP00001')/'bundle.lua').read_text(encoding='utf8'))
    def language_bytes(self,off,n):
        self.locale.seek(off)
        return self.locale.read(n)
    @functools.lru_cache(maxsize=85)
    def bitmap(self,off,n):
        if off==-1:return Image.open(w/'game/hidden.png').convert('RGBA')
        if off<=-100:return Image.open(io.BytesIO(self.language_bytes(-off-100,n))).convert('RGBA')
        self.media.seek(off)
        return Image.open(io.BytesIO(self.media.read(n))).convert('RGBA')
    def color(self,c,a=255):
        return (int(c)>>16&255,int(c)>>8&255,int(c)&255,max(0,min(255,int(a))))
    def blit(self,off,n,x,y,width,height,c,a,sx=0,sy=0,sw=0,sh=0,angle=0):
        self.calls+=1
        if self.img is None or width<1 or height<1 or a<=0:return
        im=self.bitmap(off,n)
        if sw and sh:im=im.crop((sx,sy,sx+sw,sy+sh))
        if (width,height)!=im.size:im=im.resize((width,height),Image.Resampling.BILINEAR)
        if c!=0xffffff or a<255:im=ImageChops.multiply(im,Image.new('RGBA',im.size,self.color(c,a)))
        if angle:
            im=im.rotate(-math.degrees(angle),resample=Image.Resampling.BILINEAR,expand=True)
            x+=(width-im.width)/2;y+=(height-im.height)/2
        elif x!=int(x) or y!=int(y):
            px,py=round(x),round(y)
            im=im.transform(im.size,Image.Transform.AFFINE,(1,0,px-x,0,1,py-y),Image.Resampling.BILINEAR)
            x,y=px,py
        self.img.alpha_composite(im,(int(x),int(y)))
    def rect(self,x,y,width,height,c,a):
        if self.img is None or width<1 or height<1:return
        self.img.alpha_composite(Image.new('RGBA',(width,height),self.color(c,a)),(x,y))
    def tick(self,k='',dt=.033,shot=None,touch=None,drag=False):
        self.t+=dt
        b={'':0,'x':0x4000,'o':8192,'sq':32768,'tri':4096,'u':16,'r':32,'d':64,'l':128,'start':8,'select':1,'L':256,'R':512}.get(k,k)
        self.calls=0
        if shot:self.img=Image.new('RGBA',(960,544),(17,24,44,255))
        self.g.tick(self.t,dt,b,b,*(touch or (-1,-1)),bool(touch) and not drag)
        if shot:
            self.img.save(out/(shot+'.png'));self.img=None
            print(shot,self.g.U.page,self.g.U.sel,self.calls)
    def press(self,keys):
        for k in keys.split():self.tick(k,.08)
    def qa(self,i):
        self.lua.execute('U.qaFrom="title" page("qa",'+str(i)+')')
        self.tick('x')
if __name__=='__main__':
    h=Host()
    h.tick(shot='warning')
    h.press('x')
    if h.g.U.page=='splash':h.press('x')
    h.tick(dt=.65,shot='title')
    h.press('x')
    h.tick(shot='name')
    h.press('x r x start x')
    h.tick(dt=1,shot='start')
    for _ in range(7):h.press('x x')
    h.tick(dt=.8,shot='sayori')
    h.press('start d d x')
    h.tick(shot='slots')
    h.press('x start d x')
    h.tick(shot='history')
    h.press('o d x o')
    for i,mode in [(2,'club'),(3,'poetry'),(4,'sharing'),(5,'choice'),(6,'poem'),(7,'special'),(8,'glitch'),(9,'poetry3'),(10,'monika'),(12,'desktop')]:
        h.qa(i)
        if i==3:h.tick('x')
        if i==4:h.press('x x')
        h.tick(dt=.8,shot=mode)
    for i,p in [(2,'sides'),(3,'files'),(4,'gallery'),(5,'music'),(6,'mail'),(7,'settings')]:
        h.lua.execute('desktop('+str(i)+')')
        h.tick('x',shot=p)
