"""Verify the binary saves copied by save_profile.ps1 without writing to the Vita or its snapshots."""
import hashlib,sys,struct,re
from pathlib import Path
from host import Host

def inspect(root,*,fresh=False):
    h=Host(qa=False,source=True)
    g=h.g
    index=root/'hashes.txt'
    if not index.exists():index=root/'sums.txt'
    files=index.read_text(encoding='ascii').splitlines()
    if fresh:
        assert len(files)==1 and files[0].split()[1]=='profile.sav'
        expected=dict(g.G.settings)
    for entry in files:
        digest,name=entry.split()
        assert re.fullmatch(r'(?:profile|slot\d{1,2})\.(?:sav|bak)',name)
        blob=(root/name).read_bytes()
        assert hashlib.sha256(blob).hexdigest()==digest.lower(),name
        size,check=struct.unpack_from('<II',blob)
        payload=blob[8:]
        assert size==len(payload) and payload.startswith(b'DDLP\3')
        sign=2166136261
        for c in payload:sign=((sign^c)*16777619)&0xffffffff
        assert sign==check,name
        data=g.decode(payload)
        assert data is not None,name
        assert data.settings and data.unlocks if name.startswith('profile') else data.story and data.meta
        g.storage[name.removesuffix('.sav')]=payload
    g.loadProfile()
    if fresh:
        for record in (data,g.G):
            assert record.accepted is False and record.starting is True and record.p.playername==''
            assert record.p.autoload=='' and record.p.playthrough==0 and record.cycle==1
            assert not any(list(record[k].keys()) for k in ('slots','unlocks','playlist','seen','flags','mail'))
            assert dict(record.settings)==expected
            assert set(record.chars.keys())=={'monika','yuri','natsuki','sayori'} and all(record.chars.values())
        print(root.name,'fresh start verified, consent pending, default settings, no name, slots or unlocks')
        return True
    assert g.G.accepted and g.G.p.playername is not None
    g.setLanguage(g.G.settings.language or 1)
    g.initPersistent()
    print(root.name,len(files),'snapshots verified, act',int(g.G.p.playthrough),'collection',g.completion(),
        'boxes',g.G.boxes,'active music seconds',round(g.G.jukeboxTime or 0,1))
    print("Unlocks",sum(bool(v) for v in g.G.unlocks.values()),"mixtape",bool(g.G.unlocks.mixtape))
    for k in sorted(g.G.slots.keys()):
        slot=g.activeSlot(k)
        if not slot:continue
        raw=h.lua.eval('function(k) return decode(storage[k]) end')('slot'+str(k))
        assert raw is not None and (raw.story.b,raw.story.pc)==(slot.block,slot.pc)
        print('Slot',k,raw.story.b,raw.story.pc,raw.story.state)
    return True

if __name__=='__main__':
    for x in sys.argv[1:]:
        if x!='--fresh':inspect(Path(x),fresh='--fresh' in sys.argv)
