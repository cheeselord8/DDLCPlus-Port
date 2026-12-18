from pathlib import Path
import UnityPy,collections,json,sys,hashlib
base=next(Path('.').glob('Doki*/*_Data'))
out=Path('work/inventory')
out.mkdir(exist_ok=True)
def load(p):
 if p.suffix=='.cy':
    raw=p.read_bytes()
    b=raw[0]^85
    return UnityPy.load(raw.translate(bytes(i^b for i in range(256))))
 return UnityPy.load(str(p))
if __name__=='__main__':
 for p in ([base/'resources.assets',base/'sharedassets2.assets',base/'sharedassets1.assets',base/'level1',base/'level2',base/'sharedassets0.assets']+list(base.rglob('*.cy'))):
    try:
        env=load(p)
        print(p.name,collections.Counter(o.type.name for o in env.objects).most_common(10),flush=True)
        with (out/(p.name+'.txt')).open('w',encoding='utf8') as f:
          for o in env.objects:
            try: name=o.peek_name() or ''
            except: name=''
            print(o.type.name,o.path_id,o.byte_size,name,file=f)
            if o.type.name=='TextAsset':
              dst=out/p.name
              dst.mkdir(exist_ok=True)
              raw=o.read().m_Script.encode('utf8','surrogateescape')
              (dst/f'{o.path_id}.bin').write_bytes(raw)
    except Exception as e: print('ERROR',p,e,flush=True)
