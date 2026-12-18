"""Read the two credit rolls and their staff attributions from the owner's Unity scene."""
from inventory import load,base
import re, struct,collections
def staff():
    obs={o.path_id:o for o in load(base/'level2').objects}
    scripts={o.path_id:o.read().m_ClassName for o in load(base/'globalgamemanagers.assets').objects if o.type.name=='MonoScript'}
    gos={i:o.read().m_Name for i,o in obs.items() if o.type.name=='GameObject'}
    tx={i:o.read() for i,o in obs.items() if o.type.name in ('Transform','RectTransform')}
    paths={}
    def visit(i,path,position):
        t=tx[i]
        j=t.m_GameObject.path_id
        path+=('/'+gos[j])
        paths[j]=(path,position)
        for ii,c in enumerate(t.m_Children):
            visit(c.path_id,path,position+[ii])
    for i,t in tx.items():
        if not t.m_Father.path_id:visit(i,'',[])
    raw=collections.defaultdict(list)
    for i,o in obs.items():
        if o.type.name!='MonoBehaviour':continue
        d=o.get_raw_data()
        typ=scripts.get(struct.unpack_from('<q',d,20)[0])
        if typ!='TextMeshProUGUI':continue
        p,index=paths[struct.unpack_from('<q',d,4)[0]]
        m=re.search(r'(Plus|Base)CreditsCanvas/.+?/Section(\d+)/',p)
        if not m or 'ImageNotFound' in p:continue
        n=struct.unpack_from('<i',d,72)[0]
        if n<1:continue
        assert n<4096
        line=d[76:76+n].decode('utf8').replace('\r\n','\n').replace('\r','\n').strip()
        if not line:continue
        line=re.sub('<[^>]+>','',line)
        line=line.replace("DDLC翻訳部","DDLC Honyakubu")
        raw[(m[1],int(m[2]))].append((index,p,line))
    output={}
    for mode in ('Base','Plus'):
        sections=[]
        for i in range(1,13):
            rows=[]
            for idx,p,group in sorted(raw[mode,i]):
                for text in group.split('\n'):
                    text=text.strip()
                    if not text:continue
                    role=2 if ('SectionTitle' in p and text[0].isupper()) else 1 if ('JobTitle' in p or not text.isupper()) else 0
                    rows.append([text,role])
            assert rows,(mode,i)
            sections.append(rows)
        output[mode]=sections
    return output

