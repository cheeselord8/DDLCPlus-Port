from inventory import *
import subprocess,imageio_ffmpeg,io,wave,gc
out=Path('work/audio')
out.mkdir(exist_ok=True)
ff=imageio_ffmpeg.get_ffmpeg_exe()
for n in ('bgm-coarse','bgm-coarse_00','bgm-ddlcplus-coarse','sfx-coarse','gui','sharedassets1.assets','sharedassets2.assets'):
    e=load(next(base.rglob(n+'.cy')) if not n.endswith('assets') else base/n)
    for o in e.objects:
        if o.type.name!='AudioClip':continue
        a=o.read()
        name=a.m_Name
        dst=out/(name+'.ogg')
        if dst.is_file() and dst.stat().st_size>64:continue
        wavefile=next(iter(a.samples.values()))
        print(n,name,round(a.m_Length,1),len(wavefile),flush=True)
        args=[ff,'-v','error','-i','pipe:0','-vn','-ar','24000','-ac',str(min(a.m_Channels,2)),'-c:a','libvorbis','-q:a','3','-y',str(dst)]
        subprocess.run(args,input=wavefile,check=True)
    del e
    gc.collect()
print('Done',sum(f.stat().st_size for f in out.iterdir()))
