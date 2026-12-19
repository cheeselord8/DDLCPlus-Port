"""Use the game's string keys, including duplicates of the same English line."""
from story import L
labels=['persistent','poetrywords']+sorted(k for k in L if k not in ('persistent','poetrywords'))
keys=[(b,k) for b in labels for k in L[b]]
index={key:i+1 for i,key in enumerate(keys)}
assert len(keys)==16174 and len(L['poetrywords'])==228 and len(L['persistent'])==732
poem_keys={
    'poem_n1':(151,152),'poem_y1':(164,165),'poem_y2':(153,154),'poem_n2':(155,156),
    'poem_s2':(157,158),'poem_s3':(159,160),'poem_s1':(161,162),'poem_n23':(0,163),
    'poem_y3b':(167,168),'poem_n3b':(169,170),'poem_m22':(171,172),'poem_m21':(173,174),
    'poem_m1':(173,175),'poem_m2':(171,176),'poem_m3':(177,178),'poem_m4':(179,180),
    'poem_n3':(181,182),'poem_y3':(183,184),'poem_y23':(185,186),'poem_y22':(187,188),
    'poem_n2b':(189,190),'poem_ps1':(191,192),'poem_ps2':(193,194),'poem_ps3':(0,195),
    'poem_pm1':(0,196),'poem_pn1':(197,198)
}
