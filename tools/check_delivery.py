"""Verify the stored preflight, transfer, promotion and installed bytes for this release."""
from pathlib import Path
import json,sys,hashlib,zipfile
def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def one(root,mask,needle):
    candidates=list(root.glob(mask))
    paths=[p for p in candidates if needle in p.read_text(encoding="utf-8-sig")]
    assert len(paths)==1,(mask,paths)
    print(paths[0].name)
    return paths[0].read_text(encoding="utf-8-sig")
def verify(run):
    for title,backup in [('DDLPQ0001','QA5'),('DDLP00001','Normal-01.00')]:
        local=Path('outputs')/title
        copy=Path('outputs/rollback')/backup
        json_file=title+'.json'
        package=title+'.vpk'
        meta=json.loads((local/json_file).read_text())
        full=meta['sha256']
        members=meta['members']
        assert meta['id']==title and meta['version']=='01.00'
        assert (local/json_file).read_bytes()==(copy/json_file).read_bytes()
        assert digest(local/package)==full==digest(copy/package)
        assert len(members)==8 and digest(copy/'eboot.bin')==members['eboot.bin']
        with zipfile.ZipFile(local/package) as vpk:
            assert sorted(members)==sorted(vpk.namelist())
            assert all(hashlib.sha256(vpk.read(k)).hexdigest()==v for k,v in members.items())
        if title=='DDLP00001':
            name=title+'-'+full[:12]+'.vpk'
            vacant=one(run,name+'.vacant.txt',full)
            assert 'Vacant ux0:app/'+title+' and ux0:data/'+title in vacant
            assert 'No occupied package directory' in vacant
            stage=one(run,name+'.check.txt',full)
            size=str((local/package).stat().st_size)
            assert ('OK put '+size+' sha256='+full) in stage
            assert ('bytes='+size+'/'+size+' rc=0x00000000 '+full) in stage
            install=one(run,title+'-install-*.txt','200 OK PROMOTING')
            assert 'FTP hash verified '+full in install
            for k,v in members.items():
                if k=='media.bin':assert 'rc=0x00000000 '+v in install
                else: assert 'Installed '+title+' '+k+' '+v in install
        else:
            one(run,'QA4-Install-*.txt','Verified '+title+' '+members['eboot.bin'])
            receipt=one(run,'QA5-Backup-*.txt',full)
            assert all(any(line.startswith(k+' OK job ') and line.endswith(v) for line in receipt.splitlines()) for k,v in members.items())
        print('PASS',title,meta['version'],full,'8 matching installed members and backup')
if __name__=='__main__':verify(Path(sys.argv[1]) if len(sys.argv)>1 else Path(Path('work/run.txt').read_text(encoding='utf-8-sig').strip()))
