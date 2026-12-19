"""Verify the assembled app, metadata, assets, and the QA/release separation without a console."""
from build import ID,version,title,work,out,qa,digest,sfo
from pathlib import Path
import zipfile,json
from lupa.lua54 import LuaRuntime

def main():
    vpk=Path('outputs')/ID/(ID+'.vpk')
    manifest=json.loads(vpk.with_suffix('.json').read_text())
    assert (manifest['id'],manifest['version'],manifest['title'])==(ID,version,title)
    assert manifest['sha256']==digest(vpk.read_bytes())
    files={'eboot.bin':out/'eboot.bin','sce_sys/param.sfo':out/'param.sfo','sce_sys/icon0.png':work/('icon_qa.png' if qa else 'icon.png'),'media.bin':work/'media.bin','licenses.txt':Path('third_party/NOTICE.txt')}
    for k in ('bg.png','startup.png','template.xml'):
        files['sce_sys/livearea/contents/'+k]=work/'live'/k
    with zipfile.ZipFile(vpk) as archive:
        assert sorted(archive.namelist())==sorted(files)==sorted(manifest['members'])
        for member,path in files.items():
            raw=archive.read(member)
            assert raw and raw==path.read_bytes() and manifest['members'][member]==digest(raw),member
            print(digest(raw),member,len(raw))
        fields=sfo(archive.read('sce_sys/param.sfo'))
        assert (fields['TITLE_ID'],fields['APP_VER'],fields['TITLE'])==(ID,version,title)
        assert archive.read('eboot.bin').startswith(b'SCE\0')
        assert archive.read('media.bin').startswith(b'DDLP1000')
    source=['work/game/'+k+'.lua' for k in ['assets','script','languages']]
    source+=['src/'+k+'.lua' for k in ['state','locale','vm','draw','desktop','menu','effects','play']]
    if qa:source.append('src/qa.lua')
    source.append('src/app.lua')
    expected=b'\n'.join(Path(p).read_bytes() for p in source)
    assert (out/'bundle.lua').read_bytes()==expected
    LuaRuntime().compile(expected)
    elf=(out/'game.elf').read_bytes()
    assert expected in elf and elf.startswith(b'\x7fELF')
    for needle in (b'MOTION frames=',b'QA fixture ',b'QA checkpoints',b'QA FILE ',b'Timed poem at word 19',b'function qaEvent',b'function drawQA',b'ux0:data/DDLPQ0001'):
        assert (needle in elf)==qa,needle
    assert (b'ux0:data/DDLP00001' in elf)==(not qa)
    for k in ('hidden.png','locales.bin'):
        data=(work/'game'/k).read_bytes()
        assert len(data)>100 and data in elf
    print('PASS',ID,version,title,manifest['sha256'],'bundle',digest(expected))
if __name__=='__main__':main()
