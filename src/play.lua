local centers={["11"]=480,["21"]=300,["22"]=660,["31"]=180,["32"]=480,["33"]=780,["41"]=150,["42"]=370,["43"]=590,["44"]=810}
local isChar={sayori=true,natsuki=true,yuri=true,monika=true,nf1=true,nf2=true,stab_censor=true}
local function cx(tr) return centers[tr:match("(%d%d)$") or ""] or 480 end
local function actor(p)
    local tr=p.tr
    local name=p.name
    local v=p.variant~="" and p.variant or "1"
    if name=="yuri" and v=="oneeye" then v="oneeye_base" end
    if name=="yuri" and v=="stab_6" then v="stab_6_base" end
    local list=Images[name.." "..v] or Images[name.." 1a"] or Images[name.." 1"]
    if not list then return end
    local t=clamp((T-p.since)*4,0,1)
    local f=tr:sub(1,1)
    if f=="i" or U.fast then t=1 end
    local step=1-(1-t)^3
    local x=cx(tr)
    local scale=f=="f" and 1.05 or 1
    local y=f=="s" and 574 or 558
    if f=="h" then y=y-22*math.sin(math.pi*t) end
    if f=="d" then y=y+24 end
    if f=="l" then x=x-(1-step)*520 elseif f=="r" then x=x+(1-step)*520
    elseif p.prev then x=x*step+cx(p.prev)*(1-step) end
    if p.prev and p.prev:sub(1,1)=="f" then scale=scale*step+1.05*(1-step)
    else scale=1+(scale-1)*step end
    local size=576*scale
    local opacity=p.prev and 255 or step*255
    for _,a in ipairs(list) do
        img(a[1],x-size*.5+a[2]*size/960,y-size+a[3]*size/960,size,size,opacity)
    end
    if name=="yuri" and p.variant=="oneeye" then img("yuri/eyesfull",x-size*.5,y-size,size,size) end
end
local function sceneImage(key,alpha,tm)
    if key=="black" or key=="white" or key=="darkred" then box(0,0,W,H,key=="black" and 0 or key=="white" and WHITE or 0x640018,alpha) return end
    if key=="music_room" then key="bg pmusicroom" end
    if key=="n_cg1b" then key="n_cg1bimg" end
    if key=="bsod" then cover("bg/bsod") return end
    if key=="end" then box(0,0,W,H,0) label("END",480,234,"mono",51,WHITE,"center") return end
    if key=="noise" then cover("bg/noise"..(math.floor(T*10)%4+1),G.settings.censor and 12 or 68) return end
    if key=="y_kill" then
        local n=G.p.yuri_kill or 0
        local day=n<480 and 1 or n<960 and 2 or 3
        local light=({"a","b","c"})[1+(n//160)%3]
        cover("cg/y_kill/yk"..day..light) return
    end
    if key=="poem_special5" and T-S.time>8 then key="poem_special5b" end
    if key=="poem_special5b" then cover("poem_special/poem_special5b") return end
    local images=Images[key] or Images[key:gsub(" ","_")] or Images[key:gsub("_zoom$","")]
    if not images then return end
    for _,a in ipairs(images) do
        local n=a[1] local p=Tex[n]
        if p then
            local r=p[3]/p[4]
            if key:match("highlight") then alpha=135+70*math.sin(T*2) end
            if math.abs(r-960/540)<.04 then
                local s=key:find("_zoom") and math.min(1.15,1+(tm or 0)*.018) or 1
                img(n,480-480*s,272-270*s,960*s,540*s,alpha)
            elseif r<.55 and key:find("s_kill") then
                img(n,410,2,p[3],p[4],alpha)
            else
                local h=math.min(544,p[4]) local w=h*r
                img(n,480-w/2,272-h/2,w,h,alpha)
            end
        end
    end
end
local spoken={9.35,12.75,14.95,21.55,26.05,28.45,31.45,35.45}
local lyricTimes={10.30,11.4,13.7,19.3,20.55,22.9,27.9,32.3,36.8,41.2,42.7}
local function preCredits()
    box(0,0,W,H,0)
    if S.creditSong then
        local t=T-S.creditSong
        for i,k in ipairs(lyricTimes) do
            local row=i<=3 and 1 or i<=6 and 2 or i-4
            local dy=90+row*49
            local s=persistentText(i+59):gsub("^ ","")
            if i==2 or i==3 or i==5 or i==6 then s=" "..s end
            local begin=i<=3 and 1 or i<=6 and 4 or i
            local finish=i<=3 and 3 or i<=6 and 6 or i
            local x=480
            for j=begin,finish do
                local len=width(persistentText(j+59):gsub("^ ",""),"m1",32)+(j>begin and width(" ","m1",32) or 0)
                x=x+((j<i) and .5 or -.5)*len
            end
            if t>=k and t<49.95 then
                local n=utf8.len(s) or #s
                label(utfcut(s,round(n*clamp((t-k)/math.max(.6,(lyricTimes[i+1] or 46)-k-.15),0,1))),x,dy,"m1",32,WHITE,nil,890,255*clamp((49.95-t)/1.8,0,1))
            end
        end
    else
        local t=T-S.credits
        if t<9.3 then
            local n=G.settings.censor and 1 or 1+math.floor(t*4.5)%4
            cover("bg/end-glitch"..n,math.min(210,t*280,(9.35-t)*90))
            if not G.settings.censor then
                cover("bg/noise"..(math.floor(t*13)%4+1),clamp((9.3-t)*10,0,61))
            end
        end
        for j,k in ipairs(spoken) do
            if t>=k and t<(spoken[j+1] or 41) then
                local lines=wrap(persistentText(j+538),"ui",25,805)
                paragraph(lines,480,422-(#lines-1)*15,"ui",25,WHITE,815,30,4,0,"center")
            end
        end
    end
end
local function rollText(rows,x,t,period,plus)
    local count=#rows
    local h=count<=3 and 47 or count<=11 and 32 or 25
    local size=h==47 and 29 or h==32 and 22 or 18
    local height=h*count
    local y=height<=451 and 265-height/2 or 49-(height-435)*clamp((t-.75)/(period-1.6),0,1)
    local opacity=clamp(math.min(t,period-t)*2.8,0,1)
    x=x+(1-opacity)*(x<480 and -30 or 30)
    for i,r in ipairs(rows) do
        local dy=y+(i-1)*h
        if dy>5 and dy<517 then
            local alpha=opacity*clamp(math.min(dy-5,517-dy)/37,0,1)
            local title=r[2]~=0 and r[1]~="[player name]" and not (count<=3 and i>1)
            local color=title and (plus and 0xc34685 or 0xff9ecb) or plus and INK or WHITE
            local str=r[1]=="[player name]" and G.p.playername or r[1]
            label(str,x,dy,title and "ui" or "head",size,color,"center",426,alpha*255)
        end
    end
end
local function credits()
    local plus=S.plus
    local elapsed=plus and T-S.credits or T-(S.roll or S.credits)
    if not plus and not S.roll then preCredits() return end
    if plus and elapsed<18.9 then
        local back={"club","corridor","residential","epilogue"}
        local i=math.min(4,math.floor(elapsed/4.7)+1)
        local k=clamp((elapsed-(i-1)*4.7)*.4,0,1)
        box(0,0,W,H,0)
        if i>1 then cover("plus_credits/"..back[i-1]) end
        cover("plus_credits/"..back[i],k*255)
        if elapsed>14.1 then box(0,0,W,H,WHITE,clamp((elapsed-14.1)*70,0,255)) end
        return
    end
    local t=plus and elapsed-18.9 or elapsed
    local period=plus and 9.6 or 10.1
    local n=math.floor(t/period)+1
    local part=t%period
    box(0,0,W,H,plus and WHITE or 0x09070a)
    if n>12 then
        local k=t-12*period
        if plus and k>5 then cover("plus_credits/epilogue",clamp((k-5)*280,0,255))
        else
            local logo=plus and "plus_credits/teamsalvatologo" or "plus_credits/teamsalvatologo_white"
            local tex=Tex[logo]
            if tex then local h=425*tex[4]/tex[3] img(logo,267,272-h/2,425,h,clamp(k*300,0,255)) end
        end
        if plus and k>10 then box(0,0,W,H,0,clamp((k-10)*115,0,255)) end
        return
    end
    local left=(n%2==0)
    local x=left and 237 or 723
    local fade=clamp(math.min(part,period-part)*1.8,0,1)
    local ax=x+(1-fade)*(left and -52 or 52)
    if plus then
        local item=Images["pluscredits_cg"..n]
        if item then
            local key=item[1][1] local image=Tex[key]
            if image then
                local w=455 local h=w*image[4]/image[3]
                if h>522 then w=w*522/h h=522 end
                img(key,ax-w*.5,272-h*.5,w,h,fade*255)
            end
        end
    elseif n<=10 then
        local seen=truth(G.p.clear[n]) or truth(G.p.clearall)
        if S.lastSlide~=n then S.lastSlide=n uiSound("page_turn") end
        local key="cg/credits/cred"..n..(seen and "" or "b")
        local w=438 local h=246
        box(ax-w/2-5,137,w+10,h+10,WHITE,fade*255)
        img(key,ax-w/2,142,w,h,fade*255)
        if part>period-2.7 and not truth(G.p.clearall) then
            local a=clamp((part-period+2.7)*2,0,1)
            box(ax-w/2-6,136,(w+12)*a,h+12,0x09070a)
            label("Image not found",ax,254,"mono",18,0xaaaaaa,"center",390,fade*255*a)
            label("> deleting image "..n.."...",ax,416,"mono",14,WHITE,"center",418,fade*255)
        end
    else
        img("gui/logo",ax-142,127,284,284,fade*255)
    end
    rollText(plus and CreditRoll.Plus[n] or CreditRoll.Base[n],960-x,part,period,plus)
end

function drawStage()
    box(0,0,W,H,0)
    if S.credits and (S.b=="credits" or S.b=="credits2" or S.b:find("^pluscredits")) then credits() return end
    sceneImage(S.bg)
    for _,p in ipairs(S.layers) do
        local name=p.name local elapsed=T-p.since
        if isChar[name] then actor(p)
        elseif name=="console_bg" then box(15,4,577,175,0x111217,232)
        elseif p.content and name:find("^console") then
            paragraph(p.content,29,25,"mono",14,WHITE,553,18,8)
        elseif name~="bg" and not name:find("_sticker") then
            local key=p.variant=="" and name or name.." "..p.variant
            local opacity=255
            if p.tr=="cgfade" then opacity=255*clamp(elapsed*3,0,1) end
            if name=="white" and elapsed>1 and S.state=="line" then opacity=0 end
            if name=="black" and (S.state=="line" and elapsed>1 and #S.layers>2) then opacity=0 end
            sceneImage(key,opacity,elapsed)
        end
    end
    if S.fx>T and not G.settings.censor then
        local t=math.floor(T*24)
        for i=1,10 do box((i*97+t*29)%640,(i*431+t*73)%540,365,2+(i*4)%19,i%2==0 and 0x800e41 or 0x060817,145) end
    end
    if S.slide>T then
        local a=(S.slide-T)/.35
        if (S.transition or ""):find("wipe") then box(0,0,960*a,544,0xffc7e4,177)
        else box(0,0,960,544,0,a*205) end
    end
end
local quick={"History","Skip","Auto","Save","Load","Settings","Menu"}
function dialogueRows(line)
    if not U.layout or U.layout.key~=line then
        local size=22
        local r=wrap(line,"say",size,746)
        while #r>4 and size>16 do size=size-1 r=wrap(line,"say",size,746) end
        local lh=math.min(26,math.floor(106/#r))
        U.layout={key=line,size=size,rows=r,lh=lh}
    end
    return U.layout
end
local function drawText()
    if U.hidden or not S.line then return end
    local monika=G.p.playthrough==3 and not S.side
    local color=G.settings.contrast and 0x291e34 or PINK
    img(monika and "gui/textbox_monika" or "gui/textbox",73,383,814,157,monika and 255 or 226)
    if G.settings.contrast then box(77,387,806,149,color,234) end
    if S.speaker~="" then
        local w=clamp(width(S.speaker,"round",24)+49,158,310)
        img("gui/namebox",104,347,w,39)
        label(S.speaker,104+w/2,354,"round",24,WHITE,"center",w-12)
    end
    local layout=dialogueRows(S.line)
    local left=math.floor(S.progress or 0)
    if left>=(utf8.len(S.line) or #S.line) then left=math.huge end
    local dark=S.v.style.say_dialogue=="edited"
    for i,r in ipairs(layout.rows) do
        if left<=0 then break end
        label(left>=#r and r or utfcut(r,left),106,398+(i-1)*layout.lh,dark and "dark" or "say",layout.size,dark and (G.settings.contrast and 0xffc7e4 or 0) or WHITE,nil,750)
        left=left-(utf8.len(r) or 0)-1
    end
    if S.progress>=(utf8.len(S.line) or 0) then
        img("gui/ctc",842,499+3*math.sin(T*5),22,20)
    end
    if S.v.quick_menu~=0 then
        for i,v in ipairs(quick) do
            local active=(i==3 and U.auto) or (i==2 and U.skip)
            local x=230+(i-1)*83
            label(loc(v),x,512,"ui",17,active and WHITE or (monika or G.settings.contrast) and PALE or 0x763352,"center",78)
            hit("q"..i,x-41,498,82,45)
        end
    end
    if U.fast or U.auto then
        box(0,19,129,34,INK,172) label(U.fast and "Skipping >>" or "Auto",63,26,"ui",18,WHITE,"center")
    end
end
local function drawChoices()
    local list=S.choices or {{"Natsuki."},{"Yuri."}}
    local stride=math.min(65,math.floor(488/#list))
    local bh=math.min(49,stride-5)
    local y=math.max(25,230-#list*32)
    local shake=clamp(S.v.menu_clicked or 0,0,9)
    for i,p in ipairs(list) do
        local x=480+math.sin(T*24+i)*shake
        local w=clamp(width(p[1],"dark",22)+100,475,805)
        local on=U.sel==i and not S.fake
        local dy=y+(i-1)*stride
        box(x-w/2,dy,w,bh,on and 0xff9dc8 or WHITE)
        border(x-w/2,dy,w,bh,on and ROSE or 0xffaed5,4)
        label(p[1],x,dy+(bh-23)*.5,"dark",22,INK,"center",w-32)
        hit(i,x-w/2,dy,w,bh)
    end
end
local function drawPoetry()
    local g=S.game
    img((g.corrupt or G.p.playthrough==3) and "bg/notebook-glitch" or "bg/notebook",-151,0,1460,544)
    label("Poem",414,46,"pen",35,INK)
    label((G.p.playthrough==2 and S.v.chapter==2 and string.rep("1",g.turn) or tostring(g.turn)).." / 20",845,46,"pen",33,INK,"right",230)
    for i=1,10 do
        local x=348+254*((i-1)//5) local y=114+67*((i-1)%5)
        if i==U.sel then box(x,y,239,51,PINK,147) border(x,y,239,51,ROSE,2) end
        label(poemWord(i),x+118,y+10,"pen",31,i==U.sel and 0x882c58 or INK,"center",224)
        hit(i,x,y,239,55)
    end
    local cast=G.p.playthrough==3 and {{4,109,"m"}} or G.p.playthrough==0 and {{1,6,"s"},{2,112,"n"},{3,216,"y"}} or {{2,68,"n"},{3,183,S.v.chapter==2 and "y_cut" or "y"}}
    if g.corrupt then cast={{3,121,"y"}} end
    if not g.corrupt and G.p.playthrough==2 and g.last==4 and T-g.bounce<.48 then cast[#cast+1]={4,7,"m"} end
    for _,a in ipairs(cast) do
        local jump=g.last==a[1] and clamp((T-g.bounce)*2.1,0,1) or 1
        local move=math.sin(jump*math.pi)*79
        local key=a[3]=="y_cut" and "y_sticker_cut" or a[3].."_sticker"
        local texture="gui/"..key.."_"..(jump<1 and 2 or 1)
        if a[1]==3 and g.corrupt then texture="gui/y_sticker_1_broken" end
        if a[1]==3 and g.broken and jump<1 then texture="gui/y_sticker_2g" end
        local p=Tex[texture]
        if p then img(texture,a[2],370-move+3*math.sin(2*T+a[1]),112,112*p[4]/p[3]) end
    end
    label("Choose a word",612,478,"pen",25,0x80415c,"center")
end
local function poemLayout()
    local p=Poems[S.paper]
    if not p then return nil end
    if not U.paper or U.paper.key~=S.paper then
        local font=({sayori="s1",yuri="y1",natsuki="n1",monika="m1"})[p[1]]
        local size=({sayori=26,yuri=29,natsuki=24,monika=27})[p[1]]
        if S.paper=="poem_y22" or S.paper=="poem_y23" then font="y2" size=25 end
        local ids=PoemTextKeys[S.paper]
        if wideLanguage() then size=23 end
        local rows=wrap(loc(p[3],ids[2]),font,size,544)
        local lh=math.floor(size*1.14) local count=math.floor(396/lh)
        U.paper={key=S.paper,rows=rows,max=math.max(0,#rows-count),count=count,lh=lh,font=font,size=size,title=loc(p[2],ids[1])}
    end
    return U.paper
end
local function drawPaper()
    local l=poemLayout()
    if not l then return end
    box(0,0,W,H,0x1e1323,148)
    local bg="bg/poem"
    if type(S.paperBg)=="string" and S.paperBg:find("^bg/poem") then bg=S.paperBg:gsub("%.jpg$","") end
    if S.paper=="poem_pm1" then bg="bg/poem_pm1" end
    img(bg,166,2,628,540)
    local color=0x291e22
    label(l.title,202,25,l.font,l.size+5,color,nil,539)
    paragraph(l.rows,202,75,l.font,l.size,color,544,l.lh,l.count,S.scroll)
    bar(770,68,5,411,S.scroll,#l.rows,l.count)
    label(S.scroll<l.max and "Down  Scroll     X  Next page" or "X  Continue",753,500,"ui",17,INK,"right")
    hit("paperUp",167,0,620,205) hit("paperDown",167,266,620,278)
end
function drawStory()
    if not S then return end
    drawStage()
    if S.state=="line" or S.state=="choice" and S.window then drawText() end
    if S.fake then drawChoices() end
    if S.state=="choice" then drawChoices()
    elseif S.state=="poetry" then drawPoetry()
    elseif S.state=="paper" then drawPaper()
    elseif S.state=="dialog" or S.state=="confirm" then
        local confirm=S.state=="confirm"
        modal(S.message,confirm and "Yes" or "OK",confirm and "No" or nil,U.sel)
    elseif S.state=="still" then label("X  Continue",934,510,"ui",17,ROSE,"right")
    end
end
local function clickQuick(i)
    if i==1 then openHistory()
    elseif i==2 then if not interruptMonologue() then U.skip=not U.skip U.auto=false end
    elseif i==3 then U.auto=not U.auto U.skip=false
    elseif i==4 or i==5 then
        if G.p.playthrough==3 and not S.side then toast("Unavailable in this scene.") return end
        openSlots(i==4,"pause")
    elseif i==6 then settingsFrom("pause")
    elseif i==7 then pauseGame() end
end
function storyInput(k,dt)
    pump()
    if not S or U.page~="story" then return end
    local state=S.state
    if k.start or k.tri then pauseGame() return end
    if U.hidden then if k.ok or k.back or k.touch then U.hidden=false end return end
    if state=="line" and k.back then U.hidden=true U.auto=false U.skip=false return end
    if state=="line" and k.l then openHistory() return end
    if type(k.tap)=="string" and k.tap:sub(1,1)=="q" then clickQuick(tonumber(k.tap:sub(2))) return end
    if k.select and state=="line" and (S.side or G.p.playthrough~=3) and S.v.quick_menu==1 then saveSlot(0) return end
    if k.sq and state=="line" then U.auto=not U.auto U.skip=false end
    if k.r and interruptMonologue() then return end
    U.fast=(k.rHeld or U.skip) and truth(S.v.config.allow_skipping) and (G.settings.skip or wasSeen() or S.b=="yuri_kill_2")
    S.v.config.skipping=U.fast and 1 or 0
    if U.skip and not U.fast then U.skip=false toast("Skipping stops at unread text.") end
    if state=="poetry" then
        local g=S.game
        if T-g.start>122 and not G.unlocks.poetry_slam then unlock("poetry_slam") end
        if k.left or k.right then U.sel=(U.sel+4)%10+1 end
        if k.up or k.down then U.sel=((U.sel-1)//5)*5+(U.sel-1+(k.up and -1 or 1))%5+1 end
        if type(k.tap)=="number" then U.sel=k.tap k.ok=true end
        if k.ok then pickWord(U.sel) end
    elseif state=="paper" then
        local l=poemLayout()
        if not l then advance() return end
        if k.up or k.down or k.l or k.r or k.tap=="paperUp" then
            S.scroll=clamp(S.scroll+(k.up and -1 or k.down and 1 or k.r and l.count or -l.count),0,l.max)
        elseif k.ok or k.touch or k.back then
            if S.scroll<l.max and not k.back then S.scroll=math.min(l.max,S.scroll+l.count)
            else uiSound("pageflip") advance() end
        end
    elseif state=="dialog" or state=="confirm" then
        if state=="confirm" and (k.right or k.left or k.up or k.down) then U.sel=3-U.sel end
        if type(k.tap)=="number" then U.sel=k.tap k.ok=true end
        if k.ok or k.back then advance(k.back and 2 or U.sel) end
    elseif state=="choice" then
        move(k,#S.choices,1,true)
        S.progress=10000
        if S.rigged then
            if k.up or k.down then S.rigGrace=T+.32 end
            if not k.touch and T>math.max(S.rigGrace or 0,S.time+.5) then U.sel=3 end
        end
        if k.ok then uiSound() advance(U.sel) end
    elseif state=="delay" then
        if S.duration<=T-S.time or (not S.credits and (k.ok or k.touch or U.fast)) then advance() end
    elseif state=="still" then
        if k.ok or k.touch then advance() end
    elseif state=="line" then
        local total=utf8.len(S.line) or #S.line
        local speed=G.settings.speed
        if S.cps and S.cps>0 then speed=S.cps end
        local ready=S.progress>=total
        if k.ok or k.touch then
            if U.skip or U.auto then U.skip=false U.auto=false
            elseif ready then advance() return
            else S.progress=total end
        end
        if U.fast and T-S.time>=.045 then advance() return end
        if speed>=105 then S.progress=total
        elseif S.progress<total then
            local delay=0
            for i,v in ipairs(S.indices or {}) do if S.progress>=v then delay=delay+(S.waits[i] or 0) end end
            if T-S.time>=S.progress/speed+delay-.02 then S.progress=math.min(total,S.progress+speed*dt) end
        end
        if not ready and S.progress>=total then S.ready=T end
        if S.progress>=total and (U.auto or S.autoNext) and T-(S.ready or S.time)>(S.autoNext and .16 or G.settings.auto+total*.009) then advance() end
    end
end
