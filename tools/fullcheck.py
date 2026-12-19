from testvm import lua
from pathlib import Path
lua.execute('''function blit(...) end function rect(...) end
function move() end
U.hits={} U.toastEnd=0
function U:autoOff() self.auto=false self.skip=false end''')
for path in ['src/draw.lua','src/desktop.lua','src/effects.lua','src/play.lua']:
    lua.execute(Path(path).read_text(encoding='utf8'),name=path)
lua.execute('''
-- The native renderer receives an offset only after Lua resolves a texture.
-- A bad key can silently disappear without incrementing the native miss counter.
local image=img
local draws=0
function img(name,...)
    assert(Tex[name],string.format("Missing texture %s in %s:%s",tostring(name),S.b,S.pc))
    draws=draws+1
    return image(name,...)
end
function textureDraws() return draws end
local orig=pump
local n=0
local missing={}
function pump()
    orig()
    if S and U.page=="story" and S.state then
        n=n+1
        U.hits={}
        if S.state=="line" then S.progress=10000 end
        drawStory()
        for _,p in ipairs(S.layers) do
            local name=p.name..(p.variant~="" and (" "..p.variant) or "")
            if not Images[name] then missing[name]=(missing[name] or 0)+1 end
        end
    end
end
function countDraws() return n,missing end
''')
tests=[('start',0,t,c) for t,c in [(1,1),(2,2),(3,3),("123",0),("321",0),("132",0),("213",0),("313",2)]]+[('start',1,2,1),('start',2,3,2),('start',3,2,1),('ch30_end',3,1,1),('start',4,1,1)]+[(s,0,1,1) for s in 'sm1 sm3 sy1 sy3 nm1 nm3 sn1 sn3 ym1 ym3 ny1 ny4 epilogue'.split()]
for i,(l,a,t,c) in enumerate(tests):
    print(lua.globals().route(l,a,t,c,i+100),flush=True)
n,m=lua.globals().countDraws()
print("render calls",n)
print("resolved texture lookups",lua.globals().textureDraws())
print("other layers",sorted(m.keys()))

