"""Bounded bridge playtest. Validate current PID, in-app page and every intermediate state before another input."""
from pathlib import Path
import sys,os,time,re
sys.path.insert(0,str(Path.home()/'Documents/Codex/2026-12-05/set-up-my-real-ps-vita/outputs/bridge-client/cli'))
import vita
host=os.environ['VITA_HOST']
assert host=='172.20.10.2'
run=Path(Path('work/run.txt').read_text(encoding='utf-8-sig').strip())
def checkpid(pid):
    r=vita.line(host,"status")
    if not r.startswith('OK vita-agent-bridge 1.1 vakern=0x0330 app=00000000 pid=0x'+pid+' 960x544'):raise RuntimeError('Unexpected foreground: '+r)
def state(id,dest):
    vita._get(host,'ux0:data/'+id+'/session.log',dest)
    data=dest.read_text(encoding='utf8',errors='replace').splitlines()
    if any("ERROR" in s for s in data):raise RuntimeError("App error "+str(data[-4:]))
    if not data or 'START ux0:data/'+id not in data[0]:raise RuntimeError("Wrong app")
    return next((s.split("STATE ",1)[1] for s in data[::-1] if "STATE " in s),'')
if __name__=='__main__':
    pid,id,name,condition,delay,*steps=sys.argv[1:]
    assert id in ('DDLPQ0001','DDLP00001') and re.fullmatch('[a-zA-Z0-9_-]+',name)
    assert len(steps)<=12
    dst=run/(name+'.png')
    assert not dst.exists()
    checkpid(pid)
    log=run/(name+'.log')
    current=state(id,log)
    with (run/'inputs.txt').open('a',encoding='utf8') as f:
        print("python tools/check_vita.py",*(repr(s) for s in sys.argv[1:]),file=f)
    print("From",current,flush=True)
    if not re.search(condition,current):raise RuntimeError('Starting state mismatch')
    try:
        for i,step in enumerate(steps):
            action,expect=step.split(':',1)
            checkpid(pid)
            if action.startswith('@'):
                x,y=map(int,action[1:].split(','))
                assert 0<=x<960 and 0<=y<544
                cmd=f'touch {x} {y} 120'
            elif action.startswith('~'):
                assert current.startswith('desktop ') and 'confirm' not in current
                x,y,x2,y2,ms=map(int,action[1:].split(','))
                assert 320<=x<=940 and 320<=x2<=940 and 5<=y<=470 and 5<=y2<=470
                assert 200<=ms<=1100
                cmd=f'swipe {x} {y} {x2} {y2} {ms}'
            elif action.startswith('!'):
                stick={'!up':(128,12),'!down':(128,243),'!left':(12,128),'!right':(243,128)}
                x,y=stick[action]
                ms=120
                cmd=f'stick {x} {y} 128 128 {ms}'
            else:
                key,*duration=action.split('=')
                assert key in ('up','down','left','right','square','triangle','cross','circle','start','select','l','r','l2','r2')
                ms=int(duration[0]) if duration else 100
                assert 40<=ms<=2500
                cmd=f'hold {vita.mask(key)} {ms}'
            before=len(log.read_bytes())
            reply=vita.line(host,cmd)
            if not reply.startswith('OK'):raise RuntimeError(reply)
            limit=time.monotonic()+3.8
            time.sleep(max(.21,0 if action.startswith('@') else ms*.001+.07))
            while True:
                checkpid(pid)
                current=state(id,log)
                more=log.read_bytes()[before:]
                released=b'INPUT held=0000 new=0000 touch=-1,-1' in more
                if b'STATE ' in more and released and re.search(expect,current):break
                if time.monotonic()>limit:raise RuntimeError(f'No matching released state after {action}, current {current}, expected {expect}, released={released}')
                time.sleep(.15)
            print(action,current,flush=True)
    finally:
        time.sleep(float(delay))
        checkpid(pid)
        vita.shot(host,str(dst),False)
        state(id,log)
        print(*log.read_text(encoding='utf-8').splitlines()[-3:],sep='\n')
