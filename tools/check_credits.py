from host import Host
for mode in ('Base','Plus'):
    h=Host(source=True);h.qa(16)
    if mode=='Plus':h.lua.execute('beginStory("pluscredits_start",true) pump()')
    count,shots=0,0
    start=h.t
    for j in range(6000):
        s=h.g.S
        if not s:
            assert mode=='Plus' and h.g.G.unlocks.epilogue_cg
            break
        if s.state!='delay':
            assert s.state=='still' and s.b=='postcredits_loop'
            break
        shot=None
        if j in ([220,795,1000,1160,1580,1850,2100] if mode=='Base' else [18,235,406,856,1120,1390]):shot=mode+str(j);shots+=1
        h.tick('',.1,shot)
    print(mode,round(h.t-start,3),'sec',shots,'screens')
    assert (218<=h.t-start<=225 if mode=='Base' else 147<=h.t-start<=150)

