-- 960 x 544. Original art is fitted to a 960 x 540 stage.
W,H=960,544
WHITE=0xffffff PINK=0xff87ba ROSE=0xcd4b85 INK=0x332435
NAVY=0x192644 STEEL=0x344569 ICE=0xf2f5fc BLUE=0x39578b PALE=0xffecf6
function clamp(x,a,b) return math.max(a,math.min(x,b)) end
function round(x) return math.floor(x+.5) end
function box(x,y,w,h,c,a) rect(round(x),round(y),round(w),round(h),c or WHITE,a or 255) end
function border(x,y,w,h,c,b)
    b=b or 2 box(x,y,w,b,c) box(x,y+h-b,w,b,c) box(x,y,b,h,c) box(x+w-b,y,b,h,c)
end
-- Transforms are applied to the art only. Dialogue, choices and touch targets
-- keep their physical Vita coordinates even in a moving scene.
local cam
function artCamera(zoom,dx,dy,pivot,angle)
    if not zoom then cam=nil return end
    cam={z=zoom,x=480+(dx or 0),y=272+(dy or 0)+(.5-(pivot or .5))*540*(zoom-1),
         s=math.sin(angle or 0),c=math.cos(angle or 0),r=angle or 0}
end
function img(name,x,y,w,h,a,c,smooth)
    local p=Tex[name]
    if not p then return false end
    w=w or p[3] h=h or p[4]
    local sx,sy=w/p[3],h/p[4]
    x=x+p[5]*sx y=y+p[6]*sy w=p[7]*sx h=p[8]*sy
    if cam then
        local dx=(x+w*.5-480)*cam.z local dy=(y+h*.5-272)*cam.z
        w=w*cam.z h=h*cam.z
        x=cam.x+dx*cam.c-dy*cam.s-w*.5 y=cam.y+dx*cam.s+dy*cam.c-h*.5
    end
    blit(p[1],p[2],smooth and x or round(x),smooth and y or round(y),round(w),round(h),c or WHITE,a or 255,0,0,0,0,cam and cam.r or 0)
    return true
end
function cover(name,alpha)
    if Tex[name] then img(name,0,2,960,540,alpha) return true end
end
local function chars(s) return s:gmatch(utf8.charpattern) end
if bitmapFont then
    for name,f in pairs(Fonts) do
        local p=Tex["font/"..name]
        f[3]=bitmapFont(f[2],p[1],p[2],f[1],p[3],p[4])
    end
end
function width(s,font,size)
    local f=Fonts[font or "ui"]
    if needsExtraGlyphs(s,font) then size=size or f[1] f=Fonts["local"] end
    if f[3] then return typeset(f[3],s,size or f[1]) end
    local n=0
    for ch in chars(s) do local g=f[2][ch] or f[2]["?"] n=n+g[7] end
    return n*(size or f[1])/f[1]
end
function label(text,x,y,font,size,color,align,maxWidth,alpha)
    if not text or text=="" then return end
    font=font or "ui"
    if font~="local" and needsExtraGlyphs(text,font) then
        size=size or Fonts[font][1]
        if font=="say" or font=="round" or font=="hot" then
            local edge=font=="say" and 0x60344d or 0xab2668
            label(text,x-1,y-1,"local",size,edge,align,maxWidth,alpha)
            label(text,x+1,y-1,"local",size,edge,align,maxWidth,alpha)
            label(text,x-1,y+1,"local",size,edge,align,maxWidth,alpha)
            label(text,x+1,y+1,"local",size,edge,align,maxWidth,alpha)
        end
        font="local"
    end
    local f=Fonts[font]
    if f[3] then
        return typeset(f[3],text,size or f[1],x,y,color or WHITE,align=="center" and .5 or align=="right" and 1 or 0,maxWidth or 0,alpha or 255)
    end
    local p=Tex["font/"..font]
    local sc=(size or f[1])/f[1]
    if maxWidth or align then
        local len=width(text,font,size)
        if maxWidth and len>maxWidth then sc=sc*maxWidth/len len=maxWidth end
        if align=="center" then x=x-len*.5 elseif align=="right" then x=x-len end
    end
    local baseline=y+f[1]*sc*.83
    for ch in chars(text) do
        local g=f[2][ch] or f[2]["?"]
        if ch~=" " and ch~="\n" and ch~="\r" then
            blit(p[1],p[2],round(x+g[5]*sc),round(baseline+g[6]*sc),round(g[3]*sc),round(g[4]*sc),color or WHITE,alpha or 255,g[1],g[2],g[3],g[4])
        end
        x=x+g[7]*sc
    end
    return x
end
local wrapped,keys,labelIndex={},{},0
function wrap(text,font,size,limit)
    if needsExtraGlyphs(text,font) then font="local" end
    local id=(G.settings.language or 1).."|"..font.."|"..size.."|"..limit.."|"..text
    if wrapped[id] then return wrapped[id] end
    local r={}
    for row in (text.."\n"):gmatch("(.-)\n") do
        local s,len="",0
        local space=width(" ",font,size)
        -- Whitespace classes depend on the CRT locale. In some locales
        -- byte A0 is a space even inside a perfectly valid UTF-8 character.
        for word in row:gmatch("[^ \t\r\n\v\f]+") do
            local wordsize=width(word,font,size)
            if len+wordsize+(len>0 and space or 0)>limit and len>0 then
                r[#r+1]=s s="" len=0
            end
            if len>0 then s=s.." " len=len+space end
            if wordsize>limit then
                for c in chars(word) do
                    local d=width(c,font,size)
                    if len+d>limit then
                        local tail=utf8.offset(s,-1)
                        local last=tail and s:sub(tail)
                        if tail and tail>1 and (("、。！？：；，」』）】…"):find(c,1,true) or ("「『（【"):find(last,1,true)) then
                            r[#r+1]=s:sub(1,tail-1) s=last len=width(last,font,size)
                        else r[#r+1]=s len=0 s="" end
                    end
                    s=s..c len=len+d
                end
            else s=s..word len=len+wordsize end
        end
        r[#r+1]=s
    end
    labelIndex=labelIndex%100+1
    if keys[labelIndex] then wrapped[keys[labelIndex]]=nil end
    keys[labelIndex]=id wrapped[id]=r
    return r
end
function paragraph(text,x,y,font,size,color,maxWidth,lh,count,scroll,align)
    local lines=type(text)=="table" and text or wrap(text,font,size,maxWidth)
    scroll=scroll or 0
    for i=1,math.min(count or #lines,#lines-scroll) do
        label(lines[i+scroll],x,y+(i-1)*lh,font,size,color,align,maxWidth)
    end
    return #lines
end
function utfcut(s,n) return s:sub(1,(utf8.offset(s,math.max(1,n+1)) or (#s+1))-1) end
function hit(id,x,y,w,h) U.hits[#U.hits+1]={id,x,y,w,h} end
function target(x,y)
    for i=#U.hits,1,-1 do local p=U.hits[i]
        if x>=p[2] and y>=p[3] and x<p[2]+p[4] and y<p[3]+p[5] then return p[1] end
    end
end
function page(name,sel)
    if U.page=="story" and S and name~="story" then S.pausedAt=T end
    U.page=name U.sel=sel or 1 U.offset=0 U.hits={} U.since=T
    U:autoOff()
    log("SCREEN "..name.." "..U.sel)
end
function prompt(message,fn,yes,no)
    U.dialog={message=message,yes=yes or "OK",no=no,fn=fn,sel=no and 2 or 1}
    U.hits={}
end
function button(i,text,x,y,w,h,on)
    box(x,y,w,h,on and PINK or PALE)
    border(x,y,w,h,on and ROSE or 0xffbddb,on and 3 or 2)
    label(text,x+w/2,y+(h-23)/2,"menu",23,on and WHITE or INK,"center",w-24)
    hit(i,x,y,w,h)
end
function modal(message,a,b,sel)
    U.hits={}
    box(0,0,W,H,0x21162c,137)
    local rows=wrap(message,"dark",22,594)
    local h=math.max(178,106+#rows*28) local y=(H-h)*.5
    box(146,y,668,h,WHITE) border(146,y,668,h,0xffacd0,5)
    paragraph(rows,480,y+27,"dark",22,INK,610,28,12,0,"center")
    button(1,a,b and 274 or 382,y+h-67,196,45,sel==1)
    if b then button(2,b,490,y+h-67,196,45,sel==2) end
end
function badge(text)
    local w=math.min(760,width(text,"ui",19)+42)
    box(480-w/2,20,w,40,NAVY,240) box(480-w/2,20,5,40,PINK)
    label(text,480,30,"ui",19,WHITE,"center",w-24)
end
function bar(x,y,w,h,top,total,n)
    if total<=n then return end
    box(x,y,w,h,0xb0bcd5,120)
    box(x,y+(top/total)*h,w,h*n/total,PINK)
end
function scrollStart(n,count)
    local k=U.offset or 0
    if U.sel<k+1 then k=U.sel-1 end
    if U.sel>k+count then k=U.sel-count end
    U.offset=clamp(k,0,math.max(0,n-count))
    return U.offset
end
function osWindow(title,sub,hint)
    box(0,0,W,H,ICE) box(0,0,W,65,NAVY)
    box(0,65,W,3,PINK)
    label(title,27,17,"head",30,WHITE,nil,math.min(550,883-math.min(414,width(sub,"ui",19))))
    label(sub,934,23,"ui",19,0xd1d8ed,"right",414)
    box(0,501,W,43,NAVY)
    label(hint,25,512,"ui",18,WHITE,nil,811)
    label("O  Back",932,512,"ui",18,PINK,"right")
    hit("back",840,501,120,43)
end
function movingDots()
    -- One diagonal repeat of the scaled checkerboard every three seconds.
    local d=(T%3)*(76/3)
    img("gui/menu_bg",-6-d,-6-d,1050,1004,nil,nil,true)
end
function panel(title,footer)
    movingDots()
    box(25,21,910,501,0xfff3fa,249) border(25,21,910,501,PINK,4)
    label(title,53,40,"menu",32,ROSE)
    box(49,87,862,2,0xffc7e4)
    label(footer,50,478,"ui",18,INK,nil,740)
    label("O  Back",906,478,"ui",19,ROSE,"right")
    hit("back",812,462,125,62)
end
function osRow(id,caption,note,x,y,w,h,on)
    box(x,y,w,h-2,on and BLUE or WHITE)
    if on then box(x,y,5,h-2,PINK) end
    local noteWidth=note and math.min(w*.44,width(note,"ui",17)+16) or 0
    label(caption,x+16,y+(h-22)*.5,"ui",20,on and WHITE or NAVY,nil,w-noteWidth-36)
    label(note,x+w-15,y+(h-20)*.5,"ui",17,on and 0xffc2de or BLUE,"right",noteWidth)
    hit(id,x,y,w,h)
end
function drawInfo()
    if U.dialog then local d=U.dialog modal(d.message,d.yes,d.no,d.sel) end
    if U.toast and T<U.toastEnd then badge(U.toast) end
end
