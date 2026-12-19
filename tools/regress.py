"""Functional tests for the real Lua event loop on a memory-only host backend.

Asset index generated from the local game is required. No bridge or Vita I/O.
"""
from host import Host
import sys, random
from pathlib import Path

source='--built' not in sys.argv
normal='--normal' in sys.argv

class Player(Host):
    def __init__(self):
        super().__init__(qa=not normal,source=source)
        self.run=self.lua.execute
        self.ev=self.lua.eval
        self.run('math.randomseed(120018)')
    def check(self,expr):
        assert self.ev(expr), (expr,self.ev('U.page'),self.ev('S and S.b'),self.ev('S and S.pc'))
    def page(self,where):
        assert self.g.U.page==where,(where,self.g.U.page,self.g.U.sel)
    def tap(self,x,y):
        self.tick(touch=(x,y))
    def wait(self,n=1):
        for i in range(round(10*n)):self.tick(dt=.1)
    def new(self):
        self.page('welcome')
        self.tick()
        self.press('r x o l x')
        self.page('splash')
        self.wait(7)
        self.page('title')
        self.press('x start')
        self.page('name')
        self.press('r x sq x R x start')
        self.page('story')
        self.check('G.p.playername=="Ba" and S.b=="ch0_main" and S.state=="line" and activeSlot(37)~=nil')
        self.wait(.6)
    def clean(self):
        self.run('G=fresh() initPersistent() G.accepted=true S=nil U.dialog=nil U.toast=nil desktop()')
        self.tick()
    def state(self):
        return self.ev('table.concat({S.b,S.pc,S.state,S.line or "",S.speaker or ""},"|")')
    def glitch_free(self):
        for msg in self.g.logs.values():
            assert not msg.startswith(('NO AUDIO','ERROR','BLIT MISS')),msg

def basics(h):
    h.new()
    h.check('not U.skip and not U.auto')
    h.press('R')
    h.check('not U.fast')
    h.press('o')
    h.check('U.hidden')
    h.press('o sq')
    h.check('not U.hidden and U.auto')
    h.press('sq')
    h.check('not U.auto')
    h.press('L')
    h.page('history')
    h.press('o')
    h.page('story')
    h.press('x x')
    h.wait(2)
    first=h.state()
    h.press('select start d d x')
    h.page('slots')
    h.press('L')
    h.check('U.bank==5')
    h.press('R x')
    h.page('story')
    h.check('activeSlot(0) and activeSlot(1) and activeSlot(37)')
    h.press('x start d d d x')
    h.page('slots')
    h.press('r x')
    h.page('slots')
    h.press('l x')
    h.page('story')
    h.check('U.dialog and G.p.first_load==1')
    h.press('x')
    assert h.state()==first
    h.press('start d d x x')
    h.check('U.dialog~=nil')
    h.press('o')
    h.page('slots')
    h.press('x l x')
    h.page('story')
    h.press('start d d d x sq o')
    h.check('activeSlot(1)')
    h.press('sq l x')
    h.check('activeSlot(1)==nil')
    h.press('tri')
    assert h.state()==first
    h.press('start d d d x select')
    h.check('S and S.b=="ch0_main" and S.pc==13')
    h.press('start u x o')
    h.check('G.unlocks.dont_quit')
    h.press('x l x')
    h.page('desktop')
    h.check('G.starting==false')
    h.press('start x')
    h.page('title')
    h.press('d d x')
    h.page('settings')
    h.tap(781,117)
    h.check('G.settings.speed==105')
    h.press('d r d l d l d x d x d x d x d x')
    h.check('G.settings.auto==5 and G.settings.music==65 and G.settings.sound==70 and G.settings.skip and G.settings.warn and G.settings.censor and G.settings.contrast and not G.settings.touch')
    h.tap(64,118)
    h.check('U.sel==9')
    h.press('x o')
    h.page('title')
    h.press('d x')
    h.page('help')
    h.press('o o')
    h.page('desktop')
    h.run('G=nil loadProfile() initPersistent()')
    h.check('G.settings.speed==105 and G.settings.touch and G.settings.censor and activeSlot(0)')
    h.glitch_free()

def integrity(h):
    h.check('decode(nil)==nil and decode("DDLP") == nil')
    h.run('''
    local sample={["n"]=-3,a=true,b=false,c={1,2,"A\0Z",{}},q=5.5}
    local raw=encode(sample)
    local t=decode(raw)
    assert(t.n==-3 and t.a and t.b==false and t.c[3]=="A\0Z" and t.q==5.5)
    for i=0,#raw-1 do assert(not decode(raw:sub(1,i))) end
    assert(not decode(raw.."x"))
    assert(not decode(string.format("DDLP%c%c%c",3,5,1)..string.pack("<s4BdB","k",2,0/0,0)))
    storage["profile.bak"]=storage.profile
    for _,change in ipairs({
        function(g) g.settings.music="loud" end,
        function(g) g.flags=1 end,
        function(g) g.slots[2]=true end,
        function(g) g.seen.ch0_main=0 end,
        function(g) g.p.clear=false end,
        function(g) g.wall=20000 end,
        function(g) g.playlist[1]=99 end
    }) do
        local g=clone(G)
        change(g)
        storage.profile=encode(g)
        loadProfile()
        assert(G.accepted and G.settings.speed==105 and activeSlot(0) and U.toast:find("backup"))
    end
    storage["profile.bak"]=nil
    storage["slot0.bak"]=storage.slot0
    local slot=decode(storage.slot0)
    slot.story.pc=-1
    storage.slot0=encode(slot)
    loadSlot(0)
    assert(S and S.pc>0 and U.toast:find("backup"))
    storage["slot0.bak"]=nil
    assert(not decode("DDLP\3"..string.rep("\5\1\1\0\0\0x",55)))
    storage.slot0="torn"
    local previous=S
    loadSlot(0)
    assert(S==previous and U.toast:find("could not be read"))
    storage.profile="bad"
    loadProfile() initPersistent()
    assert(G and G.p and not G.accepted and G.chars.monika)
    ''')
    rng=random.Random(80)
    for i in range(500):
        h.g.bad=rng.randbytes(80)
        h.check('not decode("DDLP\\3"..bad)')

def desktop(h):
    h.clean()
    h.tap(132,164)
    h.page('sides')
    h.press('x')
    h.check('U.dialog~=nil')
    h.press('o o')
    h.tap(102,209)
    h.page('files')
    h.press('d x d d d d x')
    h.page('reader')
    h.check('U.reader.title=="poemwords.txt" and U.reader.max>100 and G.unlocks.poemword_file_open')
    h.press('R d L')
    h.check('U.offset==1')
    h.press('o o o')
    h.page('desktop')
    h.tap(115,258)
    h.page('gallery')
    h.press('x')
    h.page('art')
    h.press('x r d')
    h.check('U.zoom and U.panx<0 and U.pany<0')
    h.press('sq tri o o o')
    h.page('desktop')
    h.tap(128,304)
    h.page('music')
    h.press('x')
    h.check('U.music and not U.paused')
    h.press('x')
    h.check('U.paused')
    h.press('x r')
    h.check('not U.paused and U.pos==11')
    h.press('sq tri')
    h.check('U.playlist and #G.playlist==1')
    h.press('start')
    h.check('G.loop')
    h.press('start sq')
    h.check('#G.playlist==0 and not G.loop')
    h.press('o')
    h.tap(92,354)
    h.page('mail')
    h.press('x')
    h.check('not U.dialog')
    h.press('o')
    h.run('bootDesktop()')
    h.page('bios')
    h.wait(10)
    h.page('login')
    h.press('x')
    h.page('desktop')
    h.tap(140,452)
    h.check('U.dialog and U.dialog.sel==2')
    h.press('o')
    h.check('not U.exit')
    h.glitch_free()

if __name__=='__main__':
    h=Player()
    if normal:h.check('not drawQA and not qaEvent')
    for test in (basics,integrity,desktop):
        test(h)
        print('PASS',test.__name__,flush=True)
