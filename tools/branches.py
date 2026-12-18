from testvm import lua
import itertools,sys,random
lua.execute('''
labels={} ids={}
local old=alog
function alog(s)
    local n=s:match("^LABEL (%S+)")
    if n then labels[n]=true end
    n=s:match("^UNLOCK (%S+)")
    if n then ids[n]=true end
    old(s)
end
''')
n=0;bad=0;random.seed(100)
for a,choices in [(0,'123'),(1,'23'),(2,'23')]:
    for winner in itertools.product(choices,repeat=3):
        for i in [0,1,2,3,4,0]:
            r=lua.globals().route('start',a,''.join(winner),i,random.randint(1,8569781))
            if r.startswith('FAIL') or ('topics' if a else 'end-title 1') not in r:
                bad+=1;print(a,winner,i,r,flush=True)
            n+=1
print(n,"routes",bad,"failure(s)",len(list(lua.globals().labels.keys())),"labels",len(list(lua.globals().ids.keys())),"unlock events")
print(sorted(lua.globals().labels.keys()))
print(sorted(lua.globals().ids.keys()))
sys.exit(1 if bad else 0)
