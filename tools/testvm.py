from pathlib import Path
from lupa.lua54 import LuaRuntime
import sys
lua=LuaRuntime(unpack_returned_tuples=True)
lua.execute('''logs={} storage={}
function alog(s) logs[#logs+1]=s end
function desktop() U.page="desktop" end
function voice() end function mixvol() end function audioState() return 0 end
function writefile(k,d) storage[k]=d return true end
function readfile(k) return storage[k] end
function walltime() return "12/18 19:45" end
T=1000 U={page="title",sel=1}
''')
for path in ['work/game/assets.lua','work/game/script.lua','work/game/languages.lua','src/state.lua','src/locale.lua','src/vm.lua']:
    lua.execute(Path(path).read_text(encoding='utf8'),name=path)
lua.execute('''
function route(label,act,target,choice,seed)
    math.randomseed(seed)
    logs={} storage={} G=fresh() initPersistent() G.p.playername="Player" G.p.playthrough=act
    G.settings.warn=true
    beginStory(label,label~="start" and not label:match("^ch") and not label:match("^poem"))
    local n,stats,visited=0,{},{}
    local function step()
        pump()
        if U.page~="story" or not S then return "end-"..U.page end
        n=n+1
        T=T+0.9
        local state=S.state
        visited[S.b]=true
        stats[state]=(stats[state] or 0)+1
        if n>22000 then error("nonterminating "..S.b) end
        if visited.ch30_waitloop and act~=4 and (G.p.topicsplayed or 0)>2 then return "topics" end
        if state=="choice" then
            local pick=math.min(#S.choices,choice)
            if choice==0 then pick=math.random(#S.choices) end
            if (stats.choice or 0)>85 then error("choice loop "..S.b) end
            advance(pick)
        elseif state=="poetry" then
            local best,idx=-1,1
            local girl=type(target)=="string" and tonumber(target:sub(S.v.chapter+1,S.v.chapter+1)) or target
            for i=1,10 do
                local word=Words[S.game.list[(S.game.turn-1)*10+i]]
                if word[girl+1]>best then best=word[girl+1] idx=i end
            end
            pickWord(idx)
        elseif state=="exit" then
            if G.p.playthrough==3 and act==2 then return "act3" end
        else advance(1) end
    end
    local ok,res=pcall(function()
        for i=1,22003 do local r=step() if r then return r end end
    end)
    local trace=""
    for i=math.max(1,#logs-10),#logs do trace=trace.." "..logs[i] end
    if not ok then return "FAIL "..tostring(res).." "..(S and (S.b.."/"..S.pc) or "").." "..trace end
    local blocks=0 for _ in pairs(visited) do blocks=blocks+1 end
    return table.concat({label,act,target,choice,res,G.p.playthrough,n,blocks,stats.line or 0,stats.poetry or 0,stats.paper or 0,stats.choice or 0,completion()}," ")
end
''')
if __name__=='__main__':
 tests=[('start',0,t,c) for t,c in [(1,1),(2,2),(3,3),("123",0),("321",0)]]+[('start',1,2,1),('start',2,3,2),('start',3,2,1),('ch30_end',3,1,1),('start',4,1,1)]+[(s,0,1,1) for s in 'sm1 sm3 sy1 sy3 nm1 nm3 sn1 sn3 ym1 ym3 ny1 ny4 epilogue'.split()]
 for i,(l,a,t,c) in enumerate(tests):
    print(lua.globals().route(l,a,t,c,i+100),flush=True)
