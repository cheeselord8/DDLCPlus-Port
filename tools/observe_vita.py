"""Read the current app log until a stop condition or timeout and save a composite. Never sends input."""
import sys,re,time
from check_vita import checkpid, state, host, run, vita
def observe(pid,app,name,seconds,condition):
    assert re.fullmatch('[0-9A-Fa-f]{8}',pid)
    assert app in ('DDLPQ0001','DDLP00001') and re.fullmatch('[a-zA-Z0-9_-]+',name)
    assert 0<=seconds<=270
    pattern=re.compile(condition)
    dst=run/(name+'.png')
    log=run/(name+'.log')
    if dst.exists() or log.exists():raise FileExistsError(name)
    end=time.monotonic()+seconds
    last=''
    with (run/'observations.txt').open('a',encoding='utf8') as f:
        print("python tools/observe_vita.py",*(repr(s) for s in sys.argv[1:]),file=f)
    while True:
        checkpid(pid)
        where=state(app,log)
        if where!=last:
            print(where,flush=True)
            last=where
        if pattern.search(where) or time.monotonic()>=end:break
        time.sleep(min(max(0,end-time.monotonic()),3 if seconds<=50 else 6))
    checkpid(pid)
    vita.shot(host,str(dst),False)
    final=state(app,log)
    print("Final", final)
    print(*log.read_text(encoding="utf-8").splitlines()[-3:],sep='\n')
    if not pattern.search(final):print('Observation window ended before the expected stop')
if __name__=='__main__':
    pid,app,name,seconds,condition=sys.argv[1:]
    observe(pid,app,name,float(seconds),condition)
