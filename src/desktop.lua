local apps={"DDLC","Side Stories","Files","Pictures","Music","Mail","Settings","Power off"}
local icons={"ddlc","side stories","files","photos","music","mail","settings","app"}
Sides={
    {"Trust","sm1","sm3","sm"}, {"Understanding","sy1","sy3","sy"},
    {"Respect","nm1","nm3","nm"}, {"Balance","sn1","sn3","sn"},
    {"Reflection","ym1","ym3","ym"}, {"Self-Love","ny1","ny4","ny"},
    {"Equals","epilogue","","epilogue"}, {"Test VM","testvm","","testvm"}
}
function sideOpen(i,part)
    local s=Sides[i]
    if part==2 then return s[3]~="" and available(s[4].."_part2") end
    return available(i==8 and "email_9" or i==7 and "epilogue" or "sidestory"..i)
end
function desktop(cursor)
    stopAudio(0,.15) stopAudio(1)
    if S and not S.side then
        local act=G.p.playthrough
        if act>=1 and act<=3 then G.chars.sayori=nil end
        if act==3 then G.chars.natsuki=nil G.chars.yuri=nil G.allowM=true end
        if act==4 then G.chars.monika=nil end
    end
    U.music=nil U.home=cursor or 1 U.drag=nil U.dragKeys=nil U.notices=nil
    page("desktop",U.home) S=nil G.starting=false
    unlockedExtras() persist()
end
local function toHome()
    page("desktop",U.home)
    persist()
end
local function mailList()
    local items={} local unread=0
    for i,m in ipairs(Mail) do
        if available(m[4]) then
            table.insert(items,1,i)
            if not G.mail[i] then unread=unread+1 end
        end
    end
    return items,unread
end
local function openReader(title,subtitle,body,from)
    U.reader={title=from=="mail" and loc(title) or title,sub=subtitle,body=loc(body),from=from,sel=U.sel}
    page("reader")
end
-- Use the same translation keys as the story. Images can still be viewed
-- unaltered and selected as wallpaper. Bind by unlock, not gallery order.
local transcripts={
    dear_sunshine="s1", bottles="s2", take_my_hand="ps1", become_the_flower="ps2",
    eagles_can_fly="n1", amy_likes_spiders="n2", ill_be_your_beach="n3", because_you="n3b",
    the_best_place_in_the_world="pn1", ghost_under_the_light="y1", the_raccoon="y2",
    beach="y3", ghost_under_the_light_2="y3b", wheel="y22",
    hole_in_wall="m1", save_me="m2", the_lady_who_knows_everything="m3",
    hole_in_wall_2="m21", happy_end="m4", dan_message=207, final_message=208,
    ax_sayori=209, ax_natsuki=210, ax_yuri=211, ax_monika=212
}
local function galleryTranscript(item)
    if item[2]~="Poems" then return end
    return transcripts[item[4]]
end
local function galleryTitle(item)
    local key=galleryTranscript(item)
    if type(key)~="string" then return loc(item[1]) end
    local name="poem_"..key
    local poet=item[1]:match("^(%a+) %- ")
    local title=loc(Poems[name][2],PoemTextKeys[name][1])
    if key=="m21" then title=title.."  II" end
    return (poet and (storyTerm(poet).." - ") or "")..title
end
local function readGallery(item)
    local key=galleryTranscript(item)
    if not key or not available(item[4]) then return false end
    local body
    if type(key)=="number" then body=persistentText(key)
    else
        local name="poem_"..key
        body=persistentText(PoemTextKeys[name][2])
    end
    openReader(galleryTitle(item),loc(item[2]),body,U.page)
    U.reader.transcript=true
    return true
end
function readEnding()
    local key=truth(G.p.clearall) and 207 or 208
    openReader(key==207 and "Dan's Message" or "Final Message","DDLC",persistentText(key),"story")
    U.reader.transcript=true
end
local function startConsole(mode)
    stopAudio(0) U.music=nil
    page(mode)
    U.nextStep=1 U.console={} U.consoleTime=T
    U.output=nil U.connected=false U.complete=false
    if mode=="bios" then
        audioPlay("bios",1,false)
    elseif mode=="restore" then
        audioPlay("boot",1,false)
    elseif mode=="vm" then
        audioPlay("boot",1,false)
        local clue=OSData.vm[math.random(#OSData.vm)]
        local length=math.random(600,1120)
        local off=math.random(60,length-#clue-50)
        U.output=glitch(off).." "..clue.." "..glitch(length-off-#clue)
    end
end
function bootDesktop() startConsole("bios") end
local function login()
    stopAudio(1) U.console=nil page("login")
end
local function pushConsole(text)
    U.console[#U.console+1]=text
    if #U.console>22 then table.remove(U.console,1) end
end
local function consoleEvent(k)
    local mode=U.page
    local ok=k.ok or k.start or k.touch
    if mode=="login" then
        if ok then audioPlay("a2",2,false) desktop() end
        return
    elseif mode=="vm" then
        if k.back or (U.complete and ok) then stopAudio(1) page("sides",8) U.part=1 end
        return
    elseif mode=="bios" and (ok or k.back) then login() return
    elseif mode=="restore" and ok then U.consoleTime=T-100 end
    local list=mode=="restore" and OSData.restore or OSData.boot
    if mode=="bios" and T-U.since<2.1 then return end
    if mode=="bios" and not U.connected then
        U.connected=true U.consoleTime=T
        audioPlay("boot",1,false)
    end
    while U.consoleTime<=T do
        local v=list[U.nextStep]
        if not v then
            if mode=="restore" then
                stopAudio(1) U.console=nil resetVm() G.allowS=false persist() startDDLC(true)
            else login() end
            return
        end
        local text=v[2]
        U.nextStep=U.nextStep+1
        if text=="[CONNECT]" then text="Connection Established"
        elseif text=="[HIT_DEL]" then text="WAIT..."
        elseif text=="[RESTORE_ENVIRONMENT]" then text="Environment database restored."
        elseif text=="[RESTORE_ENTITIES]" then text="4 entities restored." end
        if text~="" then pushConsole(text) end
        U.consoleTime=U.consoleTime+v[1]
        if mode=="bios" and U.nextStep>#list then U.consoleTime=U.consoleTime+1.75 end
    end
end
local function drawConsole()
    local t=T-U.since
    local p=U.page
    if p=="login" then
        cover(Gallery[G.wall][3])
        box(0,0,W,H,0x040d25,178)
        img("os/user icon",411,112,138,138)
        label("root",480,269,"head",33,WHITE,"center")
        local a=math.floor(214+39*math.sin(3*t))
        label("Press X to sign in",480,356,"ui",23,WHITE,"center",650,a)
        label("Metaverse Enterprise Solutions",480,487,"small",16,0xccd6ee,"center")
        return
    end
    box(0,0,W,H,0x020303)
    local col=0xd6d9d4
    local cursor=math.floor(t*2.7)%2==0 and "_" or " "
    if p=="vm" then
        label("Initializing...",22,20,"mono",18,col)
        if t>.5 then label("Connection Established",22,41,"mono",18,col) end
        if t>1.5 then label("Attempting to decode binary data...",22,62,"mono",18,col) end
        if t>2 then
            local length=math.min(math.floor((t-2)*120),#U.output)
            local text=U.output:sub(1,length)
            paragraph(text,22,93,"mono",17,col,911,20,19)
            if t>3.5+#U.output/120 then U.complete=true label("Connection lost."..cursor,22,490,"mono",18,col) end
        end
        return
    end
    if p=="bios" and t<2.1 then
        local tex=Tex["os/mes logo bios 2"]
        if tex then local h=236*tex[4]/tex[3] img("os/mes logo bios 2",686,28,236,h) end
        local row=0
        for _,v in ipairs(OSData.bios) do
            if v[2]=="[HIT_DEL]" then
                label("Press HELP key to enter SETUP",22,491,"mono",18,col)
            elseif v[2]~="" then label(v[2],22,20+row*21,"mono",18,col) row=row+1 end
        end
    else
        local y=22
        for _,s in ipairs(U.console) do
            if s:find("SPINNER") then
                local spin=math.floor(t*16)%4+1
                local str=T>U.consoleTime-1.75 and "Connection Established" or ("|/-\\"):sub(spin,spin)
                s=s:gsub("%[SPINNER%]",str)
            end
            label(s,22,y,"mono",18,col) y=y+22
        end
        label(cursor,22,y,"mono",18,col)
    end
    label("X   Skip",932,505,"ui",16,0xadb4c3,"right")
end

local function filesAt(path)
    local list,map={},{}
    for _,f in ipairs(Files) do
        local name,active=f[1],f[2]==1 or G.flags[f[1]]
        local chr=name:match("^characters/(.-)%.chr$")
        if chr then active=G.chars[chr] end
        if name:sub(1,#path)==path then
            local base=name:sub(#path+1)
            local dir=base:match("^([^/]+)/")
            if dir and not map[dir] then list[#list+1]={name=dir,dir=true} map[dir]=true
            elseif not dir and active and base~="empty" then list[#list+1]={name=base,data=f,character=chr} end
        end
    end
    table.sort(list,function(a,b)
        if a.dir~=b.dir then return a.dir and true or false end
        return a.name:lower()<b.name:lower()
    end)
    return list
end
local function fileOpen(row,del)
    local name,f,c=row.name,row.data,row.character
    if row.dir and not del then U.path=U.path..name.."/" page("files") return end
    if del then
        local allowed=G.p.playthrough~=4 and ((c=="monika" and G.allowM) or (c=="sayori" and G.allowS) or c=="yuri" or c=="natsuki")
        if not allowed then prompt("Access denied. This file is protected.") return end
        prompt("Delete "..name.." from the virtual machine?",function()
            G.chars[c]=nil
            if c=="monika" then
                if G.unlocks.bgm_istillloveyou then unlock("second_delete") end
                if G.p.playthrough==3 then G.p.monika_kill=1 G.p.autoload="ch30_end" end
            end
            persist() U.sel=1 U.offset=0 log("VIRTUAL DELETE "..name)
        end,"Delete","Cancel")
        return
    end
    if name=="reset.sh" then
        if not G.unlocks.game_complete and not G.flags.early then prompt("Elevated access permissions are required to perform this action.") return end
        prompt("Reset this virtual machine?\n\nDDLC story progress and save slots will be reset. Your Plus collection will be kept.",function()
            startConsole("restore")
        end,"Reset","Cancel")
        return
    end
    if f[3]~=0 or f[4]~=0 then
        local _,h,m=walltime()
        local ok=h%12==f[3] and m==f[4]
        log(string.format("TIMED FILE %02d:%02d %s %s",h,m,ok and "OPEN" or "LOCKED",name))
        if not ok then prompt("Unknown error. Please try again later.") return end
    end
    log("VIRTUAL READ "..U.path..name)
    if name=="poemwords.txt" then unlock("poemword_file_open") end
    if name=="project plan.txt" then unlock("project_plan_open") end
    if name=="hxppy thxughts.png" then U.viewPath="files/hidden" U.folderSel=U.sel page("fileimage")
    elseif f[5]~="" then openReader(name,"Files   /   "..U.path,f[5],"files")
    else prompt("Unable to open "..name..". Unknown file type.") end
end
local function backFolder()
    if U.path=="" then toHome() return end
    local prev=U.path:match("([^/]+)/$")
    U.path=U.path:gsub("[^/]+/$","")
    page("files")
    for i,r in ipairs(filesAt(U.path)) do if r.name==prev then U.sel=i end end
end
local function songlist(playing)
    local a={}
    if (playing and U.musicList) or (not playing and U.playlist) then
        for _,id in ipairs(G.playlist) do a[#a+1]=id end
    else
        for i,v in ipairs(Songs) do
            if (available(v[3]) and (v[4]=="" or not available(v[4]))) or (v[5]~="" and available(v[5])) then a[#a+1]=i end
        end
    end
    return a
end
-- Notifications are based on the visible items. A replacement track can
-- be new even when the length of the list stays exactly the same.
local function unviewedArt(i)
    local entry=Gallery[i]
    return entry and entry[4]~="" and available(entry[4]) and not (G.viewed and G.viewed[i])
end
local function sawArt()
    if not unviewedArt(U.sel) then return end
    G.viewed=G.viewed or {} G.viewed[U.sel]=true G.dirty=true U.notices=nil
end
local function collectNotices()
    local gallery,music,sides=0,0,0
    for i=1,#Gallery do if unviewedArt(i) then gallery=gallery+1 end end
    for _,id in ipairs(songlist()) do
        if Songs[id][3]~="" and not (G.heard and G.heard[id]) then music=music+1 end
    end
    for i=1,8 do for part=1,(i<=6 and 2 or 1) do
        if sideOpen(i,part) and not (G.opened and G.opened[2*i+part]) then sides=sides+1 end
    end end
    U.notices={[4]=gallery,[5]=music,[2]=sides}
    return U.notices
end
local function showLibrary(playlist)
    page("music") U.playlist=not not playlist
    if not U.playlist then
        G.heard=G.heard or {}
        for _,id in ipairs(songlist()) do G.heard[id]=true end
        G.dirty=true U.notices=nil
    end
    for index,id in ipairs(songlist()) do if U.music==id then U.sel=index break end end
end
local function playTrack(id,start,keepQueue)
    if not id then return end
    local s=Songs[id]
    if not keepQueue then U.musicList=U.playlist end
    start=clamp(start or 0,0,math.max(0,s[9]-.75))
    local name=s[7][1]
    audioPlay({name,start or 0,0,0},0,false)
    U.music=id U.paused=nil U.musicStart=T U.pos=start or 0
    log("JUKEBOX "..id.." "..name.." "..fmtTime(U.pos))
end
local function playNext(delta)
    if not U.music then U.musicList=U.playlist end
    local list=songlist(true)
    if #list==0 then U.paused=true U.music=nil stopAudio(0) return end
    local idx=0
    for i,id in ipairs(list) do if id==U.music then idx=i end end
    local j=(idx-1+delta)%#list+1
    -- A new variant may replace the playing entry in the All songs list.
    -- Continue from the same position in the album when the old ID is gone.
    if idx==0 and U.music and not U.musicList then
        if delta>0 then
            j=1
            for i,id in ipairs(list) do if id>U.music then j=i break end end
        else
            j=#list
            for i,id in ipairs(list) do if id<U.music then j=i end end
        end
    elseif idx==0 and delta<0 then j=#list end
    if U.page=="music" and U.playlist==U.musicList then U.sel=j end
    playTrack(list[j],nil,true)
end
function musicTick()
    if S and S.queued and T-(S.musicTime or 0)>.55 then
        local _,active=audioState(0)
        if not active then
            local q=S.queued S.queued=nil
            log("QUEUE "..q) sound(q,0)
        end
    end
    if U.music and not U.paused and T-U.musicStart>.6 then
        local t,active=audioState(0)
        U.pos=t
        if active and not G.unlocks.mixtape then
            G.jukeboxTime=(G.jukeboxTime or 0)+clamp(T-(U.lastMusicTick or T),0,.1)
            if G.jukeboxTime>1200 then unlock("mixtape") end
        end
        U.lastMusicTick=T
        local s=Songs[U.music]
        if s[6]~="" and not G.unlocks[s[6]] and t>=s[9]*.30 then
            log("TRACK EVENT "..U.music.." "..string.format("%.3f",t).." of "..s[9])
            unlock(s[6]) U.notices=nil persist()
        end
        if not active then
            if G.loop then playTrack(U.music,nil,true) else playNext(1) end
        end
    end
end
local function toggleTrack()
    if not U.music then return end
    if U.paused then playTrack(U.music,U.pos,true)
    else U.paused=true U.pos=audioState(0) stopAudio(0) log("PAUSE TRACK "..U.music.." "..fmtTime(U.pos)) end
end
local function musicAction(k)
    if k.back then toHome() return end
    if k.tri or k.tap=="tab" then showLibrary(not U.playlist) return end
    if k.start or k.tap=="loop" then G.loop=not G.loop toast(G.loop and "Repeat track" or "Play in order") return end
    if k.l or k.r or k.tap=="prevTrack" or k.tap=="nextTrack" then playNext((k.r or k.tap=="nextTrack") and 1 or -1) return end
    if k.tap=="playTrack" and U.music then toggleTrack() return end
    if k.tap=="seek" and U.music then
        local seconds=clamp((k.x-621)/286,0,1)*Songs[U.music][9]
        if U.paused then U.pos=seconds else playTrack(U.music,seconds,true) end
        return
    end
    local list=songlist()
    if #list==0 then return end
    move(k,#list)
    local id=list[U.sel]
    if k.sq then
        for i,x in ipairs(G.playlist) do if x==id then
            table.remove(G.playlist,i) U.sel=math.max(1,U.sel-1) toast("Removed from playlist") persist() return
        end end
        G.playlist[#G.playlist+1]=id toast("Added to playlist") persist()
    elseif k.ok then
        if id==U.music then toggleTrack() else playTrack(id) end
    elseif U.music and (k.left or k.right) then playTrack(U.music,math.max(0,U.pos+(k.left and -10 or 10)),true) end
end
local function galleryMove(delta)
    for i=1,#Gallery do
        U.sel=(U.sel-1+delta)%#Gallery+1
        if available(Gallery[U.sel][4]) then break end
    end
    U.panx=0 U.pany=0 U.zoom=false
    sawArt()
end
local function runVM()
    unlock("testvm_open") startConsole("vm")
end
local function closeBox(cancel)
    local a=U.drag
    if not cancel and a and math.abs(a[1]-a[3])>5 and math.abs(a[2]-a[4])>5 then
        G.boxes=(G.boxes or 0)+1 G.dirty=true log("DESKTOP BOX "..G.boxes)
        if G.boxes>=50 then unlock("draw_boxes") end
    end
    U.drag=nil U.dragKeys=nil
end
local function drawBoxInput(k)
    if k.touch and k.x>=310 and k.y<490 then
        U.drag={k.x,k.y,k.x,k.y} U.dragKeys=nil
    elseif k.sq and not U.drag then
        U.drag={633,244,633,244} U.dragKeys=true return true
    end
    local a=U.drag
    if not a then return false end
    if U.dragKeys then
        if k.back or k.ok or k.sq then closeBox(k.back) return true end
        a[3]=clamp(a[3]+(k.left and -28 or k.right and 28 or 0),310,959)
        a[4]=clamp(a[4]+(k.up and -24 or k.down and 24 or 0),0,489)
    elseif k.x>=0 and G.settings.touch then
        a[3]=clamp(k.x,310,959) a[4]=clamp(k.y,0,489)
    else closeBox(false) end
    return true
end
function desktopInput(k)
    local p=U.page
    if p=="desktop" then
        if U.music and not U.drag then
            if k.l or k.tap=="prevTrack" then playNext(-1) return end
            if k.r or k.tap=="nextTrack" then playNext(1) return end
            if k.left or k.tap=="playTrack" then toggleTrack() return end
            if k.right or k.tap=="nowPlaying" then
                U.home=5 showLibrary(U.musicList)
                return
            end
        end
        if drawBoxInput(k) then return end
        if k.tri or k.tap=="awards" then U.home=U.sel page("awards") return end
        move(k,#apps,1,true)
        if k.start then U.sel=1 k.ok=true end
        if k.ok then
            local i=U.sel U.home=i
            if i==1 then U.music=nil stopAudio(0) startDDLC(true)
            elseif i==2 then
                page("sides") U.part=1
                G.opened=G.opened or {}
                for j=1,8 do for part=1,(j<=6 and 2 or 1) do
                    if sideOpen(j,part) then G.opened[2*j+part]=true end
                end end
                G.dirty=true U.notices=nil
            elseif i==3 then U.path="" page("files")
            elseif i==4 then page("gallery")
            elseif i==5 then showLibrary(false)
            elseif i==6 then page("mail")
            elseif i==7 then settingsFrom("desktop")
            elseif i==8 then askExit() end
        end
    elseif p=="awards" then
        if k.back then toHome() return end
        move(k,#Awards)
        if k.l or k.r then U.sel=clamp(U.sel+(k.l and -9 or 9),1,#Awards) end
        if k.ok then
            local a=Awards[U.sel]
            if available(a[1]) then prompt("Earned on this Vita\n\n"..loc(a[2]))
            else prompt("This achievement is still locked.") end
        end
    elseif p=="sides" then
        if k.back then toHome() return end
        local limit=sideOpen(8,1) and 8 or 7
        move(k,limit)
        if k.left or k.right or k.sq then U.part=U.part==1 and 2 or 1 end
        if k.tap=="part1" then U.part=1 k.ok=true elseif k.tap=="part2" then U.part=2 k.ok=true end
        if U.sel>6 then U.part=1 end
        if k.ok then
            if not sideOpen(U.sel,U.part) then
                prompt(U.part==2 and "Complete Part 1 of this story first." or U.sel==7 and "Complete the six Side Stories to unlock Equals." or "Write poems for different club members in DDLC to unlock Side Stories.") return
            end
            if U.sel==8 then runVM() return end
            U.music=nil
            beginStory(Sides[U.sel][1+U.part],true)
        end
    elseif p=="files" then
        local list=filesAt(U.path)
        if k.back then backFolder()
        elseif #list>0 then move(k,#list)
            if k.ok or k.sq then fileOpen(list[U.sel],k.sq) end
        end
    elseif p=="reader" then
        local r=U.reader
        if k.back or (r.transcript and (k.select or (k.ok and U.offset>=r.max))) then
            if r.from=="story" then backStory() else page(r.from,r.sel) end
        else
            local step=(r.count or 14)-1
            local nextPage=k.r or k.tap=="nextPage" or (r.transcript and k.ok)
            local prevPage=k.l or k.tap=="prevPage"
            U.offset=clamp(U.offset+(k.down and 1 or k.up and -1 or nextPage and step or prevPage and -step or 0),0,r.max or 0)
        end
    elseif p=="fileimage" then if k.back or k.ok then page("files",U.folderSel) end
    elseif p=="mail" then
        if k.back then toHome() return end
        local list=mailList()
        if #list>0 then move(k,#list)
            if k.ok then
                local id=list[U.sel] local m=Mail[id]
                G.mail[id]=true if m[4]=="email_3" then unlock("email3_read") end
                persist() openReader(m[1],m[2],m[3],"mail")
            end
        end
    elseif p=="music" then musicAction(k)
    elseif p=="gallery" then
        if k.back then toHome() return end
        move(k,#Gallery,5)
        if k.l or k.r then U.sel=clamp(U.sel+(k.l and -15 or 15),1,#Gallery) end
        if k.select or k.tap=="transcript" then
            if available(Gallery[U.sel][4]) and galleryTranscript(Gallery[U.sel]) then
                sawArt() readGallery(Gallery[U.sel]) return
            end
        end
        if k.ok then
            if available(Gallery[U.sel][4]) then sawArt() page("art",U.sel) U.zoom=false U.panx=0 U.pany=0
            else prompt(Gallery[U.sel][5]~="" and loc(Gallery[U.sel][5]) or "This picture has not been unlocked.") end
        end
    elseif p=="art" then
        if k.back then page("gallery",U.sel)
        elseif k.select then readGallery(Gallery[U.sel])
        elseif k.sq then G.wall=U.sel unlock("change_wallpaper") persist() toast("Desktop wallpaper updated")
        elseif k.tri then prompt(Gallery[U.sel][6]~="" and loc(Gallery[U.sel][6]) or galleryTitle(Gallery[U.sel]))
        elseif k.ok or k.touch then U.zoom=not U.zoom U.panx=0 U.pany=0
        elseif k.l or k.r then galleryMove(k.l and -1 or 1)
        elseif U.zoom then
            U.panx=clamp(U.panx+(k.left and 90 or k.right and -90 or 0),-480,480)
            U.pany=clamp(U.pany+(k.up and 55 or k.down and -55 or 0),-270,270)
        elseif k.left or k.right then galleryMove(k.left and -1 or 1) end
    elseif p=="vm" or p=="restore" or p=="bios" or p=="login" then consoleEvent(k) end
end
function fmtTime(seconds)
    return string.format("%d:%02d",math.floor(seconds/60),math.floor(seconds)%60)
end
local function drawMusic()
    local list=songlist()
    local id=U.music or list[U.sel]
    osWindow("Music",G.loop and "Repeat track" or "Play in order","X  Play / Pause     Square  Playlist +/-     L / R  Track     Start  Repeat     Left / Right  Seek")
    osRow("tab",U.playlist and "Playlist" or "All songs","Triangle   Switch",27,82,553,44,true)
    local offset=scrollStart(#list,8)
    for i=1,8 do
        local n=i+offset local item=list[n]
        if item then
            local title=Songs[item]
            local mark=""
            for _,x in ipairs(G.playlist) do if x==item then mark="+  " end end
            if U.music==item then mark=U.paused and "II  " or ">  " end
            osRow(n,mark..title[1],fmtTime(title[9]),27,132+(i-1)*44,553,43,n==U.sel)
        end
    end
    if #list==0 then label("Use Square in All songs to add music.",47,160,"ui",19,BLUE) end
    bar(586,132,5,349,offset,#list,8)
    if id then
        local s=Songs[id]
        img("jukebox_images/"..s[8],654,102,220,220)
        label(s[1],765,343,"head",23,NAVY,"center",335)
        label(s[2],765,379,"ui",19,BLUE,"center",330)
        local pos=U.music and U.pos or 0
        box(621,427,286,6,0xc0cce2) box(621,427,286*clamp(pos/math.max(1,s[9]),0,1),6,ROSE)
        label(fmtTime(pos),621,443,"small",16,NAVY) label(fmtTime(s[9]),908,443,"small",16,NAVY,"right")
        label(U.paused and "Paused" or U.music and "Now playing" or "Ready",765,443,"ui",17,ROSE,"center")
        if U.music then
            hit("seek",616,407,300,42)
            hit("playTrack",653,101,224,225)
            hit("playTrack",684,443,161,42)
        end
    end
end
local function drawMiniPlayer()
    local s=Songs[U.music]
    local pos=U.pos or 0
    box(379,333,556,136,0x040d25,72)
    box(375,329,556,136,NAVY,244)
    img("jukebox_images/"..s[8],391,345,104,104)
    label(s[1],511,345,"head",20,WHITE,nil,394)
    label(s[2],511,374,"ui",16,0xd0dcef,nil,240)
    label(fmtTime(pos).."  /  "..fmtTime(s[9]),911,374,"ui",16,0xd0dcef,"right",143)
    box(511,399,401,4,0x516284)
    box(511,399,401*clamp(pos/math.max(s[9],1),0,1),4,PINK)
    hit("nowPlaying",375,329,556,80)
    hit("nowPlaying",375,409,131,55)
    local keys={"prevTrack","playTrack","nextTrack"}
    for i,caption in ipairs({"L   Previous",U.paused and "Left   Play" or "Left   Pause","R   Next"}) do
        local x=511+136*(i-1)
        box(x,412,129,38,i==2 and PINK or 0x344c73)
        label(caption,x+64,421,"ui",16,i==2 and NAVY or WHITE,"center",118)
        hit(keys[i],x,408,129,55)
    end
end
function drawDesktop()
    local p=U.page
    if p=="desktop" then
        cover(Gallery[G.wall][3])
        box(0,0,310,490,NAVY,230)
        img("os/user icon",28,24,44,44) label("root",88,23,"head",24)
        label(persistentText(562):gsub("%[#%]",str(completion())),88,51,"small",16,0xccd6ee,nil,208)
        hit("awards",0,0,310,88)
        local _,unread=mailList()
        local notices=U.notices or collectNotices()
        for i,name in ipairs(apps) do
            local y=91+48*(i-1)
            if i==U.sel then box(0,y,310,48,0x5577a6,230) box(0,y,5,48,PINK) end
            img("os/"..icons[i].." icon",33,y+7,34,34)
            local count=i==6 and unread or notices[i] or 0
            label(loc(name),86,y+12,"ui",22,WHITE,nil,count>0 and 161 or 215)
            if count>0 then
                box(254,y+11,40,26,PINK)
                label(tostring(count),274,y+14,"head",17,NAVY,"center")
            end
            hit(i,0,y,310,48)
        end
        if U.music and not U.drag then drawMiniPlayer() end
        if U.drag then
            local x1,y1,x2,y2=table.unpack(U.drag)
            local x,y,w,h=math.min(x1,x2),math.min(y1,y2),math.abs(x2-x1),math.abs(y2-y1)
            if w>3 and h>3 then box(x,y,w,h,0x6698dd,74) border(x,y,w,h,0xaecaf6,1) end
            if U.dragKeys then
                box(x2-8,y2-1,17,3,NAVY) box(x2-1,y2-8,3,17,NAVY)
                box(x2-7,y2,15,1,WHITE) box(x2,y2-7,1,15,WHITE)
            end
        end
        box(0,490,W,54,0x101b33,240)
        img("os/mes logo button color",19,499,47,37)
        label(U.music and "Right   Open music" or "Metaverse Enterprise Solutions",80,508,"ui",18,WHITE,nil,302)
        local stamp=walltime()
        label(stamp:sub(-5),932,506,"ui",20,WHITE,"right")
        label(U.dragKeys and "D-pad  Resize     X  Finish     O  Cancel" or "X  Open    Start  DDLC    Square  Box    Triangle  Awards",839,508,"ui",16,0xc3cae0,"right",430)
    elseif p=="awards" then
        local count=0
        for _,a in ipairs(Awards) do if available(a[1]) then count=count+1 end end
        osWindow(loc("Achievements"),count.."  /  "..#Awards,"Up / Down  Select     L / R  Page     X  Details")
        local off=scrollStart(#Awards,9)
        for i=1,9 do
            local n=i+off local a=Awards[n]
            if a then
                local earned=available(a[1])
                osRow(n,string.format("%02d    ",n)..(earned and loc(a[2]) or "???"),earned and "Earned" or "Locked",35,81+45*(i-1),884,44,n==U.sel)
            end
        end
        bar(927,81,5,405,off,#Awards,9)
    elseif p=="sides" then
        osWindow(loc("Side Stories"),"DDLC Plus!","Up / Down  Story        Left / Right  Part        X  Play")
        local limit=sideOpen(8,1) and 8 or 7
        for i=1,limit do
            local s=Sides[i]
            osRow(i,loc(s[1]),sideOpen(i,1) and "" or "Locked",29,89+(i-1)*49,346,48,U.sel==i)
        end
        local entry=Sides[U.sel]
        local key=entry[1]:lower():gsub("-"," "):gsub("test vm","testvm")
        local visible=sideOpen(U.sel,1)
        img("os/"..key..(visible and "" or "_g"),421,87,466,270)
        if not visible then box(421,87,466,270,NAVY,110) label("Locked",654,209,"head",28,WHITE,"center") end
        label(loc(entry[1]),654,373,"head",26,NAVY,"center",460)
        for j=1,U.sel>6 and 1 or 2 do
            local x=U.sel>6 and 552 or 428+235*(j-1)
            osRow("part"..j,loc(U.sel>6 and "Open" or "Part "..j),sideOpen(U.sel,j) and loc("Play") or "Locked",x,416,215,52,U.part==j)
        end
    elseif p=="files" then
        local rows=filesAt(U.path)
        osWindow("Files","/ "..U.path,"X  Open      Square  Delete character file")
        local o=scrollStart(#rows,9)
        for i=1,9 do local r=rows[i+o]
            if r then osRow(i+o,(r.dir and "[ + ]    " or "           ")..r.name,r.dir and "Folder" or r.character and "Character" or r.name:match("%.txt$") and "Text" or "File",35,81+45*(i-1),884,44,i+o==U.sel) end
        end
        bar(927,81,5,405,o,#rows,9)
        if #rows==0 then label("This folder is empty.",480,248,"ui",22,BLUE,"center") end
    elseif p=="mail" then
        local list,unread=mailList()
        osWindow("Mail",unread.." unread","X  Read message")
        if #list==0 then label("Your inbox is empty.",480,249,"head",26,BLUE,"center") end
        for i,id in ipairs(list) do local m=Mail[id] osRow(i,(not G.mail[id] and "•   " or "")..loc(m[1]),m[2],30,81+(i-1)*45,900,44,i==U.sel) end
    elseif p=="reader" then
        local r=U.reader
        local size=r.transcript and 23 or 20
        local lh=r.transcript and 30 or 26
        r.count=r.transcript and 12 or 14
        if not r.lines then r.lines=wrap(r.body,"ui",size,850) end
        r.max=math.max(0,#r.lines-r.count)
        local hint="Up / Down  Scroll      L / R  Page"
        if r.transcript then hint=hint..(U.offset>=r.max and "      X  Close" or "      X  Next page") end
        osWindow(r.title,r.sub,hint)
        box(25,82,909,403,WHITE)
        local n=paragraph(r.lines,47,96,"ui",size,NAVY,850,lh,r.count,U.offset)
        bar(915,96,6,373,U.offset,n,r.count)
        if r.max>0 then
            label((U.offset+1).." - "..math.min(U.offset+r.count,n).." / "..n,792,513,"small",16,WHITE,"right",202)
            hit("prevPage",25,82,909,196)
            hit("nextPage",25,278,909,207)
        end
    elseif p=="fileimage" then
        osWindow("hxppy thxughts.png","Files","X  Close")
        img(U.viewPath,252,89,456,386)
    elseif p=="music" then drawMusic()
    elseif p=="gallery" then
        local e=Gallery[U.sel]
        osWindow(loc("Pictures").."   /   "..loc(e[2]),U.sel.." of "..#Gallery,"X  View     L / R  Page     In viewer     Square  Wallpaper     Triangle  Info     X  Zoom")
        local row=math.floor((U.sel-1)/5)
        U.offset=clamp(U.offset,math.max(0,row-2),row)
        for j=1,15 do local i=j+5*U.offset local a=Gallery[i]
            if a then
                local x,y=32+181*((j-1)%5),87+111*math.floor((j-1)/5)
                box(x,y,167,94,0xced5e5)
                if available(a[4]) then
                    img("th/"..i,x+1,y+1,165,92)
                    if unviewedArt(i) then
                        box(x+122,y+5,40,20,ROSE)
                        label("NEW",x+142,y+7,"head",13,WHITE,"center")
                    end
                else
                    border(x+74,y+29,18,23,0x8798ba,4)
                    box(x+69,y+41,28,21,0x8798ba) box(x+81,y+48,4,8,0xced5e5)
                end
                if i==U.sel then border(x-5,y-5,177,104,ROSE,4) end
                hit(i,x,y,167,94)
            end
        end
        local unlocked=available(e[4])
        local read=unlocked and galleryTranscript(e)
        label(unlocked and galleryTitle(e) or loc("Locked"),31,430,"head",23,NAVY,nil,read and 660 or 880)
        label(loc(unlocked and e[6] or e[5]),32,463,"small",17,BLUE,nil,read and 660 or 880)
        if read then
            box(718,429,205,47,BLUE)
            label("Select   Read text",820,443,"head",18,WHITE,"center",192)
            hit("transcript",714,419,214,72)
        end
        bar(937,81,5,331,U.offset,math.ceil(#Gallery/5),3)
    elseif p=="art" then
        local a=Gallery[U.sel]
        if U.zoom then img(a[3],-480+U.panx,-268+U.pany,1920,1080) else cover(a[3]) end
    elseif p=="vm" or p=="restore" or p=="bios" or p=="login" then drawConsole() end
end
