"""Summarize in-app frame counters, typed inputs and backend stats in a downloaded Vita session log."""
from pathlib import Path
import sys,hashlib,statistics,collections,re,json

def report(path):
    raw=path.read_bytes()
    source=raw.decode('utf-8')
    dig=hashlib.sha256(raw).hexdigest()
    marker=path.with_suffix('.log.sha256')
    if marker.is_file():assert marker.read_text(encoding="utf-8-sig").strip().lower()==dig
    lines=source.splitlines()
    def find(pattern):return re.findall(' frame=[0-9]+ '+pattern,source)
    perf=[(float(t),int(n),float(rate),int(mem)) for t,n,rate,mem in find(r'TIMING seconds=([\d.]+) frames=(\d+) fps=([\d.]+) lua_kb=(\d+)')]
    field=lambda t:{k:v for k,v in re.findall(r'(\w+)=([-0-9,.]+)',t)}
    media=[field(row) for row in find(r'MEDIA (.*)')]
    mixer=[field(row) for row in find(r'MIXER (.*)')]
    events=find(r'INPUT held=(\w+) new=(\w+) touch=(-?\d+),(-?\d+)')
    issues=[s for s in lines if re.search(r' (?:ERROR\b|WRITE ERROR|BLIT MISS|NO AUDIO|Invalid media archive|.*decode failed|.*allocation failed)',s)]
    result=dict(name=path.name,sha256=dig,app=lines[0],last=lines[-1],normal_exit=lines[-1].endswith(' EXIT'),
        errors=issues,qa_jumps=find(r'QA fixture (\d+)'),languages=find(r'LANGUAGE (\S+)'),
        screens=sorted(set(find(r'STATE (\w+)'))),unlocks=find(r'UNLOCK (\S+)'),
        labels=sorted(set(find(r'LABEL (\S+)'))),choices=find(r'CHOICE (.*)'),poems=find(r'WINNER (.*)'),
        saves=find(r'SAVE (.*)'),loads=find(r'LOAD (.*)'),
        button_events=sum(b!='0000' for a,b,x,y in events),touch_events=sum(x!='-1' for a,b,x,y in events),
        releases=sum(a=='0000' and x=='-1' for a,b,x,y in events))
    if perf:
        seconds,frames,rates,mem=zip(*perf)
        result['timing']=dict(samples=len(perf),seconds=round(sum(seconds),3),frames=sum(frames),
            weighted_fps=round(sum(frames)/sum(seconds),2),median_fps=round(statistics.median(rates),2),
            min_fps=min(rates),max_fps=max(rates),peak_lua_kib=max(mem))
    if media:result['media']=media[-1]
    if mixer:result['mixer']=mixer[-1]
    queue=[field(row) for row in find(r'AUDIO_QUEUE (.*)')]
    motion=[field(row) for row in find(r'MOTION (.*)')]
    if queue:result['audio_queue']=queue[-1]
    if motion:result['motion']=motion
    return result

if __name__=='__main__':
    for name in sys.argv[1:]:
        src=Path(name)
        r=report(src)
        print(src.name,r['sha256'])
        print(r.get('timing'))
        print(r.get('media'),r.get('mixer'))
        if 'audio_queue' in r:print('Audio queue',r['audio_queue'])
        if 'motion' in r:print('Title',r['motion'][-1])
        print('Button events',r['button_events'],'touch',r['touch_events'],'released',r['releases'],'issues',len(r['errors']),'normal exit',r['normal_exit'])
        src.with_suffix('.stats.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
        assert not r['errors'] and r['normal_exit'] and r['media']['misses']=='0'
        if 'mixer' in r:assert r['mixer']['errors']==r['mixer']['output_errors']=='0' and r['mixer']['status']=='1'
