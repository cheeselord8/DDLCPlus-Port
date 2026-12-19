"""Send one story input or close a poem and resume Skip, then observe.

Only the ordinary game is supported. Requires an unchanged script state, prior
release and the previous log as an evidence prefix. Does not advance any
system menu, desktop item, QA screen or saved data prompt.
"""
import re,sys,time
from check_vita import checkpid, state, host, run, vita

APP="DDLP00001"
release='INPUT held=0000 new=0000 touch=-1,-1'
press=dict(pick=('choice','cross'),read=('paper','circle'),turn=('paper','cross'),
           yes=('confirm','cross'),dismiss=('dialog','cross'),view=('still','cross'),
           next=('line','cross'),auto=('line','square'),skip=('line','touch'))

def proof(prior,action,current):
    key,button=press['read' if action=='close_skip' else action]
    mode=r' choices=(?:[1-9]|10)' if key=='choice' else r' scroll=\d+' if key=='paper' else ''
    pat=r'story sel=1 [\w.-]+:\d+ '+key+r'  act=[0-4]'+mode
    if not re.fullmatch(pat,current):raise ValueError((current,pat))
    if action=='skip' and 'act=3' in current:raise ValueError("Check Act 3 manually")
    if 'postcredits_loop' in current:raise ValueError('Check the final prompt manually')
    old=(run/(prior+'.log')).read_bytes()
    if not old or not (run/(prior+'.png')).is_file():raise ValueError('Expected previous capture')
    former=old.decode('utf-8').splitlines()
    expected=next(row.split('STATE ',1)[1] for row in former[::-1] if 'STATE ' in row)
    last=next(row for row in former[::-1] if 'INPUT ' in row)
    if release not in last or current!=expected:raise ValueError('Need a new capture')
    return old,('touch 313 521 120' if button=='touch' else f'hold {vita.mask(button)} 130')


def single(pid,prior,name,action,window):
    if not re.fullmatch('[0-9A-Fa-f]{8}',pid) or not 1<=window<=180:raise ValueError("Check arguments")
    if not all(re.fullmatch(r'[0-9A-Za-z_-]+',v) for v in [prior,name]):raise ValueError('Check filename')
    dst=run/(name+'.png')
    log=run/(name+'.log')
    if dst.exists() or log.exists():raise FileExistsError(name)
    checkpid(pid)
    initial=state(APP,log)
    old,cmd=proof(prior,action,initial)
    before=log.read_bytes()
    if not before.startswith(old) or b'INPUT ' in before[len(old):]:raise RuntimeError('Session changed')
    print(initial,'->',action,flush=True)
    with (run/'inputs.txt').open('a',encoding='utf8') as f:
        print("python tools/story_step.py",*(repr(s) for s in sys.argv[1:]),file=f)
    stage,delta=observe(pid,cmd,log,before,window)
    # Optional second input only on a stable response line after a sharing page.
    if action=='close_skip' and re.fullmatch(r'story sel=1 showpoem:26 paper  act=[02] scroll=\d+',initial):
        m=re.fullmatch(r'story sel=1 ch(?:[1-3]|2[1-3])_[nsym]_end:\d+ line  act=([02])',stage)
        if m and 'act='+m[1] in initial and ' ch23_y_end:' not in stage:
            checkpid(pid)
            if state(APP,log)!=stage or b'INPUT ' in log.read_bytes()[len(before)+len(delta.encode('utf-8')):]:
                raise RuntimeError("The scene changed after the poem")
            print('Released after closing. Resuming Skip from',stage,flush=True)
            stage,second=observe(pid,'touch 313 521 120',log,log.read_bytes(),window)
            delta+=second
    checkpid(pid)
    vita.shot(host,str(dst),False)
    final=state(APP,log)
    print('Final',final)
    if stage!=final:print('At capture',stage)
    print(*[s for s in delta.splitlines() if re.search(r' (?:LABEL|UNLOCK|CHOICE|WINNER|SAVE) ',s)][-4:],sep='\n')

def observe(pid,cmd,log,before,window):
    checkpid(pid)
    sent=time.monotonic()
    ok=vita.line(host,cmd)
    if not ok.startswith('OK'):raise RuntimeError(ok)
    time.sleep(.50)
    while True:
        checkpid(pid)
        stage=state(APP,log)
        delta=log.read_bytes()[len(before):].decode('utf-8')
        events=[s for s in delta.splitlines() if 'INPUT ' in s]
        if len(events)>2:raise RuntimeError("Other input detected. Stop and recheck screen")
        if len(events)!=2 or release not in events[-1] or "STATE " not in delta:
            if time.monotonic()-sent>4.5:raise RuntimeError('Check release')
            time.sleep(.22)
            continue
        if not stage.startswith('story ') or ' delay ' not in stage and not re.search(r' (?:fast|auto|skip)\b',stage):break
        if time.monotonic()-sent>=window:
            print("Observation stopped at time limit.")
            break
        time.sleep(2.4 if window<70 else 4)
    return stage,delta

if __name__=='__main__':
    pid,prior,name,action,window=sys.argv[1:]
    single(pid,prior,name,action,float(window))
