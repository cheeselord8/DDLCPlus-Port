"""Play a continuous profile through the actual story VM, including multiple
resets. No fixture or unlock writes. Narrative waits and audio clocks are
advanced on the host. This file never opens a connection to a handheld.
"""
from regress import Player
from pathlib import Path
import json
import sys, time

assert '--normal' in sys.argv, 'Use --normal to exclude QA code'
h=Player()
h.run('''
assert(not drawQA and not qaEvent)
local write=writefile
profileChecks=0
function writefile(k,d,keep)
    if not write(k,d,keep) then return false end
    if k=="profile" then
        local live=G
        loadProfile()
        assert(G.accepted==live.accepted and G.cycle==live.cycle and G.p.playthrough==live.p.playthrough and
            G.p.autoload==live.p.autoload and G.p.playername==live.p.playername, "Invalid profile")
        G=live
        profileChecks=profileChecks+1
    end
    return true
end
local row=osRow
nav={}
function osRow(id,caption,note,x,y,w,height,on)
    nav[caption:match("^%s*(.-)%s*$")]={x+30,y+height/2}
    row(id,caption,note,x,y,w,height,on)
end
local storyCounts={}
local lines,picks,choices,turns,unlockSeen=0,0,0,0,{}
function stage(goal,target,festival,round)
    local function step()
        pump()
        if U.page~="story" or not S then return U.page end
        if not S.state then return end
        local b=S.b
        if b==goal then return b end
        if goal=="topics" and b=="ch30_waitloop" and G.p.topicsplayed>=round then return b end
        T=T+.1
        if S.state=="delay" then T=T+S.duration end
        if S.state=="still" then T=T+9 end
        storyCounts[b]=(storyCounts[b] or 0)+1
        if S.state=="line" then lines=lines+1 end
        if S.state=="poetry" then
            local day=S.v.chapter+1
            local who=tonumber(target:sub(day,day)) or 1
            local g=S.game
            local best,index=-1,1
            for i=1,10 do
                local w=Words[g.list[(g.turn-1)*10+i]]
                local score=w[who+1]
                if w[1]=="doki-doki" or w[1]=="horror" or w[1]=="kawaii" then
                    if round>1 and not G.unlocks["poem_word_"..w[1]:gsub("-","")] then score=5 end
                end
                if score>best then index=i best=score end
            end
            if g.glitch and not G.unlocks.poem_glitch then index=g.glitch end
            if g.turn==1 then turns=turns+1 end
            if turns==1 and g.turn==1 and not G.unlocks.poetry_slam then
                T=T+123
                storyInput({},0)
                assert(G.unlocks.poetry_slam)
            end
            picks=picks+1
            pickWord(index)
        elseif S.state=="choice" then
            choices=choices+1
            local pick=1
            if b=="ch1_end" then pick=3
            elseif b=="ch2_end" then pick=2
            elseif b=="ch3_end" then pick=4
            elseif b=="ch3_end_sayori" then pick=3
            elseif b=="ch3_end_monika" then pick=festival
            elseif b=="ch23_end" and S.rigged then pick=round%2==1 and 1 or 3
            elseif b=="ch4_end" then pick=round==2 and 2 or 1
            elseif b=="poemresponse_start2" then
                local names={"Sayori","Natsuki","Yuri"}
                local want=names[tonumber(target:sub(1,1))]
                for i,c in ipairs(S.choices) do if c[1]==want then pick=i break end end
            end
            advance(math.min(pick,#S.choices))
        else advance(1) end
    end
    for i=1,18000 do
        local done=step()
        if done then
            local n=0 for _ in pairs(storyCounts) do n=n+1 end
            return done,T,lines,picks,choices,turns,n
        end
    end
    error("Stuck at "..S.b.." "..S.pc)
end
function unearned()
    local missing={}
    for _,k in ipairs(Counted) do if not G.unlocks[k] then missing[#missing+1]=k end end
    return table.concat(missing," ")
end
''')
h.check('not qaEvent and not drawQA')
start=time.monotonic()
counts=None
def report(where):
    remaining=h.ev('unearned()').split()
    print(f'{where:32s} act {h.g.G.p.playthrough}    {122-len(remaining):3d}/122   {h.ev("completion()")}%   {time.monotonic()-start:.1f}s',flush=True)

def through(goal,who='111',festival=1,cycle=1):
    global counts
    done,h.t,*counts=h.g.stage(goal,who,festival,cycle)
    assert done==goal or (goal=='topics' and done=='ch30_waitloop'),(goal,done,h.ev('G.p.playthrough'),[x for x in h.g.logs.values()][-6:])
    h.tick()

def tapmenu(row):
    h.run('nav={}')
    h.tick()
    for i in range(50):
        p=h.g.nav[row] or h.g.nav['[ + ]    '+row]
        if p:
            h.tap(int(p[1]),int(p[2]))
            return
        h.run('nav={}')
        h.press('d')
    raise AssertionError((h.g.U.page,h.g.U.path,row,list(h.g.nav)))

def files():
    h.page('desktop')
    h.tap(100,211)
    h.page('files')
    h.check('U.path==""')

def delete_monika():
    files()
    tapmenu('characters')
    h.check('U.path=="characters/" and U.sel==1 and G.chars.monika')
    h.press('sq')
    h.check('U.dialog and U.dialog.no and U.dialog.message:find("monika.chr")')
    h.press('l x')
    h.check('not G.chars.monika')
    h.press('o o')
    h.page('desktop')

def reset():
    old=h.g.G.cycle
    pct=h.ev('completion()')
    files()
    tapmenu('reset.sh')
    h.check('U.dialog and U.dialog.no')
    h.press('l x')
    h.page('restore')
    h.press('x')
    h.page('splash')
    h.press('x')
    h.page('title')
    assert h.ev('completion()')==pct and h.g.G.cycle==old+1
    h.check('G.chars.monika and G.p.playthrough==0 and not activeSlot(1)')

def start_act_one():
    h.page('title')
    h.press('x')
    h.page('name')
    h.press('x R x start')
    h.page('story')
    h.check('S.b=="ch0_main" and S.state=="line" and not G.allowM')
    h.press('start d d x x')
    h.check('activeSlot(1)')

def recover():
    h.run('loadSlot(1)')
    if h.g.U.dialog:h.press('x')
    h.page('story')
    h.check('S.b=="ch0_main" and S.state=="line"')

def end_act_one(choices,weekend,number):
    through('title',choices,weekend,number)
    h.check('G.p.playthrough==1 and not G.chars.sayori and G.flags["hxppy thxughts.png"] and G.flags["traceback.txt"]')
    h.press('d x x')
    h.check('U.dialog and G.unlocks.sayori_load_fail')
    h.press('o o u')
    h.page('title')
    h.check('U.sel==1')

def middle(choices,number):
    h.press('x')
    h.check('S.b=="ch10_main" and G.p.playthrough==1 and not activeSlot(1)')
    through('ch21_main',choices,1,number)
    h.check('G.flags["CAN YOU HEAR ME.txt"] and G.p.playthrough==2')
    if number==1:
        # Re-enter the game through the real desktop until the ordinary 1/64 roll succeeds.
        h.press('start d d x d r x')
        h.check('activeSlot(5) and S.state=="line"')
        h.press('start u x l x')
        h.page('desktop')
        for i in range(768):
            h.press('start x')
            h.page('title')
            if h.g.G.unlocks.special_ghost:break
            h.press('o')
        h.check('G.unlocks.special_ghost')
        h.press('d x d r x')
        h.check('S and S.b=="ch21_main"')
    through('ch22_main',choices,1,number)
    h.check('G.flags[string.rep("i",48)..".txt"]')
    through('yuri_kill_2',choices,1,number)
    h.check('G.flags["have a nice weekend!"] and not G.flags["CAN YOU HEAR ME.txt"] and not G.flags["hxppy thxughts.png"]')
    through('ch30_waitloop',choices,1,number)
    h.check('G.p.playthrough==3 and G.p.autoload=="ch30_autoload" and not G.flags["have a nice weekend!"]')

def finish(good):
    h.press('start u x l x')
    h.page('desktop')
    h.check('G.chars.monika and not G.chars.sayori and not G.chars.natsuki and not G.chars.yuri and G.allowM')
    delete_monika()
    h.press('start')
    h.page('story')
    through('title')
    h.check('G.p.playthrough==4 and not G.chars.monika and G.chars.yuri and G.chars.sayori and G.chars.natsuki')
    h.press('x')
    through('postcredits_loop')
    h.check('S.state=="still" and G.unlocks.game_complete')
    assert bool(h.g.G.p.clearall)==good, [h.g.G.p.clear[i] for i in range(1,11)]
    h.check('G.unlocks.dan_message' if good else 'G.unlocks.final_message')
    h.press('x')
    h.check('S.state=="dialog" and S.message:find("reset.sh")')
    h.press('x')
    h.page('desktop')

def stories():
    for i,s in enumerate(['sm','sy','nm','sn','ym','ny','epilogue'],1):
        for part in range(1,2 if i==7 else 3):
            h.page('desktop')
            h.tap(100,166)
            h.page('sides')
            for _ in range(i-1):h.press('d')
            if part==2:h.press('r')
            h.press('x')
            h.page('story')
            assert h.g.S.side.startswith(s)
            through('desktop')
            h.check('G.unlocks.'+s+('_part2' if part==1 and i<7 else '_cg' if i==7 else '_exclusive'))
    report('All Side Story entries')

def desktop_extras():
    h.page('desktop')
    files()
    tapmenu('game')
    tapmenu('poemwords.txt')
    h.check('G.unlocks.poemword_file_open and U.page=="reader"')
    h.press('o o')
    for folder in ('internal','2','2','1'):tapmenu(folder)
    tapmenu('project plan.txt')
    h.check('U.dialog and U.dialog.message:find("later")')
    h.press('o')
    h.run('savedTime=walltime function walltime() return "2026-12-18  14:40",14,40,0 end')
    tapmenu('project plan.txt')
    h.check('G.unlocks.project_plan_open and U.page=="reader"')
    h.run('walltime=savedTime')
    h.press('o o o o o o')
    h.page('desktop')
    for _ in range(50):
        h.tap(400,200)
        h.tick(touch=(700,385),drag=True)
        h.tick()
    h.check('G.unlocks.draw_boxes')
    h.tap(108,255)
    h.page('gallery')
    h.press('x sq o o')
    h.page('desktop')
    h.tap(100,354)
    h.page('mail')
    tapmenu('•   Character discrepancy')
    h.page('reader')
    h.check('G.unlocks.email3_read and G.mail[3]')
    h.press('o o')
    h.tap(100,304)
    h.page('music')
    for i in range(30):
        if h.g.U.music==25:break
        h.press('R')
    h.check('U.music==25')
    h.run('savedAudio=audioState function audioState() return 176,false end')
    h.tick(dt=1)
    h.check('G.unlocks.candy_heartz_first')
    for i in range(30):
        if h.g.U.music==26:break
        h.press('R')
    h.check('U.music==26')
    h.run('function audioState() return 67,false end')
    h.tick(dt=1)
    h.check('G.unlocks.candy_heartz')
    h.run('audioState=savedAudio')
    h.run('for i=1,13020 do T=T+.1 musicTick() end')
    h.t=h.g.T
    h.check('G.unlocks.mixtape')
    h.press('o')
    report('Mail and both Candy Hearts tracks')

h.tick()
h.press('x x o')
h.page('desktop')
delete_monika()
h.press('start x x x start')
through('desktop')
h.check('G.unlocks.ch0_kill_scene')
h.press('start')
h.page('early')
h.press('x')
report('Early deletion')
reset()
start_act_one()
for who,week in [('111',1),('222',1),('333',2),('133',2)]:
    through('ch5_main',who,week,1)
    report('Saved route '+who)
    recover()
end_act_one('123',2,1)
report('Act 1 and failed load')
middle('222',1)
report('Act 2 and first visit')
h.press('R')
h.check('G.unlocks.skip_monika and S.b=="ch30_noskip" and #S.layers>0 and G.p.tried_skip==1')
through('topics','111',1,15)
h.check('G.unlocks.monika_topics_15')
finish(True)
report('Ten scenes and good ending')
stories()
desktop_extras()
for n in range(2,7):
    reset()
    start_act_one()
    end_act_one(('222','333','111','231','122')[n-2],n%2+1,n)
    middle('333' if n%2==0 else '222',n)
    finish(False)
    report('Normal ending '+str(n))
    if not h.ev('unearned()'):break
print('Remaining',h.ev('unearned()'))
print('Lines, word picks, choices, poems and labels',*counts)
h.check('completion()==100 and G.unlocks.email_9')
h.run('G=nil loadProfile() initPersistent() unlockedExtras()')
h.check('completion()==100 and G.unlocks.email_9')
h.tap(100,164)
h.page('sides')
tapmenu('Test VM')
h.page('vm')
h.wait(14)
h.check('U.complete and G.unlocks.testvm_open and #U.output>=600')
h.press('o o')
h.page('desktop')
h.press('start')
if h.g.U.page=='story':
    h.press('start u x o')
    h.check('G.unlocks.dont_quit')
    h.press('x l x')
h.run('for i,row in ipairs(Gallery) do assert(available(row[4]),row[4]) end')
report('100% after profile reload and Test VM')
meta=json.loads(Path('work/meta.json').read_text(encoding='utf8'))
missing=[x['Name'] for x in meta['UnlockInfo'] if not h.g.G.unlocks[x['Name']]]
print('Remaining non-collection events',missing)
assert not missing
h.glitch_free()
print("Verified profile writes",h.g.profileChecks)
