"""Audit stable, local Vita logs and captured images. Offline, no controller calls."""
from pathlib import Path
import sys,re
from PIL import Image,ImageStat,ImageChops
from analyze_session import report
from host import Host

root=Path(Path('work/run.txt').read_text(encoding="utf-8-sig").strip())

def get(name,qa):
    log=root/(name+'.log')
    m=report(log)
    assert log.with_suffix('.log.sha256').is_file()
    assert m['normal_exit'] and not m['errors'] and m['media']['misses']=='0'
    assert m['mixer']['errors']==m['mixer']['output_errors']=='0'
    assert m['qa_jumps']==qa
    assert ('DDLPQ0001' if qa else 'DDLP00001') in m['app']
    print(name,m['sha256'],m['timing']['weighted_fps'],'fps')
    return log.read_text(encoding='utf-8')

def played(s,sequence):
    # The last side story label must reach the return to Desktop in gameplay.
    for block in sequence:
        start=s.index('LABEL '+block[0]+' ')
        end=s.index('SCREEN desktop ',start)
        section=s[start:end]
        assert 'SCREEN pause' not in section and 'QA fixture' not in section
        got=re.findall(r'LABEL (\w+) act=\d depth=0',section)
        assert got==block,(block,got)
        assert len(re.findall(r' STATE story sel=\d+ \w+:\d+ line ',section))>120
        print('Completed from Side Stories',', '.join(block))
        s=s[end:]

def sheet(stem,lit):
    with Image.open(root/(stem+'.png')) as im:
        assert im.size==(960,544)
        area=im.convert('RGB').crop((168,4,791,539))
        value=ImageStat.Stat(area.convert('L')).mean[0]
        print(stem,'sheet mean luminance',round(value,2))
        assert value>210 if lit else value<120
        return area

def qa6():
    s=get('386-QA6-stable',['12'])
    played(s,[['sm3','sm4'],['nm1','nm2'],['nm3','nm4'],['sn1','sn2'],['sn3','sn4'],
        ['ym1','ym2'],['ym3','ym4'],['ny1','ny2','ny3'],['ny4','ny5'],['epilogue','pluscredits_start','pluscredits']])
    assert 'STATE story sel=1 sm4:110 line' in s
    opening=s.index('LABEL pluscredits_start')
    closing=s.index('SCREEN desktop',opening)
    assert ' INPUT ' not in s[opening:closing]
    second=lambda i: float(s[s.rfind('\n',0,i)+1:i].split()[0])
    elapsed=second(closing)-second(opening)
    assert 147<elapsed<151
    print('Plus credits',round(elapsed,3),'seconds, no input')
    assert len(re.findall(r'SCREEN reader ',s[closing:]))==9
    h=Host(qa=False)
    snap=(root/'QA6-saves'/'profile.sav').read_bytes()
    a=h.g.decode(snap[8:])
    assert all(a.mail[k] for k in range(1,10))
    print('All nine QA messages opened and read status persisted')
    sheet('342b-regplus-paper',False)
    sheet('354-QA6-stain',True)
    return sheet('356-QA6-trustpaper',True)

def trust():
    for source,delivery in [('354-QA6-stain','397-r2-first-paper'),
                           ('356-QA6-trustpaper','398-r2-second-paper'),
                           ('356-QA6-trustpaper','399-r2-paper-recheck')]:
        reference=sheet(source,True)
        actual=sheet(delivery,True)
        assert reference.size==actual.size==(623,535)
        assert ImageChops.difference(actual,reference).getbbox() is None
        print(delivery,'0 changed pixels across the 623 x 535 paper comparison')

def regular(name):
    s=get(name,[])
    initial=get('346-regular-trust',[])
    played(initial,[['sm1','sm2']])
    assert 'UNLOCK sm_part2 48%' in initial
    played(s,[['sm3','sm4'],['sy1','sy2'],['sy3','sy4']])
    assert s.index('LABEL sm3 ')<s.index('STATE story sel=1 sm4:110 line')<s.index('UNLOCK sm_exclusive ')
    assert s.index('STATE sides sel=2  act=4 confirm')<s.index('LABEL sy1 ')<s.index('UNLOCK sy_part2 ')<s.index('LABEL sy3 ')<s.index('UNLOCK sy_exclusive ')
    for key in ('bgm_hugenergy','bgm_lavendermist','bgm_piecebypiece'):
        assert 'UNLOCK '+key+' ' in s
    print('PASS Trust and Understanding in the regular game, natural unlocks with no QA jumps')
    return s


def ordered(log,*cues):
    pos=0
    for cue in cues:
        pos=log.index(cue,pos)+len(cue)

def compare(first,second,box):
    frames=[]
    for name in (first,second):
        with Image.open(root/(name+'.png')) as frame:
            assert frame.size==(960,544)
            frames.append(frame.convert('RGB').crop(box))
    assert not ImageChops.difference(*frames).getbbox(),(first,second)
    print(first,second,'0 changed pixels in',frames[0].size,'crop at',box[:2])

def read_save(g,folder,name='profile'):
    data=(root/folder/(name+'.sav')).read_bytes()
    record=g.decode(data[8:])
    assert record is not None
    return record

def word_test(g,log):
    import csv
    table={entry[1]:entry for entry in g.Words.values()}
    with (root/'word-picks.tsv').open(encoding='utf-8-sig') as f:
        rows=list(csv.DictReader(f,delimiter='\t'))
    assert len(rows)==len(set(row['word'] for row in rows))==20
    score=[0]*3
    for i,row in enumerate(rows,1):
        cell=int(row['cell'])
        assert int(row['turn'])==i and 1<=cell<=10
        a,b=[root/f'455-poem-{k:02d}.log' for k in (i,i+1)]
        with Image.open(a.with_suffix('.png')) as img:
            assert img.size==(960,544)
            img.verify()
        before=a.read_text(encoding='utf-8')
        after=b.read_text(encoding='utf-8')
        assert log.startswith(after) and after.startswith(before)
        assert f'poem:47 poetry {i} act=0' in before
        events=re.findall(r' INPUT (.*)',after[len(before):])
        x,y=470+254*((cell-1)//5),138+67*((cell-1)%5)
        assert events==[f'held=0000 new=0000 touch={x},{y}','held=0000 new=0000 touch=-1,-1'],events
        for j,key in enumerate(('sayori','natsuki','yuri')):
            value=table[row['word']][2+j]
            assert int(row[key])==value
            score[j]+=value
    assert score==[60,35,25]
    ordered(log,'UNLOCK perfect_poem_sayori 54%','WINNER sayori 60/35/25','SAVE 37 ch1_main 8','LABEL sayori_exclusive_1','SAVE 1 poemresponse_start2 47')
    print('All 20 touchscreen selections, releases, word-table scores and next branch verified',score)

def restart(first):
    log=get('462-r2-restart',[])
    ordered(first,'UNLOCK change_wallpaper 53%','JUKEBOX 22 p9 2:59','JUKEBOX 21 p8 0:00',
            'JUKEBOX 21 p8 2:18','JUKEBOX 21 p8 0:00','PAUSE TRACK 21 0:27','JUKEBOX 21 p8 0:27')
    ordered(log,'STATE login','STATE music sel=1  act=4','VIRTUAL READ traceback.txt',
            'VIRTUAL READ game/poemwords.txt','STATE files sel=5  act=4 confirm',
            'STATE desktop sel=3  act=4','STATE files sel=5  act=4 confirm',
            'STATE title sel=1  act=0','STATE slots sel=1  act=0','STATE music sel=1  act=0')
    h=Host(qa=False,source=False)
    g=h.g
    before=read_save(g,'DDLP00001-r2-regular-plus')
    after=read_save(g,'DDLP00001-r2-branch')
    assert before.p.playthrough==4 and after.p.playthrough==0 and before.cycle+1==after.cycle
    assert before.wall==after.wall==72
    assert dict(before.playlist)==dict(after.playlist)=={1:22,2:21}
    assert dict(before.viewed)==dict(after.viewed)=={5:True,71:True,72:True}
    assert set(before.unlocks.keys())<=set(after.unlocks.keys())
    assert set(before.slots.keys())=={0,36,37} and set(after.slots.keys())=={1,37}
    assert not before.chars.monika and all(after.chars[k] for k in ('monika','sayori','natsuki','yuri'))
    assert after.p.playername=='Ivy'
    print('Wallpaper, viewed pictures, playlist and collection persisted. Characters restored. New cycle',after.cycle)
    word_test(g,log)
    return g


def manual(g,name,folder):
    s=get(name,[])
    ordered(s,'LOAD 1 poemresponse_start2 47','choice  act=0 confirm choices=4',
            'choice  act=0 choices=4','CHOICE poemresponse_start2 1 -> 13','LABEL ch1_s_good',
            'showpoem:26 paper  act=0 scroll=1','choice  act=0 choices=3',
            'STATE slots sel=1 poemresponse_start2:47 choice  act=0 confirm',
            'STATE slots sel=1 poemresponse_start2:47 choice  act=0'+'\n',
            'STATE slots sel=1 poemresponse_start2:47 choice  act=0 confirm','LOAD 37 ch1_main 8',
            'choice  act=0 choices=4','CHOICE poemresponse_start2 2 -> 21','LABEL ch1_n_med',
            'LABEL ch1_s_good','LABEL ch1_y_bad','LABEL ch1_m_start','CHOICE ch1_end 1 -> 171',
            'LABEL ch1_end_natsuki','POETRY day=1','SAVE 0 poem 47','UNLOCK poem_word_horror 54%')
    # Only the small animated arrow changes at the foot of the screen.
    compare('456-r2-choice','468-r2-restored',(0,0,960,469))
    compare('455-poem-21','476-r2-autoload',(0,0,960,469))
    profile=read_save(g,folder)
    assert set(profile.slots.keys())=={0,37} and profile.unlocks.poem_word_horror
    game=read_save(g,folder,'slot0').story.game
    assert game.turn==3 and set(game.picks.keys())=={'parfait','anger'}
    assert [game.score[i] for i in range(1,4)]==[4,6,2]
    assert g.Words[game.list[24]][1]=='horror' and not game.picks['horror']
    print('Manual load, cancellation and deletion, independent autosave and alternate sharing order verified')
    print('Quick slot retained two selected words, 4/6/2. Later unlock retained in the profile.')
    return game


def second_poem(g,game,log):
    # The first two inputs were made with the D-pad and stick before saving.
    cells=[4,5,3,1,1,5,9,6,5,7,9,2,3,5,7,8,8,7,6,10]
    compare('489-r2-second-03','501-r2-grid-restored',(339,0,878,544))
    ordered(log,'LOAD 0 poem 47','STATE story sel=1 poem:47 poetry 3 act=0')
    segment=log.split('LOAD 0 poem 47',1)[1].split(' WINNER ',1)[0]
    turns=[int(k) for k in re.findall(r' STATE story sel=1 poem:47 poetry (\d+)',segment)]
    assert turns==list(range(3,21)),turns
    actual=re.findall(r' INPUT held=0000 new=0000 touch=(\d+),(\d+)',segment)
    expected=[(str(470+254*((i-1)//5)),str(138+67*((i-1)%5))) for i in cells[2:]]
    assert actual==expected
    score=[0,5,0] # Natsuki was selected in the previous chapter.
    for turn,cell in enumerate(cells):
        w=g.Words[game.list[turn*10+cell]]
        assert w[3]==3
        for j in range(3):score[j]+=w[j+2]
    assert score==[36,65,24] and 'WINNER natsuki 36/65/24' in log
    print('Second poem on a cold load, 2 initial choices and 18 touches, including +5',score)


def side_and_mail(g,game,name,folder):
    s=get(name,[])
    second_poem(g,game,s)
    ordered(s,'UNLOCK perfect_poem_natsuki 55%','SAVE 37 ch2_main 7','LABEL natsuki_exclusive_1',
            'UNLOCK natsuki_exclusive1 56%','STATE mail sel=1','STATE reader sel=1',
            'STATE sides sel=3','LABEL nm1 ','SAVE 1 nm1 17','STATE restore sel=1',
            'LOAD 1 nm1 17','LABEL nm2 ','UNLOCK nm_part2 58%','LABEL nm3 ',
            'LABEL nm4 ','UNLOCK nm_exclusive ','nm4:272 delay  act=0\n',
            'UNLOCK bgm_mysongyournotepiano 60%','nm4:355 line  act=0\n','SCREEN desktop ')
    compare('512-r2-respect-dialogue','519-r2-side-reload',(0,0,960,469))
    played(s,[['nm3','nm4']])
    start=s.index('nm4:272 delay  act=0\n')
    finish=s.index('nm4:355 line  act=0\n',start)
    assert ' INPUT ' not in s[start:finish]
    second=lambda i: float(s[s.rfind('\n',0,i)+1:i].split()[0])
    elapsed=second(finish)-second(start)
    assert 54<elapsed<58
    print('Timed scene in Respect',round(elapsed,3),'seconds, no input')
    before=read_save(g,'DDLP00001-r2-quick')
    after=read_save(g,folder)
    assert before.cycle+1==after.cycle and not before.mail[1] and after.mail[1]
    assert not before.unlocks.email_1 and after.unlocks.email_1
    assert after.mail[2] and after.unlocks.email_2 and not after.unlocks.email_3
    assert not before.unlocks.sidestory3 and after.unlocks.sidestory3
    assert set(after.slots.keys())=={1} and after.slots[1].side=='nm1'
    assert after.slots[1].cycle==before.cycle and not after.p.playername
    print('Mail unlocked and marked read. Only the side-story slot remained active after reset.')

if __name__=='__main__':
    qa6()
    trust()
    if len(sys.argv)>1:
        g=restart(regular(sys.argv[1]))
        game=manual(g,'497-r2-manual','DDLP00001-r2-quick')
        side_and_mail(g,game,'529-r2-side-complete','DDLP00001-test-saves')
