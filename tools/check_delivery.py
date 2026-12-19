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
def package_root():
    archive=Path('outputs/history/v1.0')
    return archive if (archive/'Playtest.sha256').is_file() else Path('outputs')


def verify(run,*,initial=False,title_update=False):
    versions=[('DDLPQ0001','QA5'),('DDLP00001','Normal-01.00')]
    final=[('DDLPQ0001','QA6'),('DDLP00001','Normal-01.00-r2')]
    root=package_root()
    if title_update:
        assert not initial
        root=Path('outputs')
        versions=final
        final=[('DDLPQ0001','QA7'),('DDLP00001','Normal-01.00-motion-r1')]
    prior={}
    for title,backup in versions+([] if initial else final):
        copy=Path('outputs/rollback')/backup
        local=root/title if (title,backup) in final else copy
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
        if (title,backup) in final:
            after(run,meta,prior[title],title_update=title_update)
        elif title_update:
            # The install receipts for this patch include the full preflight.
            # Check the prior package here and those device hashes in after().
            prior[title]=meta
            print('PASS baseline package',title,backup,full)
            continue
        elif title=='DDLP00001':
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
        prior[title]=meta
        print('PASS',title,meta['version'],backup,full,'8 matching installed members and backup')
def hashes(receipt,members):
    for k,v in members.items():
        matches=[line for line in receipt.splitlines() if line.startswith(k+' OK job ') and line.endswith('rc=0x00000000 '+v)]
        assert len(matches)==1 and ' sha256 done ' in matches[0],(k,v)

def after(run,meta,initial,*,title_update=False):
    title=meta['id']
    full=meta['sha256']
    prior=initial['sha256']
    files=meta['members']
    old=initial['members']
    assert meta['title']==initial['title'] and set(old)==set(files)
    assert [n for n in files if old[n]!=files[n]]==['eboot.bin']
    newbin=files['eboot.bin']
    if title=='DDLPQ0001':
        previous,current=('QA6','QA7') if title_update else ('QA5','QA6')
        move=one(run,previous+'-Install-*.txt','Verified '+title+' '+newbin)
        hashes(move,old)
        hashes(one(run,current+'-Backup-*.txt',full),files)
    else:
        pre=one(run,'player-Prepare.txt',prior+' '+full)
        hashes(pre,old)
        assert 'sha256='+newbin in pre
        hashes(pre,{'Staged copy':newbin})
        update=one(run,'player-Activate.txt',prior+' '+full)
        hashes(update,{'Staged copy':newbin,'Preserved':old['eboot.bin'],'Activated':newbin})
        receipt=one(run,'player-Verify.txt','Verified '+title+' '+full)
        hashes(receipt,dict(files,Preserved=old['eboot.bin']))
        data=run/('player-original' if title_update else 'DDLP00001-before-paper')
        for line in (data/'hashes.txt').read_text().splitlines():
            h,n=line.split()
            assert h.lower()==digest(data/n)
            for record in [pre,update,receipt]:hashes(record,{n:h.lower()})
        print('Original saves agree before and after installation')


def check_updated_saves(run):
    """Compare decoded profiles, since ordinary persistence can reorder Lua keys."""
    from host import Host
    from check_snapshot import inspect
    before=run/'player-original'
    after=run/'player-after'
    inspect(before)
    inspect(after)
    def slots(folder):
        return {p.name:digest(p) for p in folder.glob('slot*') if p.suffix in ('.sav','.bak')}
    assert slots(before)==slots(after)
    h=Host(qa=False,source=True)
    same=h.lua.eval("""function(a,b)
        local function equal(x,y)
            if type(x)~=type(y) then return false end
            if type(x)~='table' then return x==y end
            for k,v in pairs(x) do if not equal(v,y[k]) then return false end end
            for k in pairs(y) do if x[k]==nil then return false end end
            return true
        end
        return equal(decode(a),decode(b))
    end""")
    a,b=[(folder/'profile.sav').read_bytes() for folder in (before,after)]
    assert same(a[8:],b[8:]),'Check player changes during the handheld test'
    print('PASS all player data and settings match after the title test, identical bytes:',a==b)


def final_check(run):
    """Match the post-playtest readback, archived test saves and final player profile."""
    from analyze_session import report
    from check_snapshot import inspect
    receipt=(run/'536-final-check.txt').read_text(encoding='utf-8-sig')
    assert receipt.rstrip().endswith('PASS both packages, clean player profile, last session log and archived test files')
    files={}
    for title in ('DDLP00001','DDLPQ0001'):
        manifest=json.loads((package_root()/title/(title+'.json')).read_text(encoding='utf-8'))
        assert len(manifest['members'])==8
        files.update({'ux0:app/'+title+'/'+k:v for k,v in manifest['members'].items()})
    player='ux0:data/DDLP00001/'
    archive='porttest-20261219-101859-969'
    test=run/'DDLP00001-test-saves'
    fresh=run/'DDLP00001-clean'
    inspect(test)
    inspect(fresh,fresh=True)
    records=(test/'on-device-archive.txt').read_text(encoding='utf-8-sig').splitlines()
    assert records[0]==player+archive
    pairs=[s.split() for s in (test/'hashes.txt').read_text().splitlines()]
    assert len(pairs)==9
    for ds,name in pairs:
        assert name+' '+ds+' verified' in records
        files[player+archive+'/'+name]=digest(test/name)
    files[player+'profile.sav']=digest(fresh/'profile.sav')
    log=run/'535-r2-clean.log'
    result=report(log)
    assert log.with_suffix('.log.sha256').is_file()
    assert result['normal_exit'] and result['screens']==['welcome']
    assert not any(result[k] for k in ('saves','loads','qa_jumps','unlocks','errors'))
    assert 'DDLP00001' in result['app'] and result['timing']['samples']>=1
    assert result['media']['misses']==result['mixer']['errors']==result['mixer']['output_errors']=='0'
    files[player+'session.log']=result['sha256']
    hashes(receipt,files)
    listing=[s.split()[-1] for s in receipt.splitlines() if s.startswith(('- ', 'd '))]
    assert sorted(listing)==sorted(['profile.sav','session.log',archive])
    print('PASS final readback of 16 installed files, 9 archived files, welcome-only log and clean player profile')

if __name__=='__main__':
    args=[x for x in sys.argv[1:] if x!='--initial']
    run=Path(args[0]) if args else Path(Path('work/run.txt').read_text(encoding='utf-8-sig').strip())
    title_update=(run/'player-original').is_dir() and (run/'qa-original').is_dir()
    verify(run,initial='--initial' in sys.argv,title_update=title_update)
    if title_update:check_updated_saves(run)
    elif '--initial' not in sys.argv:final_check(run)
