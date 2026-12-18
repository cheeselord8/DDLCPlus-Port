-- This source is omitted completely from production packages.
local qaList={"Return without changes","Club members","Poetry game","Poem sharing","Branching choice","Read a poem","Special poem","Act 2 poetry","Act 3 poetry","Monika desktop event","Final message","Unlock Plus extras","Reset QA profile","Act 2 choices","Act 4","Credits","Side Story unlock"}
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
    U.aid=i~=1
    if i==1 then page(U.qaFrom,1)
    elseif i==2 then prepare("ch0_main",129)
    elseif i==3 or i==8 or i==9 then
        prepare("poem",0,i==8 and 2 or i==9 and 3 or 0)
        S.v.chapter=i==8 and 2 or 0
        S.stack={{"start",i==3 and 50 or i==8 and 94 or 114,{}}}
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
        G=fresh() initPersistent() G.accepted=true U.aid=false volume() persist() startDDLC()
    elseif i==15 then prepare("ch40_main",0,4)
    elseif i==16 then prepare("credits",0,4)
    elseif i==17 then
        prepare("sayori_exclusive_1",0)
        for ii,op in ipairs(Script[S.b]) do if op[1]==31 and op[2]=="sayori_exclusive1" then S.pc=ii break end end
    end
    if S then pump() end
end
function qaEvent(k)
    if U.page~="qa" then
        if k.select and (U.page=="title" or U.page=="desktop" or U.page=="pause") then
            U.qaFrom=U.page page("qa") return true
        end
        return false
    end
    move(k,#qaList,1,true)
    if k.back then page(U.qaFrom) elseif k.ok then runQA(U.sel) end
    return true
end
function drawQA()
    if U.page=="qa" then
        osWindow("QA checkpoints","QA profile only","X  Run fixture     Select opens this list on title, desktop or pause")
        local off=scrollStart(#qaList,10)
        for i=1,10 do local n=i+off osRow(n,qaList[n],tostring(n),34,78+(i-1)*41,880,41,n==U.sel) end
    else
        local text=U.aid and "QA  •  CHECKPOINT" or "QA  •  MANUAL"
        box(801,1,159,23,NAVY,214) label(text,880,4,"ui",14,WHITE,"center")
    end
end
