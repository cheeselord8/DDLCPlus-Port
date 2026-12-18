"""Install only a pre-verified, newly staged DDLC Plus package over the confirmed local VitaShell connection."""
from ftplib import FTP
from pathlib import Path
import sys,hashlib,time,json,zipfile,os
from build import sfo
def digest(data):return hashlib.sha256(data).hexdigest()
def listing(ftp,path):
    ftp.cwd(path);rows=[]
    ftp.retrlines("LIST",rows.append)
    return {row.split(maxsplit=8)[8].casefold() for row in rows}-{'.','..'}
def remote(ftp,path):
    sha=hashlib.sha256()
    ftp.retrbinary("RETR "+path,sha.update,blocksize=262144)
    return sha.hexdigest()
def main(ID,install):
    assert ID in ('DDLPQ0001','DDLP00001')
    name=(Path('work')/ID/'staged.txt').read_text(encoding='utf-8-sig').strip()
    run=Path(Path('work/run.txt').read_text(encoding='utf-8-sig').strip())
    vpk=Path('outputs')/ID/(ID+'.vpk')
    meta=json.loads(vpk.with_suffix('.json').read_text())
    sha=digest(vpk.read_bytes())
    assert meta['sha256']==sha and name==ID+'-'+sha[:12]+'.vpk'
    assert sha in (run/(name+'.check.txt')).read_text(encoding='utf8')
    with zipfile.ZipFile(vpk) as z:
        assert sorted(z.namelist())==sorted(meta['members'])
        for k,v in meta['members'].items():assert digest(z.read(k))==v
        fields=sfo(z.read('sce_sys/param.sfo'))
        assert fields['TITLE_ID']==ID and fields['TITLE']==meta['title'] and fields['APP_VER']==meta['version']
    assert os.environ.get('VITA_HOST')=='172.20.10.2'
    with FTP(timeout=100) as ftp:
        ftp.connect('172.20.10.2',1337)
        ftp.login()
        app='/ux0:/app'
        data='/ux0:/data'
        if install:
            assert ID.lower() not in listing(ftp,app)
            files=listing(ftp,data)
            assert name.casefold() in files and ID.lower() not in files
            assert 'pkg' not in files or not listing(ftp,data+'/pkg')
            # The bridge just verified the complete remote SHA-256. Also verify the FTP view.
            assert remote(ftp,data+'/'+name)==sha
            print("FTP hash verified",sha,flush=True)
            result=ftp.sendcmd('PROM ux0:data/'+name)
            print(result,flush=True)
            if not result.startswith('200'):raise RuntimeError(result)
            for _ in range(120):
                if ID.lower() in listing(ftp,app):break
                time.sleep(1)
            else:raise RuntimeError("New title not yet visible")
        for k,v in meta['members'].items():
            if k=='media.bin':continue
            got=remote(ftp,app+'/'+ID+'/'+k)
            assert got==v,(k,got,v)
            print("Installed",ID,k,got,flush=True)
        print("Check media.bin via bridge before launching.",flush=True)
if __name__=='__main__':main(sys.argv[1],'--install' in sys.argv)
