assert(MediaSize==ArchiveLength,"Archive size mismatch")
U={page="welcome",sel=1,start=T,hits={},since=T,repeatTime=0}
function U:autoOff() self.auto=false self.skip=false self.fast=false self.hidden=false end
math.randomseed(math.floor(T*100000)+(select(4,walltime()) or 0)*997)
loadProfile()
setLanguage(G.settings.language)
initPersistent()
volume()
if G.accepted then
    if G.starting then startDDLC(true) else bootDesktop() end
else U.sel=1 end
function move(k,n,cols,cycle)
    if n==0 then return end
    cols=cols or 1
    U.sel=clamp(U.sel,1,n)
    local idx=U.sel
    if k.up then idx=idx-cols
    elseif k.down then idx=idx+cols
    elseif cols>1 and k.left then idx=idx-1
    elseif cols>1 and k.right then idx=idx+1 end
    if cycle then idx=(idx-1)%n+1 else idx=clamp(idx,1,n) end
    if type(k.tap)=="number" and k.tap<=n then idx=k.tap k.ok=true end
    if idx~=U.sel then uiSound("hover") U.sel=idx end
end
function tick(t,delta,new,held,x,y,touch)
    T=t
    local dt=clamp(delta,0,.1)
    if (new&240)~=0 then U.repeatTime=T+.39
    elseif (held&240)~=0 and T>U.repeatTime then new=new|(held&240) U.repeatTime=T+.115 end
    touch=touch and G.settings.touch
    local tap=touch and target(x,y)
    local k={up=new&16~=0,down=new&64~=0,left=new&128~=0,right=new&32~=0,l=new&256~=0,r=new&512~=0,rHeld=held&512~=0,
        start=new&8~=0,select=new&1~=0,ok=new&16384~=0,back=new&8192~=0 or tap=="back",tri=new&4096~=0,sq=new&32768~=0,tap=tap,touch=touch,x=x,y=y}
    musicTick()
    if U.dialog then
        local d=U.dialog
        if d.no and (k.left or k.right or k.up or k.down) then d.sel=3-d.sel end
        if type(tap)=="number" then d.sel=tap k.ok=true end
        if k.ok or k.back then
            U.dialog=nil
            if d.fn and d.sel==1 and not k.back then d.fn()
            elseif d.cancel then d.cancel() end
        end
    elseif qaEvent and qaEvent(k) then
    elseif U.page=="story" then storyInput(k,dt)
    else
        if k.ok or (touch and tap) then uiSound() end
        menuInput(k)
    end
    if U.page=="story" then pump() end
    local hold=S and S.pausedAt and (S.credits or S.state=="delay" or S.state=="still") and true or false
    if audioHold and U.hold~=hold then U.hold=hold audioHold(hold) end
    U.hits={}
    if U.page=="story" then drawStory() else drawMenu() end
    if drawQA then drawQA() end
    drawInfo()
    local drag=U.drag and "drawing" or "idle"
    local mode=""
    if S and U.page=="story" then
        mode=U.hidden and " hidden" or U.auto and " auto" or U.fast and " fast" or U.skip and " skip" or ""
        if S.state=="choice" and S.choices then mode=mode.." choices="..#S.choices end
        if S.state=="paper" then mode=mode.." scroll="..S.scroll end
    end
    if U.lastMode~=mode or U.lastDrag~=drag or new~=0 or touch or U.last~=U.page or (S and (S.state~=U.lastState or (S.pc~=U.lastPc or S.b~=U.lastBlock) and not S.b:find('yuri_kill_2'))) then
        U.lastDrag=drag U.lastMode=mode
        U.last=U.page U.lastState=S and S.state U.lastPc=S and S.pc U.lastBlock=S and S.b
        log("STATE "..U.page.." sel="..U.sel.." "..(S and (S.b..":"..S.pc.." "..tostring(S.state).." "..(S.game and S.game.turn or "")) or "").." act="..str(G.p.playthrough)..(U.dialog and " confirm" or "")..(U.page=="desktop" and " "..drag.." boxes="..(G.boxes or 0) or "")..mode)
    end
    if G.dirty and T>(U.lastPersist or 0)+3 then G.dirty=false U.lastPersist=T persist() end
    return U.exit or false
end
log("BOOT "..Version.." "..U.page)
