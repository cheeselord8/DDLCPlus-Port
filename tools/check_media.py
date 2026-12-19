"""Independently decode all the packaged images and sounds used by the game."""
import io,sys
import soundfile as sf
from host import Host

def validate(h):
    g=h.g
    regions=set()
    empty=[]
    for name,p in g.Tex.items():
        off,n,w,height,x,y,width,rows=(p[i] for i in range(1,9))
        if off>=0:
            regions.add((off,n))
        else:
            assert name=='files/hidden' and off==-1
        assert 0<=x<x+width<=w and 0<=y<y+rows<=height,name
        image=h.bitmap(off,n)
        assert image.size==(width,rows),name
        if not image.getbbox():empty.append(name)
    print(len(list(g.Tex)),'image keys decoded, including the hidden image and sprite cuts')
    assert not empty,('Unexpected transparent images',empty)
    lengths={}
    seconds=0
    silent=[]
    for key,p in g.Snd.items():
        off,n=p[1],p[2]
        regions.add((off,n))
        h.media.seek(off)
        content=h.media.read(n)
        assert content.startswith(b'OggS') and len(content)==n
        with sf.SoundFile(io.BytesIO(content)) as f:
            assert f.samplerate==24000 and f.channels in (1,2) and f.subtype=='VORBIS'
            samples=0
            signal=0
            for block in f.blocks(blocksize=65536,dtype='float32'):
                samples+=len(block)
                signal=max(signal,abs(block).max())
            assert samples==f.frames and samples>0,key
            lengths[key]=samples/f.samplerate
            seconds+=lengths[key]
            if not signal:silent.append(key)
    for k,item in g.Audio.items():
        assert not item[1] or item[1] in lengths,(k,item[1])
    for n,item in g.Songs.items():
        name=item[7][1]
        assert abs(lengths[name]-item[9])<=.51,(n,name)
    assert not silent,('Unexpected silent streams',silent)
    print(len(lengths),'audio streams,',round(seconds,2),'seconds decoded')
    print(len(g.Songs),'Music durations agree with the source track list')
    end=8
    for off,n in sorted(regions):
        assert off==end,(off,end)
        end=off+n
    assert end==g.ArchiveLength==g.MediaSize
    print('PASS',len(regions),'unique assets cover all',end,'bytes with header')
if __name__=='__main__':validate(Host(qa=False,source='--built' not in sys.argv))
