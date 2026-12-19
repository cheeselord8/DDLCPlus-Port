-- Instructions reference only the converted local data. No arbitrary scripts or paths come from saves.
function str(v)
    if type(v)=="number" and math.tointeger(v) then return tostring(math.tointeger(v)) end
    if type(v)=="boolean" then return v and "True" or "False" end
    if type(v)=="table" then return "" end
    return tostring(v or "")
end
function truth(v) return v~=nil and v~=false and v~=0 and v~="" and v~="@none" end
local function bit(v) return truth(v) and 1 or 0 end
local function digit(v) return tonumber(v) or 0 end
local NONE="@none"
function glitch(n)
    local r={}
    for i=1,n do r[i]=string.char(math.random(35,121)) end
    return table.concat(r)
end
local function get(k)
    if k=="persistent" then return G.p end
    if k=="player" then return G.p.playername end
    if k=="currentuser" then return G.settings.nickname or "" end
    if k=="True" then return 1 end
    if k=="None" then return NONE end
    if Poems[k] then return k end
    if S and S.v[k]~=nil then return S.v[k] end
    return 0
end
local function attr(t,key)
    if type(t)=="string" then
        if key=="author" and Poems[t] then return Poems[t][1] end
        if type(key)=="number" then return t:sub(key+1,key+1) end
    end
    if type(t)=="table" then
        if type(key)=="number" then key=key<0 and #t+key+1 or key+1 end
        return t[key] or 0
    end
    return 0
end
function interpolate(text,record,previous)
    local s=text:gsub("%[([%w_%.]+)%]",function(k)
        local a,b=k:match("^(%w+)%.(.+)")
        local v=a and attr(get(a),b) or get(k)
        if previous and previous[k]~=nil then v=previous[k]
        elseif v==0 and not a and S.v[k]==nil then return "["..k.."]" end
        if record then record[k]=str(v) end
        if k=="player" or k=="currentuser" or k=="persistent.playername" then return str(v) end
        return storyTerm(str(v))
    end)
    s=s:gsub("<br>","\n"):gsub("{\\?i}",""):gsub("{[^}]-}",""):gsub("<[/!]?[%a][^>]->","")
    return s:gsub("\\n","\n"):gsub("\\'","'"):gsub('^[ \r\n\t]+','')
end
function waitStory(kind)
    S.state=kind S.time=T S.progress=0 S.scroll=0 S.page=1
    if kind=="choice" then S.repeatSkip=U.skip and G.settings.afterChoice or nil end
    if kind~="delay" and kind~="line" then U.sel=1 U.auto=false U.skip=false end
end
local function pause(sec)
    if not sec or sec==NONE then
        if S.paper then waitStory("paper") else waitStory("still") end
    elseif digit(sec)>0 then S.duration=math.min(digit(sec),150) waitStory("delay") end
end
local function fn(k,a,kw,obj)
    local v=S.v
    local x,y=a[1],a[2]
    if k=="str" then return str(x)
    elseif k=="eval" then return get(x)
    elseif k=="now" then return T
    elseif k=="total_seconds" then return digit(obj)
    elseif k=="max" then return math.max(table.unpack(a))
    elseif k=="len" then return type(x)=="table" and #x or #str(x)
    elseif k=="random" then return math.random()
    elseif k=="randint" then return math.random(x,y)
    elseif k=="choice" then return type(x)=="table" and x[math.random(#x)] or ""
    elseif k=="capitalize" then return str(obj):gsub("^%l",string.upper)
    elseif k=="lower" then return str(obj):lower()
    elseif k=="replace" then return str(obj):gsub(x,y)
    elseif k=="glitchtext" then return glitch(math.min(2048,digit(x)))
    elseif k=="autosave" then S.saveNext=true
    elseif k=="save_persistent" then persist()
    elseif k=="restore_all_characters" then G.chars={monika=true,natsuki=true,yuri=true,sayori=true}
    elseif k=="restore_relevant_characters" then
        local act=G.p.playthrough G.chars={sayori=act==0 or act==4,monika=act~=4 and not truth(G.p.monika_kill),natsuki=act~=3,yuri=act~=3}
    elseif k=="enable_act4_character_files" then G.chars={sayori=true,yuri=true,natsuki=true}
    elseif k=="prevent_monika_deletion" then G.allowM=false
    elseif k=="prevent_sayori_deletion" then G.allowS=false
    elseif k=="enable_monika_deletion" then G.allowM=true
    elseif k=="delete_character" then G.chars[x]=nil
    elseif k=="delete_all_saves" then G.cycle=G.cycle+1
    elseif k=="full_restart" or k=="utter_restart" or k=="autoload" then
        S.exit="restart" waitStory("exit")
    elseif k=="quit" then S.exit="desktop" waitStory("exit")
    elseif k=="pause" then pause(x)
    elseif k=="_window_hide" then S.window=false
    elseif k=="_screen_confirm" then S.message=loc(x or kw.message or "") waitStory("confirm")
    elseif k=="_screen_dialog" or k=="call_screen" then
        S.message=loc((k=="call_screen" and y or x) or kw.message or "")
        waitStory("dialog")
    elseif k=="_screen_invert" or k=="_screen_tear" then S.fx=T+0.38
    elseif k=="display_menu" and kw.screen=="rigged_choice" then
        S.choices={}
        for i,s in ipairs({"Natsuki.","Yuri.","Monika."}) do S.choices[i]={loc(s),S.pc,s} end
        S.rigged=true waitStory("choice")
    elseif k=="display_menu" then S.fake=true
    elseif k=="hide_menu" then S.fake=nil
    elseif k=="_screen_poem" then S.paper=x S.paperBg=kw.paper or v.paper
    elseif k=="show" and type(x)=="string" then showLayer(x,"","","",2,"","master")
    elseif k=="hide" then hideLayer(x)
    elseif k=="get_playing" then return S.music or 0
    elseif k=="get_pos" then return audioState(0) or 0
    elseif k=="ConvertToAudioData" then
        local name=str(x):match("([^/>]+)%.ogg") or "5"
        local from=tonumber(str(x):match("from ([%d%.]+)")) or 0
        return {name:lower(),from,tonumber(str(x):match("to ([%d%.]+)")) or 0,tonumber(str(x):match("loop ([%d%.]+)")) or 0}
    elseif k=="play" then
        if type(x)=="table" then
            local name=kw.channel=="music_poem" and "t5b" or "custom"
            v.audio[name]=x sound(name,0,kw.fadein)
        elseif type(x)=="string" then sound(x,0,kw.fadein) end
    elseif k=="stop" then stopAudio(0,kw.fadeout) S.music=nil
    elseif k=="pop" and #S.history>0 then table.remove(S.history)
    elseif k=="set_last" and #S.history>0 then
        local item=S.history[#S.history]
        item[2]=str(a[#a]) item[7]=item[2]
    elseif k=="pop_call" then table.remove(S.stack)
    elseif k=="get_return_stack" then return S.stack
    elseif k=="_UnhandledExpression_290939580" then
        if #S.history>=37 then table.remove(S.history,#S.history-36) end
    elseif k=="_UnhandledExpression_1426355809" then
        G.p.clearall=1 for i=1,10 do if G.p.clear[i]~=1 then G.p.clearall=0 end end
    elseif k=="Return" then return x or 1
    elseif k=="set" or k=="list" then return x or 0
    -- Both calls test whether the original PC game detected a recorder.
    -- The Vita uses an explicit preference and never reads the process list.
    elseif k=="intersection" then return bit(G.settings.recording) end
    return 0
end
function evalExpr(e)
    local s={}
    local function pop() local v=s[#s] s[#s]=nil return v or 0 end
    for i=1,#e,2 do
        local t,arg=e[i],e[i+1]
        local r=0
        if t==1 or t==18 then r=arg
        elseif t==7 then r=get(arg)
        elseif t==2 then r=-digit(pop())
        elseif t==15 then r=1-bit(pop())
        elseif t==28 then r=NONE
        elseif t==20 then r={} for j=arg,1,-1 do r[j]=pop() end
        elseif t==21 then local j=pop() r=attr(pop(),j)
        elseif t==22 then r=attr(pop(),arg)
        elseif t==24 then S.v[arg]=pop() r=S.v[arg]
        elseif t==25 or t==26 then
            local j=t==25 and arg or pop()
            local obj=pop() local value=pop()
            if type(obj)=="table" then
                if type(j)=="number" then j=j+1 end
                obj[j]=value
                if obj==S.v.config and j=="skipping" and value==0 then U.skip=false end
            end
            r=value
        elseif t==27 then local c=pop() local a=pop() local b=pop() r=truth(c) and a or b
        elseif t==8 or t==23 then
            local obj=t==23 and pop() or nil
            local args,kwargs={},{}
            for j=1,pop() do local val=pop() kwargs[pop()]=val end
            for j=pop(),1,-1 do args[j]=pop() end
            r=fn(arg,args,kwargs,obj)
        else
            local b=pop() local a=pop()
            if t==3 then if type(a)=="string" or type(b)=="string" then r=str(a)..str(b) else r=digit(a)+digit(b) end
            elseif t==4 then r=digit(a)-digit(b)
            elseif t==5 then r=digit(a)*digit(b)
            elseif t==6 then r=digit(a)/math.max(0.00001,digit(b))
            elseif t==9 then r=bit(a==b)
            elseif t==10 then r=bit(a~=b)
            elseif t==11 then r=bit(digit(a)>digit(b))
            elseif t==12 then r=bit(digit(a)>=digit(b))
            elseif t==13 then r=bit(digit(a)<digit(b))
            elseif t==14 then r=bit(digit(a)<=digit(b))
            elseif t==16 then r=bit(truth(a) and truth(b))
            elseif t==17 then r=bit(truth(a) or truth(b))
            else error("expression opcode "..t) end
        end
        s[#s+1]=r or 0
    end
    return pop()
end
function chooseSpecialPoems()
    local pool={}
    for i=1,11 do
        local key="special"..(i==5 and "5b" or i)
        if G.unlocks.special_all or not G.unlocks[key] then pool[#pool+1]=i end
    end
    local list={}
    for i=1,3 do
        list[i]=#pool>0 and table.remove(pool,math.random(#pool)) or math.random(11)
    end
    G.p.special_poems=list
end
function initPersistent()
    for k,e in pairs(Defaults) do
        local name=k:match("^persistent%.(.+)")
        if name and G.p[name]==nil then G.p[name]=evalExpr(e) end
    end
    if type(G.p.special_poems)~="table" then chooseSpecialPoems() end
    G.p.content_warnings_enabled=bit(G.settings.warn)
    G.p.stab_censor=bit(G.settings.censor)
end
local cast={s="sayori",m="monika",y="yuri",n="natsuki",nf1="nf1",nf2="nf2"}
function hideLayer(name)
    if type(name)~="string" then return end
    name=name:match("^%S+") or name
    if name=="poem" then S.paper=nil end
    if name=="tear" then S.fx=0 end
    for i=#S.layers,1,-1 do
        local p=S.layers[i]
        if p.key==name then
            if p.tr=="cgfade" and not U.fast then
                p.leaving=T p.leaveTime=.5 p.key="~"..p.order
            else table.remove(S.layers,i) end
        end
    end
end
function findLayer(key)
    for _,a in ipairs(S.layers) do if a.key==key then return a end end
end
function showLayer(name,variant,tr,alias,z,behind,layer,content,focus,param,opacity)
    if name=="master" or name=="screens" then
        S[name]=tr~="" and {tr=tr,since=T,param=param or 0} or nil
        return
    end
    for i=#S.layers,1,-1 do
        local item=S.layers[i]
        if item.leaving and T-item.leaving>=item.leaveTime then table.remove(S.layers,i) end
    end
    local key=alias~="" and alias or name
    local p=findLayer(key)
    if tr=="thide" or tr=="lhide" or tr=="rhide" then
        if p then
            if U.fast then hideLayer(key)
            else
                p.leaving=T p.leaveTime=.25 p.leaveMode=tr
                p.key="~"..p.order
            end
        end
        return
    end
    if not p then
        p={key=key,name=name,variant="",tr=tr~="" and tr or "t11",z=1,since=T,changed=T,order=S.order}
        S.order=S.order+1
        table.insert(S.layers,p)
    end
    if name=="bg" then S.bg="bg "..variant end
    if p.name~=name or variant~="" and p.variant~=variant then p.changed=T end
    p.name=name
    if variant~="" and variant~="behind" then p.variant=variant end
    if tr~="" then
        if tr~=p.tr or tr:sub(1,1)=="h" or tr:sub(1,1)=="d" or opacity then
            if T~=p.since then p.prev=p.tr end
            p.since=T
        end
        p.tr=tr p.param=param p.opacity=opacity
    end
    if z>=0 then p.z=z end
    if layer=="front" then p.z=200+math.max(z,0) end
    p.layer=layer
    if behind~="" then local b=findLayer(behind) if b then p.z=b.z-.01 end end
    if name=="bg" then p.z=-1 end
    p.content=content p.focus=focus
    table.sort(S.layers,function(a,b) if a.z==b.z then return a.order<b.order end return a.z<b.z end)
end
local function jump(label,calling,params)
    if label:match("^screen_.+_hide$") then return end
    local e=Entries[label]
    if not e then error("Missing label "..label.." from "..S.b..":"..S.pc) end
    local values={}
    for _,q in ipairs(e[3]) do values[q[1]]=evalExpr(q[2]) end
    for i,q in ipairs(params or {}) do
        local k=q[1]~="" and q[1] or (e[3][i] and e[3][i][1])
        if k then values[k]=evalExpr(q[2]) end
    end
    local old={}
    for k,val in pairs(values) do old[k]=S.v[k] or NONE S.v[k]=val end
    if calling then assert(#S.stack<100,"call stack") table.insert(S.stack,{S.b,S.pc,old}) end
    S.b=e[1] S.pc=e[2]
    if label~="yuri_kill_loop" then log("LABEL "..label.." act="..str(G.p.playthrough).." depth="..#S.stack) end
    if label=="credits" or label=="pluscredits_start" then
        S.credits=T S.plus=label~="credits"
        U.auto=false U.skip=false U.fast=false
    elseif label=="credits2" and S.credits then
        -- Unity's BaseCreditsManager takes over from the precredits script at the 50 second cue.
        S.roll=T S.duration=math.max(.25,176-(T-(S.creditSong or T))) waitStory("delay")
    elseif label=="postcredits_loop" then
        S.credits=nil S.creditSong=nil S.roll=nil
        stopAudio(0,1.3) S.music=nil
    end
end
function beginStory(label,side)
    initPersistent()
    U.page="story" U.sel=1 U.auto=false U.skip=false U.hidden=false U.resume=nil U.fast=false
    stopAudio(0) stopAudio(1)
    S={b=label,pc=1,stack={},side=side and label or false,history={},layers={},bg="black",order=1,started=T,time=T,slide=0,fx=0,shake=0,window=true,v={config={allow_skipping=1,skipping=0,keymap={},main_menu_music="t1"},style={normal="normal",edited="edited",default_monika="default_monika"},audio={},m={what_args={},display_args={}},renpy={game={preferences={}}}}}
    for k,e in pairs(Defaults) do if not k:find("%.") then S.v[k]=evalExpr(e) end end
    for k in pairs(Audio) do S.v.audio[k]=k end
    S.v.player=G.p.playername
    if side then S.v.s_name="Sayori" S.v.m_name="Monika" S.v.n_name="Natsuki" S.v.y_name="Yuri" end
    jump(label,false)
end
function interruptMonologue()
    if not S or S.side or G.p.playthrough~=3 or truth(G.p.tried_skip)
        or G.p.autoload~="ch30_autoload" or not truth(S.v.config.allow_skipping) then return false end
    G.p.tried_skip=1
    S.v.config.allow_skipping=0 S.v.config.skipping=0
    S.stack={} S.state=nil S.window=true S.v.m_name="Monika"
    U:autoOff()
    jump("ch30_noskip",false)
    pump()
    persist()
    return true
end
function startDDLC(splash)
    initPersistent()
    if G.p.playthrough==3 and not G.chars.monika and G.allowM and not truth(G.p.monika_kill) then G.p.monika_kill=1 G.p.autoload="ch30_end" end
    if G.p.autoload~="" and Entries[G.p.autoload] then beginStory(G.p.autoload,false)
    elseif not G.chars.sayori and G.p.playthrough==0 then
        S=nil G.flags.early=true U.page="early" U.sel=1 stopAudio(0) sound("s_kill_early_bgm",0) U.early=T
    else
        S=nil U.page="title" U.sel=1 U.auto=false U.skip=false U.hidden=false
        U.titleWarm=0 U.start=T U.ghost=G.p.playthrough==2 and not truth(G.p.seen_ghost_menu) and math.random(64)==1
        G.allowS=false
        if U.ghost then G.p.seen_ghost_menu=1 unlock("special_ghost") sound("ghostmenu",0) else sound("t1",0) end
        if (splash and not G.settings.shortIntro) or U.ghost then
            U.page="splash"
            U.splashText=persistentText(G.p.playthrough==2 and math.random(4)==1 and math.random(28,39) or 40)
        end
    end
end
local function inline(b,code,content)
    if b=="ch0_main" and not G.chars.monika then jump("ch0_kill",false)
    elseif b=="poem" then beginPoem()
    elseif b=="ch30_waitloop" and code:find("inlinepythonblock") then
        if S.pc>6 then
            local p=G.p
            if #p.monikatopics==0 then
                local blocked={[1]=true,[14]=true,[25]=true,[26]=true,[35]=true,[27]=not truth(p.seen_colors_poem)}
                for _,id in ipairs(Topics) do if id>=1 and id<=56 and not blocked[id] then table.insert(p.monikatopics,id) end end
            end
            p.current_monikatopic=table.remove(p.monikatopics,math.random(#p.monikatopics))
        end
    elseif b=="start" then
        local files={[66]="hxppy thxughts.png",[82]="CAN YOU HEAR ME.txt",[88]=string.rep("i",48)..".txt"}
        local name=assert(files[S.pc-1],"Unmapped desktop event")
        G.flags[name]=true log("VIRTUAL CREATE "..name)
    elseif b=="ch40_main" and G.chars.monika and not truth(G.p.monika_back) then
        G.p.monika_back=1
        S.message="Please stop playing with my heart.\nI don't want to come back"
        waitStory("dialog")
    elseif b=="ch5_main" then G.flags["traceback.txt"]=true
    elseif b=="ch23_end" then
        G.flags["have a nice weekend!"]=true G.flags["hxppy thxughts.png"]=nil
        G.flags["CAN YOU HEAR ME.txt"]=nil G.flags[string.rep("i",48)..".txt"]=nil
    elseif b=="yuri_kill_2" then S.history={{"",content or ""}}
    elseif b=="updateconsolehistory" then
        local v=S.v
        if type(v.consolehistory)~="table" then v.consolehistory={} end
        table.insert(v.consolehistory,1,str(v.text))
        if #v.consolehistory>5 then table.remove(v.consolehistory) end
        v.consolehistorydisplay=table.concat(v.consolehistory,"\n")
    elseif b=="yuri_kill_3" then G.flags["have a nice weekend!"]=nil
    end
end
function refreshLine(capture)
    local op=S.lineId and Script[S.b][S.lineId]
    if not op or op[1]~=0 then return end
    local who=op[2]
    local name=who=="mc" and G.p.playername or who=="ny" and "Natsuki & Yuri" or who=="nf1" and "Girl 1" or who=="nf2" and "Girl 2" or who~="" and S.v[who.."_name"] or ""
    if capture then
        S.rawSpeaker=str(name)
        S.fields={}
    end
    local raw=S.rawSpeaker or str(name)
    S.speaker=who=="mc" and raw or storyTerm(raw)
    S.line=interpolate(loc(op[4],op[10]),capture and S.fields or nil,not capture and S.fields or nil)
end
-- Preserve the values a line actually used. Late game flags, nicknames and
-- generated text may have changed by the time the reader changes language.
function refreshStoryLanguage()
    if not S then return end
    if S.state=="line" or S.state=="choice" and S.b==S.lineBlock then refreshLine() end
    for _,c in ipairs(S.choices or {}) do
        if c[3] then c[1]=interpolate(loc(c[3],c[4])) end
    end
    for _,h in ipairs(S.history) do
        local op=h[3] and Script[h[3]] and Script[h[3]][h[4]]
        if op and op[1]==0 then
            if h[5] then h[1]=op[2]=="mc" and h[5] or storyTerm(h[5]) end
            h[2]=h[7] and loc(h[7]) or interpolate(loc(op[4],op[10]),nil,h[6])
        end
    end
    S.scroll=0
end
local function say(op)
    local who,variant=op[2],op[3]
    if who=="dc" then return end
    if variant~="" and cast[who] then
        local p=findLayer(cast[who])
        if p and p.variant~=variant then p.variant=variant p.changed=T end
    end
    S.who=who
    S.lineId=S.pc-1 S.autoNext=op[5]==1 S.cps=op[7] S.waits=op[8] S.indices=op[9]
    S.lineBlock=S.b S.ink=op[4]:find("<color=#000>",1,true)~=nil
    refreshLine(true)
    S.window=true
    waitStory("line")
    if #S.history>=150 then table.remove(S.history,1) end
    S.history[#S.history+1]={S.speaker,S.line,S.b,S.lineId,S.rawSpeaker,S.fields}
    if S.saveNext then S.saveNext=nil saveSlot(37,true) end
end
function pump()
    if U.page~="story" or not S then return end
    for _=1,1000 do
        if S.state=="exit" then
            local restart=S.exit=="restart"
            persist() S=nil
            if restart then startDDLC() else desktop() end
            return
        end
        if S.state then return end
        local b=S.b
        local op=Script[b][S.pc] or {13}
        local t=op[1]
        S.pc=S.pc+1
        if t==0 then say(op)
        elseif t==1 then showLayer(op[2],op[3],op[4],op[5],op[6],op[7],op[8],#op[9]>0 and str(evalExpr(op[9])) or nil,op[10],op[11] and #op[11]>0 and evalExpr(op[11]) or nil,op[12])
        elseif t==2 then hideLayer(op[2])
        elseif t==3 then
            S.previousBg=S.bg S.bgSince=T
            S.bg=Images["bg "..op[2]] and "bg "..op[2] or op[2]
            S.layers={} S.window=false S.fake=nil S.paper=nil
        elseif t==4 then
            local tr=op[2]
            if tr~="None" and tr~="" and not U.fast then
                S.transition=tr
                S.slideTime=math.max(.08,math.min(2,tonumber(tr:match("^Dissolve%(([%d%.]+)")) or .35))
                S.slide=T+S.slideTime
                S.fadeBG=S.bgSince==T and S.previousBg or nil
            end
        elseif t==5 then sound(op[2],op[3],op[4])
        elseif t==6 then
            stopAudio(op[2]==2 and 1 or 0,op[3])
            if op[2]~=2 then S.music=nil S.queued=nil end
        elseif t==7 then S.queued=op[2]
        elseif t==9 then evalExpr(op[2])
        elseif t==10 then inline(b,op[2],op[3])
        elseif t==12 then
            local label=op[2]~="" and op[2] or str(evalExpr(op[4]))
            jump(label,op[3]==1,op[5])
        elseif t==13 then
            local prev=table.remove(S.stack)
            if prev then S.b=prev[1] S.pc=prev[2] for k,v in pairs(prev[3]) do S.v[k]=v end
            else S.exit=(S.side or b=="postcredits_loop") and "desktop" or "restart" waitStory("exit") end
        elseif t==14 then S.pc=op[2]
        elseif t==15 then if not truth(evalExpr(op[3])) then S.pc=op[2] end
        elseif t==20 then pause(evalExpr(op[2]))
        elseif t==28 then
            S.choices={}
            for _,p in ipairs(op[2]) do
                if #p[3]==0 or truth(evalExpr(p[3])) then table.insert(S.choices,{interpolate(loc(p[1],p[4])),p[2],p[1],p[4]}) end
            end
            assert(#S.choices>0,"No options in "..b.." "..S.pc)
            waitStory("choice")
        elseif t==29 then S.window=op[2]~=1
        elseif t==31 then unlock(op[2]) end
    end
    error("Runaway story in "..S.b.." "..S.pc)
end
function advance(i)
    local state=S.state
    if state=="line" then markSeen()
    elseif state=="choice" then
        if S.rigged then S.v.madechoice=({"natsuki","yuri","monika"})[i or 3] S.v._return=S.v.madechoice S.rigged=nil S.fx=T+.5 end
        local nextLine=S.choices[i or 1]
        log("CHOICE "..S.b.." "..(i or 1).." -> "..nextLine[2])
        S.pc=nextLine[2] S.choices=nil
        if S.repeatSkip then U.skip=true S.repeatSkip=nil end
    elseif state=="confirm" then S.v._return=(S.b=="ch23_end" or i==1) and 1 or 0
    elseif state=="still" and S.b=="poem_special_5" and T-S.time>=8 then unlock("special5b")
    end
    S.state=nil U.sel=1 U.resume=nil pump()
end
local function choosePage()
    local g=S.game
    g.glitch=nil g.noise=nil
    if G.p.playthrough==3 then
        g.single={}
        for i=1,10 do
            local s=string.gsub("Monika",".",function(v)
                if math.random(5)==1 then return " " end
                if math.random(5)==1 then return glitch(1) end
                return v
            end)
            g.single[i]=s
        end
    elseif G.p.playthrough==2 and S.v.chapter>=1 and not g.corrupt and g.turn<20 then
        for i=1,10 do
            if math.random(401)==1 then g.glitch=i g.noise=glitch(80) break end
        end
    end
end
function beginPoem()
    waitStory("poetry")
    local a={}
    for i=1,#Words do a[i]=i end
    for i=#a,2,-1 do local j=math.random(i) a[i],a[j]=a[j],a[i] end
    S.game={list=a,turn=1,score={0,0,0},picks={},last=0,bounce=0,start=T}
    choosePage()
    log("POETRY day="..S.v.chapter)
end
function poemWord(i)
    local g=S.game
    if G.p.playthrough==3 then return g.single and g.single[i] or "Monika" end
    if g.glitch and i==g.glitch then return g.noise end
    local id=g.list[(g.turn-1)*10+i]
    return loc(Words[id][1],732+id)
end
function pickWord(i)
    local g=S.game local w=Words[g.list[(g.turn-1)*10+i]]
    if g.glitch==i or G.p.playthrough==3 then w={"",0,0,0} end
    local word=w[1]
    g.picks[word]=true
    if word=="doki-doki" then unlock("poem_word_dokidoki") elseif word=="kawaii" or word=="horror" then unlock("poem_word_"..word) end
    for j=1,3 do g.score[j]=g.score[j]+w[j+1] if w[j+1]==3 then g.last=j end end
    if G.p.playthrough==3 then g.last=4 end
    if G.p.playthrough==2 then
        g.last=w[3]>w[4] and 2 or 3
        if S.v.chapter==2 and math.random(11)==1 then g.last=4 end
        if g.last==3 and not truth(G.p.seen_sticker) and math.random(101)==1 then g.broken=true G.p.seen_sticker=1 else g.broken=false end
    end
    if g.glitch==i then g.corrupt=true unlock("poem_glitch") sound("t4g",0) uiSound("select_glitch")
    elseif g.corrupt then
        if not g.baa and math.random(11)==1 then g.baa=true uiSound("baa") else uiSound("select_glitch") end
    elseif G.p.playthrough~=3 then uiSound("select") end
    g.bounce=T g.turn=g.turn+1 U.sel=1
    if g.turn<=20 then choosePage() return end
    local girls={"sayori","natsuki","yuri"}
    G.p.perfect_poem="None"
    for j,k in ipairs(girls) do
        if g.score[j]>=60 then
            G.p.perfect_poem=k:gsub("^%l",string.upper)
            unlock("perfect_poem_"..k)
        end
        if G.p.playthrough==0 and S.v.chapter==1 and k==S.v.ch1_choice then g.score[j]=g.score[j]+5 end
    end
    local a,b,c=table.unpack(g.score)
    local winner=c>=b and "yuri" or "natsuki"
    if G.p.playthrough==0 and a>b and a>c then winner="sayori" end
    local d=S.v.chapter+1
    if G.p.playthrough==3 then winner="monika" unlock("perfect_poem_monika")
    elseif d<=3 then
        S.v.poemwinner[d]=winner
        local var=winner:sub(1,1).."_appeal" S.v[var]=S.v[var]+1
        for j,k in ipairs(girls) do
            local v=g.score[j]
            S.v[k:sub(1,1).."_poemappeal"][d]=(winner==k or v>45) and 1 or v<29 and -1 or 0
        end
        local visited={} for n=1,d do visited[S.v.poemwinner[n]]=true end
        if visited.sayori and visited.natsuki and visited.yuri then unlock("poem_each_char") end
        if T-g.start<20 then unlock("speed_poetry") end
        if T-g.start>122 then unlock("poetry_slam") end
        
    end
    log("WINNER "..winner.." "..a.."/"..b.."/"..c)
    S.game=nil advance()
end
