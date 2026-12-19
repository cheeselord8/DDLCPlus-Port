"""Verify all 12 language packs, every displayable line, poem and word."""
from host import Host
import sys
h=Host(qa=False,source='--built' not in sys.argv)
h.lua.execute('''
assert(not qaEvent)
function inspect(locale)
    setLanguage(locale)
    local missing,overlong,worst,ndialogue,menu,unknown=0,0,0,0,0,{}
    local rows={0,0,0,0,0}
    local function verify(s,family)
        local f=Fonts[needsExtraGlyphs(s,family) and "local" or family][2]
        for ch in s:gmatch(utf8.charpattern) do
            if ch~="\\n" and ch~="\\r" and not f[ch] then unknown[ch]=true end
        end
    end
    beginStory('start',false)
    G.p.playername="WWWWWWWWWWWW"
    S.v.ch4_name="Natsuki" S.v.ch2_winner="Natsuki"
    S.v.gtext=glitch(80) S.v.ntext=glitch(80) S.v.currentname=G.p.playername
    S.v.menutext="Who should I show my poem to first?"
    for b,ops in pairs(Script) do
        for _,op in ipairs(ops) do
            if op[1]==0 and op[2]~='dc' then
                ndialogue=ndialogue+1
                local msg=interpolate(loc(op[4],op[10]))
                assert(utf8.len(msg),b)
                verify(msg,"say")
                local layout=dialogueRows(msg)
                local lines=layout.rows
                for _,line in ipairs(lines) do assert(utf8.len(line),b) end
                assert(table.concat(lines):gsub("[ \\r\\n\\t]","")==msg:gsub("[ \\r\\n\\t]",""),b)
                if #lines>5 or layout.lh<layout.size then
                    if overlong<2 then print("Long",Languages[locale][1],b,#lines,#msg) end
                    overlong=overlong+1
                else rows[#lines]=rows[#lines]+1 end
                worst=math.max(worst,#lines)
            elseif op[1]==28 then
                for _,p in ipairs(op[2]) do
                    menu=menu+1
                    local c=interpolate(loc(p[1],p[4]))
                    assert(utf8.len(c) and #c>0,b)
                    verify(c,"dark")
                end
            end
        end
    end
    for i,word in ipairs(Words) do
        local s=loc(word[1],732+i)
        assert(#s>0)
        verify(s,"pen")
    end
    for key,poem in pairs(Poems) do
        local indexes=PoemTextKeys[key]
        local s=loc(poem[3],indexes[2])
        verify(s,"pen")
        assert(utf8.len(s) and #s>0)
        for _,line in ipairs(wrap(s,"pen",23,544)) do assert(utf8.len(line),key) end
    end
    local chars={}
    for k in pairs(unknown) do chars[#chars+1]=k end
    print(Languages[locale][1],ndialogue,menu,table.concat(rows,","),"max "..worst,"overflow "..overlong,"unmapped "..table.concat(chars))
    return overlong+#chars
end
''')
results=[h.g.inspect(i) for i in range(1,13)]
print('Issues',results)
assert sum(results)==0,results
