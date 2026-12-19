"""Replay-free release evidence check. Reads only logs and saved screenshots."""
from pathlib import Path
import collections
import itertools
import re
import sys
from analyze_session import report
from PIL import Image,ImageChops

run=Path(Path('work/run.txt').read_text(encoding="utf-8-sig").strip())

def get(label):
    src=run/(label+'.log')
    data=report(src)
    assert 'START ux0:data/DDLP00001 build=01.00' in data['app']
    assert not data['errors'] and not data['qa_jumps']
    if data['normal_exit']:
        assert src.with_suffix('.log.sha256').is_file()
    return data,src.read_text(encoding='utf-8')

def check_cold():
    a,text=get('160-regular-first')
    assert a['normal_exit']
    assert {s.split(' ',1)[0] for s in a['saves']}=={'0','36','37'}
    block=next(s.rsplit(' ',1)[0] for s in a['saves'] if s.startswith('36 '))
    assert 'LOAD '+block+'\n' in get('170-regular-loaded')[1]
    # Compare the background, the name area and both lines of the restored
    # dialogue at native resolution. Leave out the moving page indicator.
    images=[]
    for base in ('156-regular-save','170-regular-loaded'):
        with Image.open(run/(base+'.png')) as img:
            assert img.size==(960,544)
            images.append(img.convert('RGB').crop((0,0,960,469)))
    delta=ImageChops.difference(*images)
    changed=sum(pixel!=(0,0,0) for pixel in delta.get_flattened_data())
    print('Cold load',block,'changed pixels in 960 x 469 comparison',changed)
    assert not changed

def rounds(text):
    results=[]
    for part in text.split(' POETRY day=')[1:]:
        data=part.split(' WINNER ',1)
        if len(data)<2:continue
        turns=[int(k) for k in re.findall(r' STATE story sel=1 poem:\d+ poetry (\d+)',data[0])]
        assert [n for n,_ in itertools.groupby(turns)]==list(range(1,21)),turns
        winner=data[1].splitlines()[0]
        results.append(winner)
    print('Poems with all 20 pages shown',len(results))
    for k,item in enumerate(results):print(k+1,item)
    return results

def score_test(log):
    from host import Host
    h=Host(qa=False,source=False)
    table={entry[1]:entry for entry in h.g.Words.values()}
    # Manual reading of the regular game's third set of screens (205-word-01..20).
    words='skirt jumpy kitty ocean candy socks valentine doki-doki cute marshmallow fluffy pout boop games pink strawberry anime parfait swimsuit chocolate'.split()
    ids=[6,2,8,2,4,8,3,8,6,3,1,5,6,9,4,5,2,10,5,8]
    assert len(set(words))==20 and len(ids)==20
    for i,cell in enumerate(ids,1):
        a,b=[run/f'205-word-{n:02d}.log' for n in (i,i+1)]
        image=a.with_suffix('.png')
        with Image.open(image) as img:
            assert img.size==(960,544)
            img.verify()
        before=a.read_bytes()
        after=b.read_bytes()
        assert after.startswith(before)
        changes=after[len(before):].decode()
        x,y=470+254*((cell-1)//5),138+67*((cell-1)%5)
        assert f' INPUT held=0000 new=0000 touch={x},{y}\n' in changes
        assert ' INPUT held=0000 new=0000 touch=-1,-1' in changes
        assert f'poem:47 poetry {i} act=0' in before.decode()
        assert log.startswith(after.decode())
    score='/'.join(str(sum(int(table[k][idx]) for k in words)) for idx in (2,3,4))
    assert f'WINNER natsuki {score}' in log
    assert 'UNLOCK poem_each_char ' in log
    print('Third poem scores from word table and all 20 manually reviewed pages match',score)

def credits(log):
    def cue(name):
        m=re.search(r'^([0-9.]+) frame=(\d+) LABEL '+name+r' act=4 ',log,re.M)
        assert m,name
        return float(m[1]),int(m[2]),m.start()
    start,opening,i=cue('credits')
    roll,middle,j=cue('credits2')
    end,last,k=cue('postcredits_loop')
    assert i<j<k and ' INPUT ' not in log[i:k]
    assert 218<end-start<225 and 123<end-roll<129
    print('Credits from first cue through the post-credit sequence, no inputs',
          round(end-start,3),'seconds',last-opening,'frames',round((last-opening)/(end-start),2),'fps')
    print('Staff roll',round(end-roll,3),'seconds',last-middle,'frames')
    samples=list(map(int,re.findall(r' MEDIA audio_buffers=(\d+)',log[i:k])))
    assert len(samples)>10 and all(a<b for a,b in zip(samples,samples[1:]))
    print('Credits audio buffers',samples[0],samples[-1])

def inspect(label,strict=True):
    info,log=get(label)
    print(label,info['sha256'])
    check_cold()
    poems=rounds(log)
    if len(poems)>=3:score_test(log)
    markers=[]
    for row in log.splitlines():
        m=re.search(r'STATE (\w+) sel=\d+ .*?act=(\d+)',row)
        if m and m[1] in ('story','title','desktop','login','bios'):
            pair=(m[1],int(m[2]))
            if not markers or markers[-1]!=pair:markers.append(pair)
    print('Observed transitions',' '.join('%s/%d'%p for p in markers))
    counts=collections.Counter()
    for line in log.splitlines():
        m=re.search(r' STATE story sel=\d+ (\w+):(\d+) (\w+)\b',line)
        if not m:continue
        pos=tuple(m.groups())
        counts[pos]+=1
    print('Distinct line positions',sum(s[2]=='line' for s in counts),
          'choices taken',len(info['choices']),'poems displayed',len(re.findall(r' LABEL showpoem ',log)))
    print('Distinct jumps',len(info['labels']),'new unlocks',len(info['unlocks']))
    print('Buttons / taps',info['button_events'],info['touch_events'],'release events',info['releases'])
    print('FPS',info['timing'])
    assert 'LOAD 36 ch0_main 14' in log
    assert 'CHOICE ch1_end 3 -> 175' in log and 'LABEL ch1_end_sayori ' in log
    assert info['timing']['weighted_fps']>0 and info['media']['misses']=='0'
    assert info['mixer']['errors']==info['mixer']['output_errors']=='0'
    if 'postcredits_loop' in info['labels']:credits(log)
    if not strict:return
    assert info['normal_exit']
    assert len(poems)==7 and poems[-1].startswith('monika ')
    expected=[('bios',0),('login',0),('desktop',0),('title',0),('story',0),('title',1),
              ('story',2),('story',3),('desktop',3),('story',3),('title',4),('story',4),('desktop',4)]
    it=iter(markers)
    assert all(p in it for p in expected),markers
    for b in ('sayori_load_fail','act_2','perfect_poem_monika','game_complete','final_message'):
        assert b in info['unlocks'],b
    for b in ('ch30_waitloop','ch30_endb','ch40_main','credits','credits2','postcredits_loop'):
        assert b in info['labels'],b
    assert 'VIRTUAL DELETE monika.chr' in log
    locked=log.index('TIMED FILE 12:54 LOCKED DDLC.txt')
    opened=log.index('TIMED FILE 12:55 OPEN DDLC.txt')
    assert locked<opened<log.index('VIRTUAL READ internal/4/0/4/DDLC.txt')
    print('Real clock rejected DDLC.txt at 12:54 and opened it at 12:55')
    assert 'CHOICE ch23_end 10 -> 178' in log
    buttons=re.findall(r' CHOICE ch21_end (\d+) ->', log)
    assert buttons==list('121212121')
    assert all(f'special{i}' in info['unlocks'] for i in [9,10,11])
    assert 'ch30_noskip' in info['labels']
    assert 'yuri_kill_2:50 line  act=2 auto' in log and 'yuri_kill_2:50 line  act=2 fast' in log
    topic=re.search(r'([\d.]+) frame=\d+ LABEL ch30_waitloop .*?\n([\d.]+) frame=\d+ LABEL (ch30_\d+) ',log,re.S)
    assert topic
    elapsed=float(topic[2])-float(topic[1])
    print('Time to first random topic',topic[3],round(elapsed,2),'seconds')
    assert 24<elapsed<27
    assert 'STATE reader ' in log
    print('PASS regular four-act Vita playthrough, cold load and exit, no QA checkpoints')

if __name__=='__main__':
    inspect(sys.argv[1],'--partial' not in sys.argv)
