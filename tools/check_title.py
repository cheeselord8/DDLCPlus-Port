"""Exercise the ordinary splash, floating artwork, touch targets and skip path."""
import math
import sys
from host import Host

h=Host(qa='--normal' not in sys.argv,source='--built' not in sys.argv)
names=['gui/menu_bg','gui/logo']+['gui/menu_art_'+k for k in 'ynsm']
layers={h.g.Tex[k][1]:k for k in names}
warmed=[]
h.g.prepareImage=lambda off,n:warmed.append(off)
h.tick()
h.tick('x')
assert h.g.U.page=='splash'
for _ in range(410):
    before=len(warmed)
    h.tick(dt=1/60)
    assert len(warmed)-before<=1
    if h.g.U.page=='title':break
assert h.g.U.page=='title' and set(layers)<=set(warmed)
assert len(warmed)==len(set(warmed))
frames={k:[] for k in names}
def sample(off,n,x,y,w,height,*rest):
    if off in layers:frames[layers[off]].append((x,y,w,height))
h.g.blit=sample
for i in range(361):
    h.tick(dt=1/60)
    assert h.g.U.sel==1
    for j in range(1,6):
        assert tuple(h.g.U.hits[j].values())==(j,0,242+46*(j-1),226,45)
for name,rows in frames.items():
    assert len(rows)==361 and len({r[2:] for r in rows})==1
    step=[]
    for a,b in zip(rows,rows[1:]):
        dx,dy=b[0]-a[0],b[1]-a[1]
        if name=='gui/menu_bg':
            assert a[0]<=0 and a[1]<=0 and a[0]+a[2]>=960 and a[1]+a[3]>=544
            dx,dy=math.remainder(dx,76),math.remainder(dy,76)
            assert abs(dx+76/180)<1e-6 and abs(dy+76/180)<1e-6
        step.append(math.hypot(dx,dy))
    assert min(step)>.01 and max(step)<.61,(name,min(step),max(step))
    print(name,len(step),'changes, step range (pixels)',round(min(step),4),round(max(step),4))
h.g.blit=h.blit
h.tick(touch=(110,350))
assert h.g.U.page=='settings'
h.tick('o')
assert h.g.U.page=='title' and h.g.U.sel==3
h.g.startDDLC(True)
h.tick('x')
assert h.g.U.page=='title' and h.g.U.titleWarm==0
print('PASS title movement, stable controls, warmup and instant skip')
