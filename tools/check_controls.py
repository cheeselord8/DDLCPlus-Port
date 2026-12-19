"""Reach the ending using only tick inputs after startup. No direct VM advancement.

Host time is simulated in 80 ms steps. The renderer runs with the blit targets
disconnected. Random choice seed applies before pressing New Game.
"""
import sys
from collections import Counter
from host import Host

h=Host(qa=False,source='--built' not in sys.argv)
g=h.g
h.lua.execute('''
assert(not qaEvent and not drawQA and U.page=="welcome")
math.randomseed(583)
function blit() end
function rect() end
local image=img
function img(name,...)
    assert(Tex[name],"unpacked image "..name)
    return image(name,...)
end
''')
calls=Counter()
pages=Counter()
# Every action is followed by a released frame for edge-triggered input.
def step(k='',dt=.08,touch=None):
    calls[k if not touch else 'touch']+=1
    h.tick(k,dt,touch=touch)
    if k or touch:h.tick(dt=.025)
    pages[g.U.page]+=1
def press(keys):
    for k in keys.split():step(k)
def tap(x,y):step(touch=(x,y))
def ispage(p):
    assert g.U.page==p,(g.U.page,p,g.U.sel)
def on(state):
    return g.S and g.S.state==state
def here():
    return (g.U.page,g.S.b if g.S else '',g.S.pc if g.S else None,g.S.state if g.S else '')
def check(cond):assert cond,(here(),g.U.sel)
def play_to(label=None):
    last=None
    nochange=0
    count=Counter()
    for _ in range(65000):
        s=g.S
        p=g.U.page
        if p!='story':
            if label is not None: raise AssertionError((label,here()))
            break
        if s.b==label:break
        where=here()
        nochange=nochange+1 if last==where else 0
        assert nochange<3900,(where,count)
        last=where
        count[s.state]+=1
        if g.U.dialog:step("x")
        elif s.credits:step()
        elif s.state in ('choice','confirm','still','dialog','paper'):step('x')
        elif s.state=='poetry':
            if s.game.turn%4==0:tap(662,132)
            else:step('x')
        elif s.state=='line':
            if s.v.config.allow_skipping==1 and s.v.quick_menu==1 and not g.U.skip:
                tap(313,521)
            elif g.U.skip:step()
            else:step("x")
        elif s.state=='delay':step()
        else:raise AssertionError(here())
    else:raise AssertionError((label,here(),count))
    print("Reached",here(),"act",int(g.G.p.playthrough),dict(count),flush=True)

step()
press('x x')
ispage('title')
press('d d x')
ispage('settings')
press('d d d d x R x o o')
check(g.G.settings.skip and g.G.settings.afterChoice)
ispage('title')
press('u u x x R x start')
check(on('line'))
press('tri tri select start d d x x')
check(on('line') and g.G.slots[0] and g.G.slots[1] and g.G.slots[37])
play_to()
ispage('title')
check(g.G.p.playthrough==1)
press('d x x')
check(g.U.dialog and g.G.unlocks.sayori_load_fail)
press('o o u x')
play_to('ch30_waitloop')
check(g.G.p.playthrough==3)
press('start u x l x')
ispage('desktop')
tap(107,207)
ispage('files')
press('x')
check(g.U.path=='characters/' and g.G.chars.monika)
press('sq')
check(g.U.dialog and 'monika.chr' in g.U.dialog.message)
press('l x o o')
ispage('desktop')
press('start')
play_to()
ispage('title')
check(g.G.p.playthrough==4)
press('x')
play_to('postcredits_loop')
check(on('still') and g.G.unlocks.game_complete and g.G.unlocks.final_message)
press('select R o x x')
ispage('desktop')
assert not any('NO AUDIO' in line or ' ERROR' in line for line in g.logs.values())
print('PASS normal four-act controls through final message, return to desktop')
print('Host actions',dict(calls),'screens',dict(pages))

