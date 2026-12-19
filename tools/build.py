from pathlib import Path
import struct,hashlib,subprocess,os,sys,concurrent.futures,zipfile,json,shutil
root=Path(__file__).resolve().parents[1]
os.chdir(root)
qa='--qa' in sys.argv
ID='DDLPQ0001' if qa else 'DDLP00001'
title='DDLC Plus QA' if qa else 'DDLC Plus!'
version='01.00'
work=Path('work')
out=work/ID
out.mkdir(exist_ok=True)
common=work/'obj'
common.mkdir(exist_ok=True)
sdk=Path(os.environ['VITASDK'])
os.environ['PATH']=str(sdk/'bin')+os.pathsep+os.environ['PATH']
lua=Path('third_party/lua-5.4.8/src')
vita=Path('third_party/libvita2d/libvita2d')
def run(*a):
    subprocess.run([str(x) for x in a],check=True)
flags=['-std=gnu11','-O3','-ffunction-sections','-fdata-sections','-fno-strict-aliasing','-fcommon','-I'+str(lua),'-I'+str(vita/'include'),'-Ithird_party','-D_DEFAULT_SOURCE','-Wno-incompatible-pointer-types']
def compile_one(p):
    obj=(out if p.name=='main.c' else common)/(p.stem+'.o')
    headers=[Path('src/text.h')] if p.name=='media.c' else []
    if not obj.exists() or obj.stat().st_mtime<max(q.stat().st_mtime for q in [p,Path(__file__),*headers]):
        args=[*flags]
        if p.name=='main.c':args.extend(['-DBUILD="'+version+('-QA' if qa else '')+'"']+(['-DQA'] if qa else []))
        run('arm-vita-eabi-gcc',*args,'-c',p,'-o',obj)
    return obj
def sfo(data):
    magic,version,keys,values,count=struct.unpack_from('<4s4I',data)
    assert magic==b'\x00PSF' and version==0x101
    m={}
    for i in range(count):
        key,kind,size,_,off=struct.unpack_from('<HHIII',data,20+16*i)
        if kind==0x0204:
            name=data[keys+key:data.index(0,keys+key)].decode()
            m[name]=data[values+off:values+off+size].rstrip(b'\0').decode()
    return m
def digest(data):return hashlib.sha256(data).hexdigest()
def build():
    files=[p for p in lua.glob('*.c') if p.stem not in 'lua luac loslib liolib loadlib ldblib linit lcorolib'.split()]
    files+=[vita/'source'/(k+'.c') for k in ['vita2d','vita2d_texture','vita2d_draw','utils']]
    files+=[Path('src/main.c'),Path('src/media.c')]
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        objs=list(pool.map(compile_one,files))
    if '--probe' in sys.argv:code=b'function tick() return true end\n'
    else:
        scripts=['work/game/assets.lua','work/game/script.lua','work/game/languages.lua','src/state.lua','src/locale.lua','src/vm.lua','src/draw.lua','src/desktop.lua','src/menu.lua','src/effects.lua','src/play.lua']
        if qa:scripts+=['src/qa.lua']
        scripts+=['src/app.lua']
        code=b'\n'.join(Path(p).read_bytes() for p in scripts)
        from lupa.lua54 import LuaRuntime
        LuaRuntime().compile(code)
    (out/'bundle.lua').write_bytes(code)
    (out/'embed.S').write_text('.section .rodata\n.balign 4\n.global game_start\n.global game_end\ngame_start:\n.incbin "'+out.as_posix()+'/bundle.lua"\ngame_end:\n.balign 4\n.global virtual_png\n.global virtual_png_end\nvirtual_png:\n.incbin "work/game/hidden.png"\nvirtual_png_end:\n')
    with (out/'embed.S').open('a') as f:
        f.write('.balign 4\n.global locales_start\n.global locales_end\nlocales_start:\n.incbin "work/game/locales.bin"\nlocales_end:\n')
    libs='m SceDisplay_stub SceGxm_stub SceIofilemgr_stub SceCtrl_stub SceTouch_stub SceAppMgr_stub SceCommonDialog_stub SceSysmodule_stub SceAudio_stub SceKernelThreadMgr_stub SceRtc_stub SceLibKernel_stub SceProcessmgr_stub'
    run('arm-vita-eabi-gcc','-Wl,-q,-z,nocopyreloc,--gc-sections',*objs,out/'embed.S',*sorted((vita/'shader/compiled').glob('*.o')),*['-l'+l for l in libs.split()],'-o',out/'game.elf')
    run('vita-elf-create',out/'game.elf',out/'game.velf')
    run('vita-make-fself','-c','-s',out/'game.velf',out/'eboot.bin')
    if '--probe' in sys.argv:return
    run('vita-mksfoex','-s','TITLE_ID='+ID,'-s','APP_VER='+version,title,out/'param.sfo')
    dest=Path('outputs')/ID
    dest.mkdir(exist_ok=True)
    members={'eboot.bin':out/'eboot.bin','sce_sys/param.sfo':out/'param.sfo','sce_sys/icon0.png':work/('icon_qa.png' if qa else 'icon.png'),'media.bin':work/'media.bin','licenses.txt':Path('third_party/NOTICE.txt')}
    for name in ['template.xml','bg.png','startup.png']:
        members['sce_sys/livearea/contents/'+name]=work/'live'/name
    vpk=dest/(ID+'.vpk')
    with zipfile.ZipFile(out/'build.vpk','w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for name,path in members.items():z.write(path,name,compress_type=zipfile.ZIP_STORED if name=='media.bin' else zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(out/'build.vpk') as z:
        assert sorted(z.namelist())==sorted(members)
        for k,path in members.items():assert z.read(k)==path.read_bytes() and z.getinfo(k).file_size>0
        assert z.read('eboot.bin').startswith(b'SCE\0')
        m=sfo(z.read('sce_sys/param.sfo'))
        assert (m['TITLE_ID'],m['APP_VER'],m['TITLE'])==(ID,version,title)
        info=dict(id=ID,version=version,title=title,sha256=digest((out/'build.vpk').read_bytes()),members={k:digest(z.read(k)) for k in members})
    if vpk.exists() and digest(vpk.read_bytes())!=info['sha256']:
        old=work/'archive'/ID/digest(vpk.read_bytes())[:12]
        old.mkdir(exist_ok=True,parents=True)
        for p in dest.glob(ID+'.*'):shutil.copy2(p,old/p.name)
    (out/'build.vpk').replace(vpk)
    (dest/(ID+'.json')).write_text(json.dumps(info,indent=2))
    print(vpk,info['sha256'])
if __name__=='__main__':build()
