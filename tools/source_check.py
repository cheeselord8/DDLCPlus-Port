"""Read the supplied PC installation and compare its content with the starting manifest."""
from pathlib import Path, PureWindowsPath
import hashlib

root=Path(__file__).resolve().parents[1]
def main():
    source=(root/'Doki-Doki Literature Club Plus!').resolve(strict=True)
    records=(root/'outputs'/'source.sha256').read_text(encoding='utf-8-sig').splitlines()
    known={}
    for line in records:
        checksum,key=line.split("  ",1)
        file=source/Path(*PureWindowsPath(key).parts)
        assert not file.is_symlink() and file.resolve().is_relative_to(source)
        assert file not in known and len(checksum)==64
        known[file]=checksum.lower()
    assert len(known)==274
    actual={p for p in source.rglob('*') if p.is_file()}
    if actual-set(known):print('Additional files not in starting manifest:',len(actual-set(known)))
    bad=[]
    total=0
    for p,want in known.items():
        if p.is_file():
            with p.open('rb') as f:val=hashlib.file_digest(f,'sha256').hexdigest()
            total+=p.stat().st_size
            if val==want:continue
        bad.append(p.relative_to(source).as_posix())
    if bad:raise SystemExit('Missing or changed from starting manifest: '+', '.join(bad))
    print('PASS',len(known),'original PC files match their SHA-256 digests,',total,'bytes checked')
if __name__=='__main__':main()
