"""Exercise scripted scenic transitions with the host renderer, without bridge inputs."""
from host import Host
import sys
h=Host(qa=False,source='--built' not in sys.argv)
run=h.lua.execute
g=h.g
run('''
math.randomseed(9)
G.settings.speed=105 G.p.playername="Reader"
function inspectStart(b,pc,act,side)
    G.p.playthrough=act or 0
    beginStory(b,side)
    S.pc=pc+1 S.v.quick_menu=1
    S.v.s_name="Sayori" S.v.m_name="Monika" S.v.n_name="Natsuki" S.v.y_name="Yuri"
    pump()
end
local hits=0
local oldImg=img
function img(name,...)
    assert(Tex[name],"unpacked image "..name)
    hits=hits+1
    return oldImg(name,...)
end
function hitCount() return hits end
''')
def scene(b,pc,act=0,side=False):
    g.inspectStart(b,pc,act,side)
def show(key,delta=.7):
    h.tick(dt=delta,shot='check-'+key)
def line():
    assert g.S.state=='line'
    g.advance()
    h.tick(dt=.65)
scene('sayori_exclusive_1',87)
show('close')
assert g.S.pc==92
scene('nm4',223,0,True)
show('respect-initial',2.2)
line()
line()
show('respect-a')
assert run('return layerAlpha(findLayer("nm_m6"))==0 and layerAlpha(findLayer("nm_m7"))==255')
line()
show('respect-b')
for i in range(10):line()
show('respect-c')
scene('ch5_main',213)
show('interruption',1.25)
assert g.G.flags['traceback.txt'] and g.S.state=='delay'
scene('ch23_m_end',0,2)
show('letter',1.21)
scene('ch23_n_end',31,2)
assert g.S.state=='delay' and g.S.duration==2.5
h.tick(dt=2.6)
assert g.S.state=='delay' and g.S.duration==1
show('warning',.65)
assert g.findLayer('splash_warning').content==g.persistentText(432) and h.calls==len(g.persistentText(432).replace(' ',''))
scene('ch30_postpoem',10,3)
show('room',1.3)
scene('ch30_endb',0,3)
show('scramble',.38)
scene('ch22_end',204,2)
show('overlay',1.1)
scene('ch21_end',188,2)
run('S.bg="bg club_day" showLayer("natsuki","1g","i22","",2,"","master") showLayer("yuri","1a","i21","",2,"","master")')
for n in range(1,10):
    assert g.S.state=='choice'
    g.advance(1)
    h.tick(dt=.32)
    assert g.S.v.menu_clicked==n or n==9 and g.S.v.menu_clicked==8
    if n in [1,5,8,9]:show('choice%d'%n)
for n,expected in [(1,'1a'),(199,'1a'),(200,'1b'),(260,'1c'),(460,'2a'),(660,'2b'),(720,'2c'),(920,'3a'),(1120,'3b'),(1180,'3c'),(1380,'3a'),(1439,'3a')]:
    assert g.weekendTexture(n).endswith(expected)
run('''
local names={"mask_2","mask_3","mask_test","mask_test2","mask_test3","mask_test4","vignette","veins","paper_glitch","glitch_color","noise","yuri_eyes_lc","yuri_eyes","noface1","noface2","n_blackeyes","n_eye","n_rects_mouth","n_moving_mouth","natsuki_ghost_blood","n_rects_ghost1","n_rects_ghost2","n_rects_ghost3","n_rects_ghost4","n_rects_ghost5","n_cg1b","blood","m_rectstatic","m_rectstatic2","m_rectstatic3","monika_body_glitch2","splash_glitch2","sf_splash_glitch","splash_glitch_n","splash_glitch_m","splash_glitch_y","s_kill","s_kill_bg","s_kill2_zoom","s_kill_bg2_zoom"}
for _,reduced in ipairs({true,false}) do
    G.settings.censor=reduced
    for _,name in ipairs(names) do for _,t in ipairs({.13,.37,4.85,26}) do sceneImage(name,220,t,"") end end
    for _,a in ipairs({{"yuri","oneeye"},{"yuri","stab_6"},{"yuri","glitch"},{"yuri","dragon"},{"sayori","end-glitch"},{"sayori","glitch"},{"monika","g2"},{"natsuki","ghost1"},{"stab_censor","stab_censor_6"}}) do
        actor({name=a[1],variant=a[2],tr="i11",since=T-.3})
    end
end
''')
# Check the actual paper behind each text, including both uses of the stained PNG.
run('''
local drawImage=img
function img(name,x,y,w,h,...)
    if S and S.state=="paper" and x==166 and y==2 and w==628 and h==540 then paperDraw=name end
    return drawImage(name,x,y,w,h,...)
end
''')
def verify_sheet(expected):
    g.paperDraw=None
    h.tick(dt=.65)
    assert g.S.state=='paper' and g.paperDraw==expected,(g.S.paper,g.S.paperBg,g.paperDraw,expected)
    tex=g.Tex[expected]
    assert h.bitmap(tex[1],tex[2]).getchannel('A').getextrema()==(255,255)
    assert tex[5]==tex[6]==0 and tex[3]==tex[7] and tex[4]==tex[8]
for label,pc,act,paper,sheet in [
    ('ch22_y_end',4,2,'poem_y22','bg/poem_y1'),
    ('ch23_y_end',2,2,'poem_y23','bg/poem_y2'),
    ('sm4',54,4,'poem_pm1','bg/poem_pm1'),
    ('sm4',106,4,'poem_ps3','bg/poem_pm1'),
]:
    scene(label,pc-1,act,label=='sm4')
    assert g.S.paper==paper
    verify_sheet(sheet)
    if label=='sm4':
        g.S.bg="bg club_day"
        show('trust-'+paper)
for malformed in [None,False,23,'bad','bg/poem_unknown.png','bg/poem-glitch2','bg/poem_pm1.png.bak']:
    g.S.paperBg=malformed
    verify_sheet('bg/poem')
g.S.paperBg='bg/poem_pm1.PNG'
verify_sheet('bg/poem_pm1')
run('Tex["bg/poem_pm1"]=nil')
verify_sheet('bg/poem')
run('''
Tex["bg/poem"]=nil
local fill=rect
function rect(x,y,w,h,c,a)
    if x==166 and y==2 and w==628 and h==540 then blankSheet=(c==0xfffcf8 and a==255) end
    fill(x,y,w,h,c,a)
end
''')
h.tick()
assert g.blankSheet
print('PASS Trust and Act 2 script paper, opacity and missing/malformed paper fallbacks')
print('PASS stage draws',g.hitCount())
