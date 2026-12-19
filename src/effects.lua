-- The source script uses 1280x720 scene units. Face layers in the local
-- archive have already been trimmed. All composite parts share one pivot.
do
local centers={["11"]=480,["21"]=300,["22"]=660,["31"]=180,["32"]=480,["33"]=780,["41"]=150,["42"]=370,["43"]=590,["44"]=810}
local function cx(tr) return centers[tr:match("(%d%d)$") or ""] or 480 end
local function unit(x) return clamp(x,0,1) end
local function ease(x) return 1-(1-unit(x))^3 end
local function pulse(t)
    local f=(t-.144)%1.938
    if f<.1 then return f*10
    elseif f<.35 then return 1-(f-.1)*1.72
    elseif f<.619 then return .57+.43*ease((f-.35)/.269)
    elseif f<.72 then return 1-(f-.619)/.101 end
    return 0
end
function stageCamera()
    artCamera()
    local c=S.master
    if not c or G.settings.censor then return end
    local tr=c.tr local t=T-c.since
    if tr=="heartbeat" then artCamera(1+.07*pulse(t))
    elseif tr=="layerflicker" and t>=c.param+2.03 then
        local f=(t-c.param-2.03)%1.61
        if f<=.4 then artCamera(1.05-.015*math.sin(math.pi*f/.4),4*math.sin(17*t)) end
    elseif tr=="rewind" then artCamera(1.2,10*math.sin(15*t),6*math.sin(9*t))
    elseif tr=="dizzy_faint_effect" then artCamera(1.02,4*math.sin(t*1.6),4*math.sin(t*2.2))
    elseif tr=="8e6273b2fe06c0e4a92b49ce014d0781" or tr=="b05c21cb9991f85419b811c34eec3d05" then
        local count=S.v.menu_clicked or 0
        artCamera(1+count*count*.06,0,0,.25)
    elseif tr=="0b13827a3a26c9b4ca77dac20e9aeb6e" then
        local r=unit(t/240)
        artCamera(1+.30*r,0,0,.5,math.rad(8*r))
    elseif tr=="4ad0d2418c1e65b419f6f8de3b35ccd0" then
        local r=unit(t/8)
        artCamera(1+r,0,0,.15*r)
    elseif tr=="c5404d92f8fed964ab4a86fffb1cceac" and t<1 then
        artCamera(1+ease(t*4)*unit((1-t)*10),math.sin(59*t)*8,math.sin(38*t)*9,0)
    elseif tr=="83a8b9e587c0e9b4ca87ce5e7f8cfbe8" and t<1.05 then
        local r=(1-t%.35/.35)^2
        artCamera(1+.5*r,math.sin(t*10)*200*r)
    elseif tr=="d207402df36c6794cbfb9e55fccbcd59" then
        if t<6 then artCamera(1.5,-144,105*(1-t/6),.42)
        else artCamera(1.8,380-60*unit((t-6)/6)^3,0,.35) end
    end
end
function layerAlpha(p)
    local age=T-p.since
    if p.leaving then return 255*unit(1-(T-p.leaving)/p.leaveTime) end
    if p.tr=="cgfade" then return U.fast and 255 or 255*unit(age*2) end
    if not p.opacity then return 255 end
    local v=1
    for _,step in ipairs(p.opacity) do
        local dur=step[1]<0 and (p.param or 0) or step[1]
        local target=step[2]<0 and v or step[2]
        if age<dur and dur>0 then
            local k=unit(age/dur)
            if step[3]==1 then k=k*k
            elseif step[3]==2 then k=ease(k)
            elseif step[3]==3 then k=k*k*(3-2*k) end
            return 255*(v+(target-v)*k)
        end
        age=age-dur v=target
    end
    return 255*v
end
local function brokenFrame(t)
    if G.settings.censor then return 1 end
    if t<.45 or t>=1.45 and t<1.90 then return 1+math.floor((t<1.45 and t or t-1.45)/.15)%2 end
    return 2
end
local function focused(tr) return tr and (tr:match("^f%d") or tr:match("^hf%d")) end
function actor(p)
    local name,tr=p.name,p.tr
    local v=p.variant~="" and p.variant or "1"
    local age=math.max(T-p.since,0)
    local t=math.max(T-(p.changed or p.since),0)
    local muted=G.settings.censor
    local f=tr:sub(1,1)
    local instant=f=="i" or tr=="face" or tr=="malpha" or U.fast
    local k=instant and 1 or ease(age*4)
    local x=cx(tr)
    local scale=focused(tr) and 1.05 or 1
    local y=558
    local opacity=layerAlpha(p)
    if tr=="sink" or tr:match("^s%d") then y=y+16*unit(age*2)^2 end
    if f=="h" then y=y-15*math.sin(math.pi*unit(age*5)) end
    if tr:match("^d%d") then y=y+19*math.sin(math.pi*unit(age*2)) end
    if tr:match("^l%d") then x=x*k-225*(1-k)
    elseif tr:match("^r%d") then x=x*k+1185*(1-k)
    elseif p.prev then x=x*k+cx(p.prev)*(1-k) end
    scale=scale*k+(focused(p.prev) and 1.05 or p.prev and 1 or .95)*(1-k)
    if tr=="face" then scale=2 y=y+(p.param or 500)*.75
    elseif tr=="malpha" then opacity=opacity*unit(p.param or 1)
    elseif tr=="d5c3e1e15590cb34fa7d6425cd3c776d" then y=y+90
    elseif tr=="61de53dd75b633c41b80c5777cb0e2e8" or tr=="67eb6576381af8241b1a7d612e2cdb2d" then
        y=y+234+232*ease((age-2.55)*2)
    end
    if p.leaving then
        local r=unit((T-p.leaving)/p.leaveTime)
        if p.leaveMode=="lhide" then x=x-(x+225)*r
        elseif p.leaveMode=="rhide" then x=x+(1185-x)*r
        else scale=scale*(1-.05*r) y=y-15*r end
    elseif not p.prev and not instant and f~="l" then opacity=opacity*k y=y-15*(1-k) end
    local size=576*scale
    local function part(key,dx,dy,w,h)
        return img(key,x-size*.5+(dx or 0)*scale,y-size+(dy or 0)*scale,w or size,h or size,opacity)
    end
    if name=="yuri" then
        if v=="oneeye" then
            part("yuri/oneeye")
            local r=muted and 0 or unit((t-5)/60)
            part("yuri/oneeye2",-37.5*r,15*r)
            return
        elseif v=="stab_6" then
            part("yuri/stab/6-mask")
            part("yuri/stab/6-eyes",muted and 0 or math.sin(t*26))
            part("yuri/stab/6-stab")
            return
        elseif v=="glitch" then part("yuri/yglitch"..(muted and 1 or 1+math.floor(t*10)%5)) return
        elseif v=="dragon" and not muted and t>=.25 and t<.45 then
            part("yuri/dragon"..(math.floor(t*31)%2+1),math.sin(t*100)*6)
            return
        end
    elseif name=="stab_censor" and v=="stab_censor_6" then
        part("yuri/stab/6-mask") part("yuri/stab/6-eyes") part("stab_censor/6-stab_censor")
        return
    elseif name=="sayori" then
        if v=="glitch" then part("sayori/glitch"..(muted and 1 or 1+math.floor(t*20)%2)) return end
        if v=="end-glitch" then part("sayori/end-glitch"..brokenFrame(t)) return end
    elseif name=="monika" and v=="g2" then
        part("monika/g"..(muted and 2 or 2+math.floor(t*9)%3))
        return
    elseif name=="natsuki" and v=="ghost1" and t>.1 then part("natsuki/ghost1") return end
    local list=Images[name.." "..v] or Images[name.." 1a"] or Images[name.." 1"]
    if not list then return end
    for _,a in ipairs(list) do part(a[1],a[2]*.6,a[3]*.6) end
end
local lightChanges={{1380,"3a"},{1180,"3c"},{1120,"3b"},{920,"3a"},{720,"2c"},{660,"2b"},{460,"2a"},{260,"1c"},{200,"1b"},{0,"1a"}}
function weekendTexture(n)
    for _,a in ipairs(lightChanges) do if n>=a[1] then return "cg/y_kill/yk"..a[2] end end
    return "cg/y_kill/yk1a"
end
local ghostPos={{570,285},{642,279},{606,317},{717,320},{730,386}}
local function cluster(x,y,w,h,n,a,k)
    k=k or 1
    local f=G.settings.censor and 1 or math.floor(T*10)
    for i=1,n do
        local dx=((i*43+f*13)%31-15)*.64
        local dy=((i*13+f*19)%27-13)*.56
        box(x+k*dx,y+k*dy,k*w*(.7+(i*19+f)%9*.08),k*h,a and 0 or INK,a or 255)
    end
end
local function particles(key,t,tr)
    if G.settings.censor or key=="blood_censor" then return end
    local eye=key~="blood"
    local x,y=458,366
    if key=="blood_eye" then x,y=532,287
    elseif key=="blood_eye2" then x,y=424,133
    elseif tr=="neye1_blood" then x,y=484,193
    elseif tr=="neye2_blood" then x,y=431,197
    elseif tr=="841053f7fb898d74ea18e4146dc54414" then x,y=476,253 end
    if eye then
        local n=unit(t/8)
        local wide=key=="blood_eye" and 6 or 2
        box(x,y,wide,4+n*69,0x89001c,164)
        box(x+wide,y+2,wide*.5,2+n*32,0xc11126,177)
    elseif t<.58 then
        for i=1,16 do
            local v=unit(t/(.24+i%5*.08))
            local speed=19+i*4
            local dx=x+math.cos(i*2.4)*speed*v
            local dy=y+math.sin(i*2.4)*speed*v+55*v*v-18*v
            local size=6*(1-v)
            box(dx,dy,size,size*1.25,0x89001c,188*(1-v))
        end
    end
end
local function roomSky(key,t,alpha)
    if key=="mask_2" or key=="mask_3" then
        local period=key=="mask_2" and 1200 or 180
        local x=G.settings.censor and 0 or -round(960*(t/period%1))
        img("cg/monika/"..key,x,2,960,540,alpha)
        if x~=0 then img("cg/monika/"..key,x+960,2,960,540,alpha) end
    else
        local right=key=="mask_test3" or key=="mask_test4"
        local warm=key=="mask_test" or key=="mask_test3"
        local x=right and 810 or 139
        local z=warm and 1 or .42
        local k=G.settings.censor and 0 or .5+.5*math.sin(t*.8+x)
        -- Thin reflected light in the window openings, under the room cutout.
        for j=0,4 do
            local w=(58-9*j)*z
            local y=279+8*k
            box(x-w,y-16+j*4,w*2,39-7*j,warm and 0xff6000 or WHITE,alpha*(.021+.024*k))
        end
    end
end
local function specialScene(key,t,tr,a)
    local reduced=G.settings.censor
    local tt=reduced and 0 or t
    if key=="black" or key=="white" then box(0,0,W,H,key=="black" and 0 or WHITE,a)
    elseif key=="dark" then box(0,0,W,H,0,a*.894)
    elseif key=="darkred" then box(0,0,W,H,0x110000,a*.78)
    elseif key=="05f243b888c5ba042aea2d5f03e23fef" or key=="146a392e8671c5140980bb4e711c55c3" then
        if not reduced then box(0,0,W,H,key:sub(1,1)=="0" and 0xff0000 or 0x440000,a*(.12+.08*pulse(t))) end
    elseif key=="exception_bg" then box(0,0,W,H,0xdadada,a)
    elseif key=="fake_exception" then label(loc("An exception has occurred."),96,29,"head",30,0x090909,nil,802,a)
    elseif key=="fake_exception2" then
        local message=loc('File "game/script-ch5.rpy", line 307\nSee traceback.txt for details.')
        paragraph(wrap(message,"mono",16,786),96,84,"mono",16,0x080808,786,20,6)
    elseif key=="end" then box(0,0,W,H,0) label(loc("END"),480,234,"mono",48,WHITE,"center")
    elseif key=="bsod" then cover("bg/bsod",a)
    elseif key=="veins" then
        if not reduced then
            local dx=4*math.sin(t*1.3)+math.cos(t*18)
            img("bg/veinmask",dx-48,-26,1056,594,a*(.45+.22*math.sin(t*3)))
            img("bg/veinmaskb",dx-48,-26,1056,594,a*(.35-.20*math.sin(t*3)))
        end
    elseif key=="paper_glitch" then
        cover("bg/poem-glitch1",a)
        img("bg/poem-glitch2",0,2+15*(math.floor(tt*10)%2),960,540,a)
    elseif key=="glitch_color" or key=="glitch_color2" then
        local k=t-(key=="glitch_color" and .7 or 0)
        if not reduced and k<.45 then
            local color=({"red","green","blue"})[1+math.floor(t*10)%3]
            local h=450 local y=2-(t*1080)%h local x=-30+23*math.sin(t*100)
            local fade=k<0 and .55-.46*unit(t%.35/.15) or .65*unit(1-k/.45)
            for i=0,2 do img("bg/glitch-"..color,x,y+h*i,1020,h,fade*a) end
        end
    elseif key=="noise" then
        cover("bg/noise"..(math.floor(tt*10)%4+1),reduced and math.min(12,a) or a)
    elseif key=="vignette" then
        if tr=="vignetteflicker" then
            local f=t-2.03
            if reduced or f<0 or f%1.61>.4 then return true end
            a=a*.76
        end
        cover("bg/vignette",reduced and math.min(a,60) or a)
    elseif key=="y_kill" then cover(weekendTexture(G.p.yuri_kill or 0),a)
    elseif key=="yuri_eyes_lc" then
        cover("yuri/eyes1",a)
        img("yuri/eyes2",math.sin(tt*13)*2,2+math.cos(tt*8)*1.5,960,540,a)
    elseif key=="yuri_eyes" then
        if not reduced and (t-6.6)%8.55<.52 then img("yuri/eyesfull",192,-18,576,576,a) end
    elseif key=="y_glitch_head" then
        local big=tr=="4b881ef4de20c8c4caaedf259a15ffb8"
        local zoom=big and 4.5 or 2
        img("yuri/z"..string.char(97+math.floor(tt/.15)%4),big and 322 or 472,big and -336 or -36,106*zoom,112*zoom,a)
    elseif key=="noface1" then
        local pic=math.floor(tt*4)%2==0 and "sayori/noface1" or "sayori/noface1b"
        for y=0,4 do for x=0,7 do img(pic,136*x,2+126*y,136,126,a) end end
    elseif key=="noface2" then img("sayori/noface2",809,203,108,113,a)
    elseif key=="n_blackeyes" then img("natsuki/blackeyes",192,-18,576,576,a)
    elseif key=="n_eye" then
        local r=tr=="neye1" local k=unit(t/(r and .25 or .1))
        local x=(r and 495 or 435)+(r and 1 or -1)*382*t
        local y=(r and 187 or 195)-(r and 53 or 15)*k*k+770*math.max(0,t-(r and .25 or .1))^2
        img("natsuki/eye",x-7,y-7,14,14,a)
    elseif key=="n_rects_mouth" then cluster(tr=="t_natsuki_ch22_eye_1" and 725 or 778,215,12,4,4,a)
    elseif key=="n_moving_mouth" then
        local h=9+6*math.cos(tt*14) local w=14+6*math.sin(tt*13)
        img("natsuki/mouth",761-w/2,231-h/2,w,h,a)
    elseif key=="natsuki_ghost_blood" then img("natsuki/ghost_blood",465,242,37,27,a)
    elseif key:find("^n_rects_ghost") then
        local i=tonumber(key:sub(-1))
        local pos=ghostPos[i]
        local z=i<4 and 0 or ease((tt-.5)*4)
        cluster(pos[1]*.75+188*z,2+pos[2]*.75-(i==4 and 188 or 75)*z,12,4,4,i<4 and a*ease((t-8)/12) or a,1+3.5*z)
    elseif key=="n_cg1b" then
        local dy=tr=="n_cg1b_t" and 135 or 0
        img("cg/n_cg1bimg",0,2+dy,960,540,a)
        cluster(646,282+dy,22,22,12,a) cluster(556,342+dy,22,18,12,a) cluster(638,366+dy,12,4,4,a)
    elseif key:find("^blood") then particles(key,t,tr)
    elseif key:find("^m_rectstatic") then
        local f=math.floor(tt*6)
        local tile=key=="m_rectstatic2" and "gui/logo" or key=="m_rectstatic3" and "gui/menu_art_s"
        for i=1,tile and 2 or 32 do
            local x=(i*17+f*13+(tile and #tile or 0))%40*24 local y=((i*67+f*23)%113)%22*24
            if not tile then box(x,y,24,24,0,a)
            else local p=Tex[tile] blit(p[1],p[2],x,y,24,24,WHITE,a,40,44,42,42) end
        end
    elseif key=="mask_2" or key=="mask_3" or key:find("^mask_test") then roomSky(key,t,a)
    elseif key=="monika_body_glitch1" or key=="monika_body_glitch2" then
        cover("cg/monika/monika_glitch"..(brokenFrame(t)+(key=="monika_body_glitch2" and 2 or 0)),a)
    elseif key=="splash_glitch2" then cover("bg/splash-comp-glitch2",a)
    elseif key=="sf_splash_glitch" then cover("bg/sf_splash-glitch2",a)
    elseif key=="splash_glitch_n" then
        local positions={{.8,.8},{.2,.7},{.4,.2},{.7,1.2},{.1,1},{.2,.6},{.9,.4}}
        local p=positions[1+math.floor((tt-.2)*20)]
        if p then img("gui/menu_art_n",960*p[1]-100,540*p[2]-410,200,540,a) end
    elseif key=="splash_glitch_m" then
        if tt<.68 then img("gui/menu_art_m",tt<.1 and 420 or 270,tt<.1 and 200 or 590-556*unit((tt-.1)/.08),301,540,a) end
    elseif key=="splash_glitch_y" then img("gui/menu_art_y",690+16*math.cos(tt*54),155,240,540,a)
    elseif key:find("^s_kill") then
        local bg=key:find("_bg") local second=key:find("2")~=nil
        local close=key:find("_zoom") or tr=="d3601d0abc9b7e3409a8cc417ad57702"
        local name="cg/"..key:gsub("_zoom$","")
        local k=unit(t/4)
        if second and close then a=a*((bg and .26 or .36)+.08*math.sin(tt*6)) end
        if bg then
            local z=close and 2 or tr=="s_kill_bg_start" and 1.1-.1*k or 1
            img(name,960*(1-z)*(close and .2 or .5),2+540*(1-z)*(close and .3 or .5),960*z,540*z,a)
        elseif Tex[name] then
            local z=close and 2/.75 or tr=="s_kill_start" and (1.0667-.0667*k) or 1
            local w,h=143*z,525*z
            local x=(960-w)*(close and .5 or .30+.015*k)
            local y=2+(540-h)*(close and .05 or .25)+7*k
            if tr=="d3601d0abc9b7e3409a8cc417ad57702" then a=a*.5 x=x+6*math.sin(tt*2) y=y+4*math.sin(tt*1.5) end
            img(name,x,y,w,h,a)
        end
    else return false end
    return true
end
function sceneImage(key,alpha,tm,tr,param)
    if not key then return end
    alpha=alpha or 255
    if alpha<=0 then return end
    tm=math.max(tm or 0,0)
    if key=="music_room" then key="bg pmusicroom" end
    if key=="poem_special5" and T-S.time>8 then key="poem_special5b" end
    if key=="poem_special5b" then cover("poem_special/poem_special5b",alpha) return end
    if tr=="vignetteflicker" then tm=tm-(param or 0) end
    if specialScene(key,tm,tr,alpha) then return end
    local images=Images[key] or Images[key:gsub(" ","_")] or Images[key:gsub("_zoom$","")]
    if not images then return end
    for _,a in ipairs(images) do
        local n=a[1] local p=Tex[n]
        if p then
            local r=p[3]/p[4]
            if key:match("highlight") then alpha=G.settings.censor and 143 or 135+70*math.sin(T*2) end
            if key=="y_cg2_details" then alpha=alpha*(1-.65*unit(math.min(tm%9-6,9-tm%9))) end
            if math.abs(r-960/540)<.04 then
                local s=key:find("_zoom") and math.min(1.15,1+tm*.018) or 1
                img(n,480-480*s,272-270*s,960*s,540*s,alpha)
            else
                local h=math.min(544,p[4]) local w=h*r
                img(n,480-w/2,272-h/2,w,h,alpha)
            end
        end
    end
end
end
