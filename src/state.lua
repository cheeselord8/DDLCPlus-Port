-- Platform services are limited to the media archive, controller and this title's save directory.
local pack,unpack=string.pack,string.unpack
function encode(obj)
    local parts={"DDLP\3"}
    local function add(v,depth)
        assert(depth<32)
        local k=type(v)
        if k=="string" then parts[#parts+1]=pack("<Bs4",1,v)
        elseif k=="number" then parts[#parts+1]=pack("<Bd",2,v)
        elseif k=="boolean" then parts[#parts+1]=v and "\3" or "\4"
        elseif k=="table" then
            parts[#parts+1]="\5"
            for key,child in pairs(v) do add(key,depth+1) add(child,depth+1) end
            parts[#parts+1]="\0"
        else error("Invalid save field "..k) end
    end
    add(obj,0)
    return table.concat(parts)
end
function decode(raw)
    if type(raw)~="string" or raw:sub(1,5)~="DDLP\3" then return nil end
    local i=6
    local function one(depth)
        assert(depth<32)
        local t=raw:byte(i) i=i+1
        if t==0 then return nil
        elseif t==1 then local v v,i=unpack("<s4",raw,i) return v
        elseif t==2 then local v v,i=unpack("<d",raw,i) return math.tointeger(v) or v
        elseif t==3 then return true
        elseif t==4 then return false
        elseif t==5 then
            local a={}
            while true do
                local k=one(depth+1)
                if k==nil then return a end
                assert(type(k)=="number" or type(k)=="string")
                a[k]=one(depth+1)
            end
        else error("Broken save data") end
    end
    local ok,res=pcall(one,0)
    if ok and i==#raw+1 and type(res)=="table" then return res end
end
function clone(t) return decode(encode(t)) end
function toast(s) U.toast=s U.toastEnd=T+2.6 end
function log(s) alog(tostring(s)) end
function fresh()
    return {p={},chars={sayori=true,yuri=true,natsuki=true,monika=true},allowM=true,allowS=true,flags={},unlocks={},mail={},playlist={},favorites={},slots={},seen={},wall=1,cycle=1,accepted=false,settings={speed=45,auto=4,music=70,sound=75,skip=false,warn=false,contrast=false,censor=false,touch=true},starting=true}
end
function loadProfile()
    local g=decode(readfile("profile"))
    if not g or not g.settings or not g.p or not g.slots then g=fresh() end
    G=g
end
function persist()
    if not writefile("profile",encode(G)) then toast("Could not save progress. Check free space.") return false end
    return true
end
function activeSlot(i)
    local summary=G.slots[i]
    if summary and (summary.side or summary.cycle==G.cycle) then return summary end
end
function saveSlot(i,silent)
    if not S or not S.state then return false end
    local summary={side=S.side or false,cycle=G.cycle,block=S.b,pc=S.pc,chapter=S.v.chapter or 0,act=G.p.playthrough,name=G.p.playername,stamp=walltime(),language=G.settings.language or 1,bg=S.bg}
    local data=encode({meta=summary,story=S})
    if not writefile("slot"..i,data) then toast("Save failed") return false end
    G.slots[i]=summary
    if not persist() then return false end
    if not silent then toast(i==0 and "Quick save complete" or "Saved to slot "..i) end
    log("SAVE "..i.." "..S.b.." "..S.pc.." "..#data)
    return true
end
function loadSlot(i)
    local sum=activeSlot(i)
    if not sum then toast("Empty slot") return end
    if not sum.side and G.p.playthrough==1 and not truth(G.p.deleted_saves) then
        unlock("sayori_load_fail")
        prompt('File error: "characters/sayori.chr"\n\nThe file is missing or corrupt.')
        persist()
        return
    end
    if not sum.side and G.p.autoload=="yuri_kill_2" and (G.p.yuri_kill or 0)>0 then
        for _,n in ipairs({200,260,460,660,720,920,1120,1180,1380,1440}) do
            if G.p.yuri_kill<n then G.p.yuri_kill=n break end
        end
        persist() beginStory("yuri_kill_2",false)
        return
    end
    local tmp=decode(readfile("slot"..i))
    if not tmp or not tmp.meta or not tmp.story or not Script[tmp.story.b] or not tmp.story.state or tmp.meta.cycle~=sum.cycle or not tmp.story.v then toast("This slot could not be read.") return end
    S=tmp.story
    if not S.side then
        G.p.playername=tmp.meta.name
        if G.p.playthrough==0 then
            G.chars={monika=true,natsuki=true,yuri=true,sayori=true}
            G.allowM=false G.allowS=false
        end
    end
    S.v.style.normal="normal" S.v.style.edited="edited" S.v.style.default_monika="default_monika"
    S.started=T S.fx=0 S.shake=0 S.slide=0 S.time=T S.ready=nil S.rigGrace=nil
    if (tmp.meta.language or 1)~=(G.settings.language or 1) then refreshStoryLanguage()
    elseif S.state=="line" and refreshLine then refreshLine() end
    if S.game then S.game.start=T S.game.bounce=0 S.game.last=0 end
    for _,a in ipairs(S.layers) do a.since=T-1 end
    U.auto=false U.hidden=false U.skip=false U.page="story" U.sel=1 U.resume=true
    stopAudio(0)
    if S.music then
        local queued=S.queued sound(S.music,0) S.queued=queued
    end
    U.fast=false
    log("LOAD "..i.." "..S.b.." "..S.pc)
    if not S.side and G.p.playthrough==0 and not truth(G.p.first_load) then
        G.p.first_load=1
        prompt("Hint: You can use the Skip button to fast-forward through text you’ve already read.")
        persist()
    end
end
function completion()
    local value=0
    for _,k in ipairs(Counted) do if G.unlocks[k] then value=value+1 end end
    return math.floor(100*value/#Counted+0.001)
end
local function all(keys)
    for k in keys:gmatch("[^;]+") do if not G.unlocks[k] then return false end end
    return true
end
function available(s) return not s or s=="" or all(s) end
function unlockedExtras()
    local n=0
    for _,name in ipairs({"sayori","natsuki","yuri"}) do
        for j=1,2 do if G.unlocks[name.."_exclusive"..j] then n=n+1 G.unlocks["sidestory"..n]=true end end
    end
    if all("sm_exclusive;sy_exclusive;nm_exclusive;sn_exclusive;ym_exclusive;ny_exclusive") then G.unlocks.epilogue=true end
    if all("special2;special3;special4;special5b;special6;special8;special9;special10;special11") then G.unlocks.special_all=true end
    if all("dear_sunshine;bottles;take_my_hand;become_the_flower") then G.unlocks.ax_sayori=true end
    if all("eagles_can_fly;amy_likes_spiders;ill_be_your_beach;because_you;the_best_place_in_the_world") then G.unlocks.ax_natsuki=true end
    if all("ghost_under_the_light;the_raccoon;beach;ghost_under_the_light_2;wheel") then G.unlocks.ax_yuri=true end
    if all("hole_in_wall;save_me;the_lady_who_knows_everything;hole_in_wall_2;happy_end") then G.unlocks.ax_monika=true end
    local pct=completion()
    for i=1,9 do
        if pct>=(i==9 and 100 or 50+i*5) then G.unlocks["email_"..i]=true end
    end
end
function unlock(name)
    if not name or name=="" or G.unlocks[name] then return end
    local initial=name:match("^all_poems_(.)")
    if initial then
        local a=S.v[initial.."_poemappeal"]
        if not a or a[1]~=1 or a[2]~=1 or a[3]~=1 then return end
    end
    G.unlocks[name]=true
    local before=0
    for i=1,6 do if G.unlocks["sidestory"..i] then before=before+1 end end
    unlockedExtras()
    if G.unlocks["sidestory"..(before+1)] then toast("New Side Story unlocked") end
    log("UNLOCK "..name.." "..completion().."%")
    G.dirty=true
end
function markSeen()
    if not S or not S.lineId then return end
    local data=G.seen[S.b] or ""
    local ofs=math.floor(S.lineId/8)+1
    local flag=1<<(S.lineId%8)
    if #data<ofs then data=data..string.rep("\0",ofs-#data) end
    G.seen[S.b]=data:sub(1,ofs-1)..string.char(data:byte(ofs)|flag)..data:sub(ofs+1)
end
function wasSeen()
    if not S.lineId then return false end
    local data=G.seen[S.b] or ""
    return ((data:byte(math.floor(S.lineId/8)+1) or 0)&(1<<(S.lineId%8)))~=0
end
function stopAudio(ch,fade)
    voice(ch,0,0,false,0,0,0,fade or 0)
end
function volume()
    mixvol(G.settings.music/100,G.settings.sound/100)
end
function audioPlay(info,ch,loop,fade)
    if type(info)=="string" then info={info,0,0,0} end
    if not info or not Snd[info[1]] then return false end
    local a=Snd[info[1]]
    voice(ch,a[1],a[2],loop,info[2] or 0,info[3] or 0,info[4] or 0,fade or 0)
    return true
end
function sound(key,ch,fade)
    if type(key)~="string" or key=="" then return end
    local m=ch==0 or ch==1
    if m and S and U.page=="story" then
        S.music=key S.queued=nil S.musicTime=T
    end
    local info=Audio[key] or key
    if S and S.v and S.v.audio and type(S.v.audio[key])=="table" then info=S.v.audio[key] end
    if S and S.credits and m then
        if key=="8ff181c5bd3496a4b91e8632063b35c3" then S.creditSong=T info={"credits",0,0,0} end
        audioPlay(info,0,false,fade)
        return
    end
    if not audioPlay(info,m and 0 or 1,m and key~="t2g" and key~="t3g",fade) and info[1]~="" then log("NO AUDIO "..key) end
end
function uiSound(k)
    if G.settings.sound>0 then audioPlay(k or "select",2,false) end
end
function resetVm()
    local n=fresh()
    n.unlocks=G.unlocks n.settings=G.settings n.wall=G.wall n.mail=G.mail n.favorites=G.favorites n.playlist=G.playlist
    n.accepted=true n.starting=false n.cycle=G.cycle+1
    n.jukeboxTime=G.jukeboxTime n.boxes=G.boxes n.loop=G.loop
    for i,t in pairs(G.slots) do if t.side then n.slots[i]=t end end
    G=n S=nil initPersistent() persist()
end
