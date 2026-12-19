-- Translations are indexed by the PC script's text IDs. Choice conditions,
-- story variables and the scoring vocabulary always keep their original keys.
local translation,phrases,faceGroup
local originals={}
for i,s in ipairs(SpecialStrings) do
    if s~="" and not originals[s] then originals[s]=i end
end
function loc(s,index)
    if not translation then return s end
    local v=translation[index or originals[s]] or phrases[s]
    return v and v~="" and v or s
end
function persistentText(index)
    return loc(SpecialStrings[index],index)
end
function storyTerm(t)
    if not translation or type(t)~="string" then return t end
    return loc(t)
end
local function glyphset(key)
    if faceGroup==key then return end
    local set=Lettersets[key]
    local size,w,h=set[1],set[2],set[3]
    local glyph={}
    local raw=languageBytes(set[4],set[5])
    local i=1
    while i<=#raw do
        local code,x,y,gw,gh,ox,oy,advance,n=string.unpack("<I4I2I2I2I2i2i2f",raw,i)
        glyph[utf8.char(code)]={x,y,gw,gh,ox,oy,advance}
        i=n
    end
    local p={-100-set[6],set[7],w,h,0,0,w,h}
    Tex["font/local"]=p
    local f={size,glyph}
    if bitmapFont then f[3]=bitmapFont(glyph,p[1],p[2],size,w,h,set[5]//20) end
    Fonts["local"]=f
    faceGroup=key
end
function setLanguage(n)
    n=math.tointeger(n or 1) or 1
    if not Languages[n] then n=1 end
    local spec=Languages[n]
    G.settings.language=n
    translation=nil phrases={}
    if n~=1 then
        local raw=languageBytes(spec[5],spec[6])
        translation={}
        local pos=1
        while pos<=#raw do
            local s,j=string.unpack("<s4",raw,pos)
            translation[#translation+1]=s pos=j
        end
        assert(#translation==16174,"Incomplete language bundle")
        for i,s in ipairs(SpecialStrings) do
            if #s>32 then phrases[s:match("^[ \n\t\r]*(.-)[ \n\t\r]*$")]=translation[i] end
        end
        glyphset(spec[4])
    end
    if U then U.paper=nil U.layout=nil U.splashText=nil end
    if S and refreshStoryLanguage then refreshStoryLanguage() end
    log("LANGUAGE "..spec[1])
end
function needsExtraGlyphs(text,family)
    if not translation and U.page~="languages" then return false end
    if family=="pen" and text:find("[\194\195]") then return true end
    return text:find("[\196-\225\227-\244]")~=nil or text:find("\226[\130-\255]")~=nil
        or text:find("\226\128[\128-\255]")~=nil and faceGroup~="latin"
end
function languageMenu()
    if not translation then glyphset("latin") end
    page("languages",G.settings.language or 1)
end
function languageActive()
    return translation~=nil
end
function wideLanguage()
    return translation and faceGroup~="latin"
end
