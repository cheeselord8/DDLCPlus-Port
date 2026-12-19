-- This source is omitted completely from production packages.
local qaList={
    "Return without changes","Club members","Poetry game","Poem sharing","Branching choice",
    "Read a poem","Special poem","Act 2 poetry","Act 3 poetry","Monika desktop event",
    "Final message","Unlock Plus extras","Reset QA profile","Act 2 choices","Act 4",
    "Credits","Side Story unlock","End of Trust, part 1","Long poem","Special poem timer",
    "End of Act 1","Rigged menu","Weekend","Monika conversation","End of Equals",
    "Virtual desktop files","Corrupt poem word","Act 3 transition","Clear all ending","Early deletion",
    "Scene close-up","Respect expressions","Act 1 virtual image","Act 2 first file","Act 2 second file",
    "Scripted traceback","Recording mode check","Rare title screen","Layered scene","Poetry from first word",
    "Timed poem at word 19","Desktop boxes at 48","Music variants, Act 2",
    "Timed file 1","Timed file 2","Timed file 3","Timed file 4","Timed file 5","Timed file 6","Timed file 7"
}
local originalClock=walltime
local appointments={}
for _,f in ipairs(Files) do
    if f[3]~=0 or f[4]~=0 then appointments[#appointments+1]=f end
end
assert(#appointments==7)
function walltime()
    if U and U.clockCase and U.page=="files" then
        local f=appointments[U.clockCase]
        local stamp,_,_,seconds=originalClock()
        return stamp,(f[3]+12)%24,(f[4]+(U.clockEarly and 1 or 0))%60,seconds
    end
    return originalClock()
end
local function testTime(n)
    U.clockCase=n U.clockEarly=false
    U.path=appointments[n][1]:match("^(.*[/])")
    page("files")
    log("QA FILE "..n.." "..appointments[n][1])
end
local function prepare(b,pc,act)
    G.p.playername="Player" G.p.playthrough=act or 0 G.p.autoload=""
    G.p.monika_kill=0
    beginStory(b,false)
    S.pc=pc+1
    S.v.s_name="Sayori" S.v.n_name="Natsuki" S.v.y_name="Yuri" S.v.m_name="Monika"
    S.v.chapter=1 S.v.quick_menu=1
    S.v.poemwinner={"sayori","sayori","sayori"}
    S.v.s_poemappeal={1,0,0} S.v.s_appeal=1
    S.bg="bg club_day" sound("t3",0)
end
local function runQA(i)
    log("QA fixture "..i.." "..qaList[i])
    U.aid=i~=1 U.clockCase=nil
    if i==1 then page(U.qaFrom,1)
    elseif i==2 then prepare("ch0_main",129)
    elseif i==3 or i==8 or i==9 or i==40 then
        prepare("poem",0,i==8 and 2 or i==9 and 3 or 0)
        S.v.chapter=i==8 and 2 or 0
        S.stack={{"start",(i==3 or i==40) and 50 or 94,{}}}
        if i==9 then S.stack={{"ch30_main2",63,{}}} G.chars={monika=true} G.allowM=true end
        if i==8 then G.chars={monika=true,natsuki=true,yuri=true} end
    elseif i==4 then prepare("poemresponse_start",0) S.stack={{"start",53,{}}}
    elseif i==5 or i==14 then prepare(i==5 and "ch1_end" or "ch21_end",i==5 and 169 or 188,i==5 and 0 or 2)
        showLayer("natsuki","1g","i22","",2,"","master")
        showLayer("yuri","1a","i21","",2,"","master")
    elseif i==6 then prepare("ch1_y_end",0) showLayer("yuri","1a","i11","",2,"","master")
    elseif i==7 then prepare("poem_special_2",0,2)
    elseif i==10 then prepare("ch30_postpoem",0,3) G.p.autoload="ch30_autoload" G.chars={monika=true} G.allowM=true
    elseif i==11 then prepare("postcredits_loop",0,4)
    elseif i==12 then
        for _,id in ipairs(Counted) do G.unlocks[id]=true end
        for _,item in ipairs(Gallery) do G.unlocks[item[4]]=true end
        for i=1,9 do G.unlocks["email_"..i]=true end
        unlockedExtras() desktop(2)
    elseif i==13 then
        G=fresh() setLanguage(1) initPersistent() G.accepted=true U.aid=false volume() persist() startDDLC()
    elseif i==15 then prepare("ch40_main",0,4) G.chars={sayori=true,yuri=true,natsuki=true}
    elseif i==16 then prepare("credits",0,4)
    elseif i==17 then
        prepare("sayori_exclusive_1",0)
        for ii,op in ipairs(Script[S.b]) do if op[1]==31 and op[2]=="sayori_exclusive1" then S.pc=ii break end end
    elseif i==18 then
        beginStory("sm2",true) S.pc=351 S.bg="bg club_day" S.side="sm1"
        showLayer("monika","1p","i11","",2,"","master")
    elseif i==19 then
        prepare("ch2_s_end",0) showLayer("sayori","1b","i11","",2,"","master")
    elseif i==20 then
        prepare("poem_special_5",0,2)
    elseif i==21 then
        prepare("ch5_main",284,1) G.chars.sayori=nil G.allowM=false G.p.deleted_saves=0
        S.bg="black" S.v.chapter=5 S.stack={{"start",69,{}}}
    elseif i==22 then
        prepare("ch23_end",145,2)
        showLayer("natsuki","1g","i31","",2,"","master")
        showLayer("monika","4b","i32","",2,"","master")
        showLayer("yuri","1a","i33","",2,"","master")
    elseif i==23 then
        prepare("yuri_kill_2",0,2)
        G.p.yuri_kill=1429 G.flags["have a nice weekend!"]=true
    elseif i==24 then
        prepare("ch30_postpoem",10,3) G.p.tried_skip=0
        G.chars={monika=true} G.allowM=true G.p.autoload="ch30_autoload"
        S.v.config.allow_skipping=1 S.v.style.say_dialogue="default_monika"
        pump() S.pc=59
    elseif i==25 then
        beginStory("epilogue",true) S.pc=373
    elseif i==26 then
        S=nil G.p.playthrough=2 G.p.autoload=""
        G.flags["hxppy thxughts.png"]=true G.flags["traceback.txt"]=true
        G.flags["CAN YOU HEAR ME.txt"]=true desktop(3)
    elseif i==27 then
        prepare("poem",0,2) S.v.chapter=2 S.stack={{"start",94,{}}}
        pump()
        if S.game then S.game.glitch=1 S.game.noise=glitch(80) end
    elseif i==28 then prepare("ch30_end_2",54,3)
    elseif i==29 then
        prepare("ch40_main",543,4) G.p.clearall=1 G.p.clear={1,1,1,1,1,1,1,1,1,1}
        S.bg="black" S.stack={{"start",119,{}}}
    elseif i==30 then
        S=nil G.p.autoload="" G.p.playthrough=0 G.p.playername=""
        G.chars={sayori=true,yuri=true,natsuki=true,monika=true}
        G.allowM=true G.allowS=false desktop(3)
    elseif i==31 then prepare("sayori_exclusive_1",87)
    elseif i==32 then beginStory("nm4",true) S.pc=224
    elseif i==33 then G.flags["hxppy thxughts.png"]=nil prepare("start",65)
    elseif i==34 then G.flags["CAN YOU HEAR ME.txt"]=nil prepare("start",81,2)
    elseif i==35 then prepare("start",87,2)
    elseif i==36 then G.flags["traceback.txt"]=nil prepare("ch5_main",213,1)
    elseif i==37 then
        prepare("ch30_postpoem",10,3) G.p.tried_skip=0
        G.chars={monika=true} G.allowM=true G.p.autoload="ch30_autoload"
        S.v.config.allow_skipping=1 S.v.style.say_dialogue="default_monika"
        pump() S.pc=51
    elseif i==38 then
        G.p.playthrough=2 G.p.autoload="" startDDLC()
        U.start=T U.ghost=true U.page="splash" G.p.seen_ghost_menu=1
        unlock("special_ghost") sound("ghostmenu",0)
    elseif i==39 then prepare("ch22_end",204,2)
    elseif i==41 then
        prepare("poem",0,0) S.v.chapter=0 S.stack={{"start",50,{}}}
        G.unlocks.speed_poetry=nil
        pump() assert(S.state=="dialog") advance(1)
        assert(S.state=="poetry")
        for n=1,18 do pickWord(1) end
    elseif i==42 then
        G.boxes=48 G.unlocks.draw_boxes=nil desktop(1)
    elseif i==43 then
        G.unlocks.act_2=true G.unlocks.candy_heartz_first=nil G.unlocks.candy_heartz=nil
        G.loop=false desktop(5)
    elseif i>=44 and i<=50 then
        desktop(3) testTime(i-43)
    end
    if S then pump() end
end
function qaEvent(k)
    if U.clockCase then
        if U.page=="files" then
            if k.select then U.clockEarly=not U.clockEarly return true end
            if k.l or k.r then testTime((U.clockCase-1+(k.r and 1 or -1))%7+1) return true end
        elseif U.page~="reader" then U.clockCase=nil end
    end
    if U.page~="qa" then
        if k.select and (U.page=="title" or U.page=="desktop" or U.page=="pause") then
            U.qaFrom=U.page page("qa") return true
        end
        return false
    end
    if k.l or k.r then U.sel=(U.sel-1+(k.r and 10 or -10))%#qaList+1 end
    move(k,#qaList,1,true)
    if k.back or k.tap=="back" then page(U.qaFrom) elseif k.ok then runQA(U.sel) end
    return true
end
function drawQA()
    if U.page=="qa" then
        osWindow("QA checkpoints","QA profile only","X  Run fixture     L / R  Page     Select on title, desktop or pause")
        local off=((U.sel-1)//10)*10
        for i=1,10 do local n=i+off osRow(n,qaList[n],tostring(n),34,78+(i-1)*41,880,41,n==U.sel) end
    elseif U.clockCase and U.page=="files" then
        local _,h,m=walltime()
        box(481,1,478,23,NAVY,240)
        label(string.format("QA  •  TIME %d  /  %02d:%02d     Select  +1 min      L / R  Case",U.clockCase,h,m),721,4,"ui",14,WHITE,"center")
    else
        local text=U.aid and "QA  •  CHECKPOINT" or "QA  •  MANUAL"
        box(801,1,159,23,NAVY,214) label(text,880,4,"ui",14,WHITE,"center")
    end
end
