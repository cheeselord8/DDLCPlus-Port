local titleActions={"New Game","Load Game","Settings","Help","Exit DDLC"}
local pauseActions={"Return","History","Save Game","Load Game","Settings","Help","Main Menu","Exit DDLC"}
local alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 -"
local settings={
    {"Text speed","speed",15,105,5},
    {"Auto-forward delay","auto",1,10,1},
    {"Music volume","music",0,100,5},
    {"Sound effects","sound",0,100,5},
    {"Skip unread dialogue","skip"},
    {"Content warnings","warn"},
    {"Reduce graphic effects","censor"},
    {"High-contrast text","contrast"},
    {"Touchscreen","touch"},
    {"Story language","language"}
}
local extras={
    {"Skip after choices","afterChoice","Continue a running skip after picking a dialogue option."},
    {"Skip opening splash","shortIntro","Go straight to the DDLC title after opening it."},
    {"Recording mode","recording","Use the story variant for recording or streaming. Nothing is recorded."},
    {"Desktop nickname","nickname","Optional second name for the story. The port never reads your system account."}
}
local function backMenu()
    if U.origin=="pause" then page("pause",U.originSel)
    elseif U.origin=="desktop" then page("desktop",7)
    else page("title",U.originSel or 1) end
end
function settingsFrom(origin)
    U.origin=origin U.originSel=U.sel page("settings")
end
local function newGame()
    chooseSpecialPoems()
    if G.p.playthrough==1 or G.p.playthrough==2 then unlock("act_2") end
    if G.p.playthrough==0 then U.nickname=nil U.text="" page("name")
    else persist() beginStory("start",false) end
end
local function finishName()
    if U.nickname then
        G.settings.nickname=U.text:gsub("^%s+",""):gsub("%s+$","")
        U.nickname=nil persist() page("options",4) return
    end
    if not U.text:match("%S") then toast("Enter a name first.") return end
    G.p.playername=U.text:gsub("^%s+",""):gsub("%s+$","")
    persist() beginStory("start",false)
end
local function nameInput(k)
    if k.back or k.sq then
        if #U.text>0 then U.text=U.text:sub(1,-2)
        elseif U.nickname then U.nickname=nil page("options",4)
        else page("title") end
        return
    end
    if k.start or k.tap=="done" then finishName() return end
    if k.tap=="erase" then U.text=U.text:sub(1,-2) return end
    if k.l or k.r then U.sel=k.l and 1 or 27 end
    move(k,#alphabet,13,true)
    if k.ok then
        if #U.text<12 then U.text=U.text..alphabet:sub(U.sel,U.sel)
        else toast("Maximum 12 characters.") end
    end
end
function askExit()
    prompt("Close DDLC Plus! and return to LiveArea?",function() persist() U.exit=true end,"Close","Cancel")
end
function openSlots(save,origin)
    U.origin=origin U.originSel=U.sel
    U.saving=save
    page("slots",1) U.bank=0
end
function pauseGame()
    U.hidden=false page("pause")
    persist()
end
function backStory()
    moveStoryClock(S.pausedAt)
    page("story") U.resume=true
end
local function settingInput(k)
    if k.back then persist() backMenu() return end
    if k.r or k.l or k.tap=="more" then U.settingSel=U.sel page("options") return end
    move(k,#settings)
    local s=settings[U.sel]
    if k.ok or k.left or k.right then
        local key=s[2]
        if key=="language" then languageMenu() return end
        if s[3] then
            G.settings[key]=clamp(G.settings[key]+(k.left and -1 or 1)*s[5],s[3],s[4])
            if k.touch and k.x>=460 then G.settings[key]=clamp(s[3]+round((k.x-471)/281*(s[4]-s[3])/s[5])*s[5],s[3],s[4]) end
        else G.settings[key]=not G.settings[key] end
        volume() initPersistent()
        if key=="sound" then uiSound() end
    end
end
function openHistory()
    U.origin=U.page U.originSel=U.sel
    page("history")
    local h={}
    for i=#S.history,1,-1 do
        local line=S.history[i]
        if line[2]~="" then
            if line[1]~="" then h[#h+1]={line[1],true} end
            for _,r in ipairs(wrap(line[2],"dark",18,803)) do h[#h+1]={r,false} end
            h[#h+1]={"",false}
        end
    end
    U.history=h
end
local function slotInput(k)
    if k.back then backMenu() return end
    if k.l or k.r or k.tap=="prev" or k.tap=="next" then U.bank=(U.bank+((k.l or k.tap=="prev") and -1 or 1))%6 U.sel=1 return end
    if not U.saving and (k.select or k.tap=="autoslot") then loadSlot(37) return end
    if k.tri or k.tap=="quick" then
        if U.saving then if saveSlot(0) then backStory() end else loadSlot(0) end
        return
    end
    move(k,6,3)
    local idx=U.sel+U.bank*6
    if k.sq and activeSlot(idx) then
        prompt("Delete save "..idx.."?",function() G.slots[idx]=nil persist() end,"Delete","Cancel")
    elseif k.ok then
        if U.saving then
            local function save() if saveSlot(idx) then backStory() end end
            if activeSlot(idx) then prompt("Overwrite save "..idx.."?",save,"Save","Cancel") else save() end
        else loadSlot(idx) end
    end
end
function menuInput(k)
    local p=U.page
    if p=="splash" then
        if k.ok or k.start or k.touch or k.back or T-U.start>=(U.ghost and 4 or 6.5) then
            U.start=T page("title")
        end
    elseif p=="welcome" then
        if k.left or k.right then U.sel=3-U.sel end
        if type(k.tap)=="number" then U.sel=k.tap k.ok=true end
        if k.ok then
            if U.sel==1 then G.accepted=true G.starting=true persist() startDDLC(true) else askExit() end
        end
    elseif p=="title" then
        if k.back then desktop() return end
        move(k,#titleActions,1,true)
        if k.ok then
            if U.sel==1 then newGame()
            elseif U.sel==2 then openSlots(false,"title")
            elseif U.sel==3 then settingsFrom("title")
            elseif U.sel==4 then U.origin="title" U.originSel=4 page("help")
            else desktop() end
        end
    elseif p=="early" then
        if k.back or k.ok or k.touch then desktop(3) end
    elseif p=="name" then nameInput(k)
    elseif p=="settings" then settingInput(k)
    elseif p=="options" then
        if k.back or k.r or k.l or k.tap=="more" then persist() page("settings",U.settingSel) return end
        move(k,#extras)
        if k.ok or k.left or k.right then
            local key=extras[U.sel][2]
            if key=="nickname" then U.nickname=true U.text=G.settings.nickname or "" page("name")
            else G.settings[key]=not G.settings[key] end
        end
    elseif p=="languages" then
        if k.back then page("settings",#settings) return end
        move(k,#Languages,2)
        if k.ok then
            setLanguage(U.sel) persist()
            page("settings",#settings)
        end
    elseif p=="help" then if k.ok or k.back then backMenu() end
    elseif p=="pause" then
        if k.back or k.start or k.tri then backStory() return end
        move(k,#pauseActions,1,true)
        if k.ok then
            if U.sel==1 then backStory()
            elseif U.sel==2 then openHistory()
            elseif U.sel==3 or U.sel==4 then
                if not S.side and (G.p.playthrough==3 or S.v.quick_menu==0) then toast("Unavailable in this scene.")
                else openSlots(U.sel==3,"pause") end
            elseif U.sel==5 then settingsFrom("pause")
            elseif U.sel==6 then U.origin="pause" U.originSel=6 page("help")
            elseif U.sel==7 then
                prompt("Return to the main menu? Unsaved dialogue will be lost.",function()
                    persist()
                    if S.side then desktop(2) else startDDLC() end
                end,"Return","Cancel")
            else
                prompt("Exit to the desktop? Save first to keep your place.",function() desktop(S.side and 2 or 1) end,"Exit","Cancel")
                U.dialog.cancel=function() unlock("dont_quit") end
            end
        end
    elseif p=="history" then
        if k.back or k.ok or k.l then
            if U.origin=="story" then backStory() else page("pause",2) end
            return
        end
        U.offset=clamp(U.offset+(k.down and 1 or k.up and -1 or k.right and 13 or k.left and -13 or 0),0,math.max(0,#U.history-15))
    elseif p=="slots" then slotInput(k)
    else desktopInput(k) end
end
-- Prepare one texture per frame during the still section of the splash.
-- Skipping the splash still works because img resolves any remaining misses.
local titleTextures={"gui/menu_bg","gui/menu_art_y","gui/menu_art_n","gui/menu_art_s",
    "gui/menu_art_m","gui/main_menu","gui/logo","font/menu","font/hot","font/round","font/ui"}
local function prepareTitle()
    if not prepareImage or U.ghost or U.titleWarm>=#titleTextures then return end
    U.titleWarm=U.titleWarm+1
    local name=titleTextures[U.titleWarm]
    local act=G.p.playthrough
    if name=="gui/menu_art_s" and act~=0 and act~=4 then name="gui/menu_art_s_break" end
    if name=="gui/menu_art_m" and act==4 then return end
    local p=Tex[name]
    if p then prepareImage(p[1],p[2]) end
end
local function floatingArt(name,x,y,w,h,phase,amplitude)
    img(name,x+math.cos(phase)*amplitude*.26,y+math.sin(phase)*amplitude,w,h,nil,nil,true)
end
local function titleArt()
    local t=T-U.start
    local suffix=U.ghost and "_ghost" or ""
    local act=G.p.playthrough
    if U.ghost then box(0,0,W,H,0x151515) else movingDots() end
    floatingArt("gui/menu_art_y"..suffix,448,21,240,540,t*1.80+.35,5)
    floatingArt("gui/menu_art_n"..suffix,317,47,200,540,t*2.08+2.7,5)
    if act==0 or U.ghost or act==4 then floatingArt("gui/menu_art_s"..suffix,220,88,206,540,t*1.96+1.1,5.5)
    else floatingArt("gui/menu_art_s_break",203,89,300,540,t*1.96+1.1,5.5) end
    if act~=4 then floatingArt("gui/menu_art_m"..suffix,551,16,448,803,t*1.72+3.4,6) end
    img("gui/main_menu",0,0,960,544)
    floatingArt("gui/logo",18,3,220,220,t*1.85,2.5)
    for i,v in ipairs(titleActions) do
        local y=248+46*(i-1)
        if i==1 and act==1 then v="x+x+?/.&!x" end
        if i==U.sel then
            box(13,y-5,204,41,0xffb3d5,186) box(13,y-5,5,41,ROSE)
            label(">",25,y+1,"menu",26,ROSE)
        end
        label(loc(v),47,y,i==U.sel and "hot" or "round",27,WHITE,nil,165)
        hit(i,0,y-6,226,45)
    end
    label("DDLC Plus!   "..Version,26,509,"ui",16,0x925574,nil,166)
end
local function drawName()
    panel(U.nickname and "Desktop nickname" or "Please enter your name","X  Add letter     Square  Erase     L / R  Case     Start  Confirm")
    box(147,105,459,57,WHITE) border(147,105,459,57,PINK,3)
    label(U.text..(math.floor(T*2)%2==0 and "_" or ""),165,119,"dark",28,INK)
    button("erase","Erase",615,105,117,57,false)
    button("done","OK",742,105,105,57,true)
    for i=1,#alphabet do
        local x,y=68+64*((i-1)%13),183+54*((i-1)//13)
        local c=alphabet:sub(i,i) if c==" " then c="Space" end
        local on=U.sel==i
        box(x,y,58,47,on and ROSE or WHITE)
        border(x,y,58,47,on and INK or PINK,2)
        label(c,x+29,y+11,"head",24,on and WHITE or INK,"center",50)
        hit(i,x,y,58,47)
    end
end
local function drawSettings()
    panel(loc("Settings"),"Up / Down  Select     Left / Right  Adjust     X  Toggle")
    label("R   More settings  >",875,50,"head",20,ROSE,"right")
    hit("more",613,24,306,63)
    local ids={17,18,20,19,46,84,0,0,0,336}
    for i,a in ipairs(settings) do
        local y=98+(i-1)*36
        local value=G.settings[a[2]]
        local on=i==U.sel
        if on then box(52,y,851,35,0xffc7e4) box(52,y,5,35,ROSE) end
        label(languageActive() and ids[i]>0 and persistentText(ids[i]) or a[1],73,y+7,"ui",21,INK,nil,377)
        if a[2]=="language" then
            local lang=Languages[value or 1]
            label(lang[2].."   >",865,y+6,"head",20,ROSE,"right",414)
        elseif a[3] then
            box(471,y+16,281,6,0xe5b5cd)
            local w=(value-a[3])/(a[4]-a[3])*281
            box(471,y+16,w,6,ROSE) box(464+w,y+8,15,22,ROSE)
            label(value==105 and "Instant" or str(value)..(i==2 and " s" or i>2 and "%" or ""),865,y+7,"ui",21,INK,"right")
        else label(loc(value and "On" or "Off"),865,y+7,"head",20,value and ROSE or INK,"right",268) end
        hit(i,52,y,851,36)
    end
end
local function drawOptions()
    panel("More settings","Up / Down  Select     X  Change     L / R  Settings")
    label("<  L   Settings",875,50,"head",20,ROSE,"right")
    hit("more",650,24,269,63)
    for i,a in ipairs(extras) do
        local y=102+(i-1)*90 local value=G.settings[a[2]]
        if i==U.sel then box(52,y,851,79,0xffd5eb) box(52,y,5,79,ROSE) end
        label(a[1],73,y+9,"head",22,INK)
        local text=a[2]=="nickname" and (value and value~="" and value or "Unset") or loc(value and "On" or "Off")
        label(text,869,y+10,"head",20,ROSE,"right",410)
        label(a[3],73,y+43,"ui",18,INK,nil,804)
        hit(i,52,y,851,81)
    end
end
local function drawSlots()
    panel((U.saving and "Save Game" or "Load Game").."     "..(U.bank+1).." / 6","L / R  Page     Square  Delete     Triangle  Quick slot"..(U.saving and "" or "     Select  Autosave"))
    label("<",795,42,"menu",26,ROSE) label(">",874,42,"menu",26,ROSE)
    hit("prev",757,30,78,58) hit("next",835,30,80,58)
    for i=1,6 do
        local x=55+290*((i-1)%3) local y=100+159*((i-1)//3)
        local id=i+6*U.bank local a=activeSlot(id)
        box(x,y,266,148,WHITE)
        if a then
            local bg=Images[a.bg]
            if bg then img(bg[1][1],x+4,y+4,258,104) end
            box(x+3,y+77,260,32,INK,190)
            label(a.side and ("Side Stories   /   "..a.side) or (a.name.."    Chapter "..a.chapter),x+12,y+82,"ui",17,WHITE,nil,239)
            label(a.stamp,x+12,y+116,"ui",17,INK)
        else label("Empty slot",x+133,y+63,"menu",22,0xc0a1b3,"center") end
        box(x+3,y+3,45,33,ROSE)
        label(str(id),x+25,y+10,"ui",18,WHITE,"center")
        border(x,y,266,148,i==U.sel and ROSE or 0xffc9e6,i==U.sel and 5 or 2)
        hit(i,x,y,266,148)
    end
    local auto=activeSlot(0)
    label("Quick slot     "..(auto and auto.stamp or "Empty"),55,429,"ui",19,ROSE)
    hit("quick",45,418,406,44)
    local s=activeSlot(37)
    label("Autosave     "..(s and s.stamp or "Empty"),487,429,"ui",19,U.saving and 0x9a7588 or ROSE)
    if not U.saving then hit("autoslot",475,418,405,44) end
end
function drawMenu()
    local p=U.page
    if p=="welcome" then
        movingDots()
        modal("This game is not suitable for children or those who are easily disturbed.\n\nIt contains depictions of depression, self-harm and suicide. You can enable content warnings and reduce graphic effects in Settings.\n\nDo you wish to continue?","Continue","Quit",U.sel)
    elseif p=="splash" then
        local t=T-U.start
        box(0,0,W,H,U.ghost and 0 or WHITE)
        if t>=.6 and t<=2.8 then prepareTitle() end
        if U.ghost then
            if t>1 then label("END",480,234,"mono",51,WHITE,"center") end
        elseif t<=3.5 then cover("bg/splash-comp",clamp(math.min(t,3.5-t)*510,0,255))
        else
            local rows=wrap(U.splashText,"dark",28,865)
            for i,s in ipairs(rows) do
                label(s,480,270+(i-1-#rows*.5)*35,"dark",28,0,"center",875,clamp(math.min(t-3.5,6.5-t)*510,0,255))
            end
        end
    elseif p=="title" then titleArt()
    elseif p=="early" then
        box(0,0,W,H,0x080808) img("cg/s_kill_early",407,20,146,514)
        if T-U.early>12 then label("Now everyone can be happy.",480,248,"mono",20,WHITE,"center") end
    elseif p=="name" then drawName()
    elseif p=="settings" then drawSettings()
    elseif p=="options" then drawOptions()
    elseif p=="languages" then
        panel("Story language","X  Apply     Dialogue, poems and desktop text    /    Vita controls in English")
        for i,lang in ipairs(Languages) do
            local x=57+433*((i-1)%2) local y=102+60*((i-1)//2)
            local on=i==U.sel
            box(x,y,410,52,on and ROSE or WHITE)
            border(x,y,410,52,on and INK or 0xffc7e4,2)
            label(lang[2],x+19,y+13,"head",23,on and WHITE or INK,nil,245)
            if lang[3]~=lang[2] then label(lang[3],x+390,y+16,"ui",17,on and PALE or ROSE,"right",161) end
            if i==(G.settings.language or 1) then box(x,y,8,52,PINK) end
            hit(i,x,y,410,52)
        end
    elseif p=="slots" then drawSlots()
    elseif p=="help" then
        panel("Controls","The front screen also supports taps. Use Exit DDLC to visit the Plus desktop.")
        local names={"Cross","Circle","Square","Triangle","L trigger","R trigger","Start","Select","D-pad / left stick"}
        local actions={"Reveal text, advance dialogue or confirm","Back, hide text or restore the dialogue window","Toggle automatic reading","Open the game menu","Review dialogue history","Hold to skip read text. Change the limit in Settings.","Open or close the game menu","Quick save during dialogue","Navigate menus, select a word or scroll a poem"}
        for i,k in ipairs(names) do local y=109+39*(i-1)
            label(k,63,y,"head",21,ROSE) label(actions[i],300,y,"ui",21,INK,nil,596) end
    elseif p=="pause" then
        img("gui/game_menu",0,0,W,H) box(0,0,W,H,0xffedf7,224)
        for i,v in ipairs(pauseActions) do
            local y=66+(i-1)*52
            if i==U.sel then box(22,y-6,228,45,0xffb8d8) box(22,y-6,5,45,ROSE) end
            label(loc(v),48,y,i==U.sel and "hot" or "round",27,WHITE,nil,189)
            hit(i,10,y-8,238,49)
        end
        img("gui/logo",472,93,260,260)
        label(S.side and "Side Stories" or "Chapter "..str(S.v.chapter),601,378,"menu",31,ROSE,"center")
        label("Start   /   Resume",601,432,"ui",20,INK,"center")
    elseif p=="history" then
        panel("History","Up / Down  Scroll      Left / Right  Page")
        for i=1,15 do local a=U.history[i+U.offset]
            if a then label(a[1],65,98+24*(i-1),a[2] and "head" or "dark",18,a[2] and ROSE or INK,nil,800) end
        end
        bar(894,100,6,352,U.offset,#U.history,15)
    else drawDesktop() end
end
