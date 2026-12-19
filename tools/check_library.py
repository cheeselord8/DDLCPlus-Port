"""Check the Pictures reader and playback controls through the regular player loop."""
import sys
from regress import Player
assert '--normal' in sys.argv
h=Player()
g=h.g
show='--shots' in sys.argv
def shot(tag):
    if show: h.tick(shot=tag)
def check_text(s,font='ui'):
    assert s and s.strip()
    size='local' if g.needsExtraGlyphs(s,font) else font
    missed=set(c for c in s if c not in '\n\r\t' and not g.Fonts[size][2][c])
    assert not missed,(size,missed,s[:24])

h.new()
h.wait(3)
h.press('tri tri')
h.page('story')
h.run('desktop(4)')
h.press('x r r')
h.page('gallery')
h.check('U.sel==3 and not available(Gallery[3][4])')
h.press('select')
h.tap(775,446)
h.check('U.page=="gallery" and not U.reader')
h.press("x")
h.check('U.dialog~=nil')
h.press("o")
h.run('for i,a in ipairs(Gallery) do G.unlocks[a[4]]=true end')
ids=[i for i in range(1,len(g.Gallery)+1) if g.Gallery[i][2]=='Poems']
assert len(ids)==25
# Text IDs in original localization order, including both letters and AX poems.
body=[162,158,192,194,152,156,182,170,198,165,154,184,168,188,175,176,178,174,180,207,208,209,210,211,212]
for n in range(1,len(g.Languages)+1):
    lang=g.Languages[n][1]
    g.setLanguage(n)
    seen=set()
    for i,ident in zip(ids,body):
        g.U.sel=i
        h.tick()
        if n in [1,8,9] and i==4: shot('library-'+lang)
        from_art=i%2==1
        if from_art:
            h.press('x x select')
        else:
            h.tap(814,454)
        h.page('reader')
        r=g.U.reader
        h.check('U.reader.transcript and U.reader.sel=='+str(i))
        assert r.body==g.persistentText(ident),(n,i,ident)
        check_text(r.title,'head')
        check_text(r.body)
        assert ''.join(''.join(row.split()) for row in r.lines.values())==''.join(r.body.split()),(n,i)
        assert g.G.viewed[i]
        if n in [1,8,9,10] and i in (4,49,111):
            shot('read-'+lang+'-'+str(i))
        seen.add(r.body)
        if r.max:
            h.tap(414,381)
            assert g.U.offset>0
            h.tap(420,151)
            assert g.U.offset==0
        pages=1
        while g.U.offset<r.max:
            before=g.U.offset
            h.press('x')
            assert before<g.U.offset<=before+r.count
            pages+=1
            assert pages<50
        h.press('x')
        if from_art:
            h.check('U.page=="art" and U.zoom')
            h.press('o')
        h.check('U.page=="gallery" and U.sel=='+str(i))
    assert len(seen)==25
    print(lang,'25 gallery readers, correct text, fonts, paging and return')
    for ending,expected in [(0,208),(1,207)]:
        g.G.p.clearall=ending
        g.beginStory('postcredits_loop',False)
        g.pump()
        h.tick(dt=3.0)
        h.check('S.state=="still"')
        if n==1 and ending==0: shot('read-ending-prompt')
        if ending: h.tap(71,517)
        else:h.press('select')
        h.page('reader')
        assert g.U.reader.body==g.persistentText(expected)
        h.press('R select')
        h.check('U.page=="story" and S.state=="still" and not S.pausedAt')
        h.press('x x')
        h.page('desktop')
    h.tap(119,259)
    h.page('gallery')
h.glitch_free()
print('PASS locked content, 300 texts and both ending messages in 12 languages')
h.clean()
h.run('unlock("bgm_okayeveryone") desktop(5)')
h.press('x d sq tri R')
h.check('U.music and #G.playlist==1 and U.musicList and U.music==G.playlist[1]')
h.press('o r')
h.check('U.page=="music" and U.playlist')
h.press('tri o')
h.check('U.notices[5]==0')
h.run('unlock("act_2") unlock("candy_heartz_first") unlock("candy_heartz") U.notices=nil')
h.tick()
h.check('U.notices[5]>=1')
h.press('r')
h.check('U.page=="music" and U.playlist')
h.press('o')
h.check('U.notices[5]>=1')
h.press('r tri d x o')
h.check('U.notices[5]==0 and not U.musicList')
h.run('unlock("bgm_istillloveyou") U.notices=nil')
h.tick()
h.check('U.notices[5]>=1')
h.press('r o')
h.check('U.notices[5]==0')
h.glitch_free()
print('PASS initial playlist transport and library notices via both mini player routes')
# Exercise the packaged UI using an in-memory collection. The separate campaign
# check acquires every unlock through the normal story and desktop mechanics.
h.clean()
g.setLanguage(1)
h.run('''
for _,id in ipairs(Counted) do G.unlocks[id]=true end
for _,v in ipairs(Gallery) do G.unlocks[v[4]]=true end
for _,v in ipairs(Mail) do G.unlocks[v[4]]=true end
unlockedExtras()
local draw=img
local covers=cover
function img(name,...)
    assert(Tex[name],name)
    return draw(name,...)
end
function cover(name,...)
    assert(Tex[name],name)
    return covers(name,...)
end
''')
def verify_bitmap(name):
    t=g.Tex[name]
    assert t,name
    pixels=h.bitmap(t[1],t[2])
    assert pixels.width>0 and pixels.height>0 and pixels.getbbox(),name
h.tap(120,158)
h.page("sides")
for i in range(1,len(g.Sides)+1):
    assert g.U.sel==i and g.sideOpen(i,1)
    h.press("d")
h.press("o")
h.tap(108,255)
h.page("gallery")
for i in range(1,len(g.Gallery)+1):
    assert g.U.sel==i
    verify_bitmap("th/"+str(i))
    verify_bitmap(g.Gallery[i][3])
    h.press('x x r d')
    h.page('art')
    h.check("U.zoom and U.panx<0 and U.pany<0")
    h.press("R")
    assert g.U.sel==i%len(g.Gallery)+1 and not g.U.zoom
    h.press("o")
    h.page("gallery")
h.press('o')
print("PASS",len(g.Sides),"unlocked Side Stories entries,",len(g.Gallery),"thumbnails, images, zoom, pan and navigation")
for i in range(1,len(g.Songs)+1):
    song=g.Songs[i]
    verify_bitmap('jukebox_images/'+song[8])
h.run('G.playlist={} for i=1,#Songs do G.playlist[i]=i end')
h.tap(110,309)
h.press("tri x")
for i in range(1,len(g.Songs)+1):
    h.page('music')
    assert g.U.music==i,(g.U.music,i)
    h.check('not U.paused and U.playlist')
    h.press("R")
assert g.U.music==1
h.press("x o")
h.page("desktop")
print("PASS",len(g.Songs),"cover art and playback requests including variants")
h.tap(110,353)
h.page("mail")
for lang in range(1,len(g.Languages)+1):
    g.setLanguage(lang)
    g.U.sel=1
    for i in range(len(g.Mail),0,-1):
        h.press('x')
        h.page('reader')
        r=g.U.reader
        assert r.body==g.loc(g.Mail[i][3]) and g.G.mail[i]
        check_text(r.title,'head')
        check_text(r.body)
        while g.U.offset<r.max:
            prev=g.U.offset
            h.press('R')
            assert prev<g.U.offset<=r.max
        h.press('o d')
        h.page("mail")
h.check('G.unlocks.email3_read')
h.glitch_free()
print('PASS',len(g.Mail)*len(g.Languages),'translated mail views, paging, read markers and unlock')
