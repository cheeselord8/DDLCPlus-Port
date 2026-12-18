from inventory import *
from UnityPy.helpers.TypeTreeGenerator import TypeTreeGenerator
import pickle
w=Path('work')
env=load(base/'sharedassets2.assets')
o=next(o for o in env.objects if o.path_id==1759)
print(o.assets_file.unity_version,flush=True)
g=TypeTreeGenerator(o.assets_file.unity_version)
g.load_local_game(str(base.parent))
env.typetree_generator=g
node=g.get_nodes_up('DDLC.dll','RenPyParser.VGPrompter.DataHolders.Blocks')
(w/'tree.txt').write_text('\n'.join('  '*n.m_Level+f'{n.m_Type} {n.m_Name} {n.m_MetaFlag}' for n in node.traverse()))
(w/'blocks.bin').write_bytes(o.get_raw_data())
lang=next(o.read_typetree() for o in load(next(base.rglob('langen-us.cy'))).objects if o.type.name=='MonoBehaviour')
json.dump(lang,open(w/'lang.json','w'))

from parse import tree,Reader
import struct
scripts={o.path_id:o.read() for o in load(base/'globalgamemanagers.assets').objects if o.type.name=='MonoScript'}
meta=collections.defaultdict(list)
types={}
for part in ['sharedassets1.assets','sharedassets2.assets','level1','level2']:
 for ob in load(base/part).objects:
    if ob.type.name!='MonoBehaviour':continue
    data=ob.get_raw_data()
    c=scripts.get(struct.unpack_from('<q',data,20)[0])
    if not c:continue
    k=c.m_ClassName
    if k not in 'UnlockInfo GalleryConfiguration FileBrowserEntries JukeBoxTrackListInfo MailEntries VirtualFileSystem UnlockConfiguration AudioDefines Defaults Characters AssetBundleList PoetryGameInstructions PoetryWords PersistentStrings SideStoriesApp SideStoryInfoComponent DesktopApp VMApp DDLCMain_ProxyLib RenpyScript Lyrics CreditsAnimatedText PoemStyleOverrideHolder'.split():continue
    try:
        if k not in types:
           nodes=g.get_nodes_up(c.m_AssemblyName,(c.m_Namespace+'.' if c.m_Namespace else '')+k)
           types[k]=tree(['  '*n.m_Level+f'{n.m_Type} {n.m_Name} {n.m_MetaFlag}' for n in nodes.traverse()])
        info=Reader(data).read(types[k])
        info['id']=ob.path_id
        meta[k].append(info)
    except Exception as ex:
        if not meta[k]: print(k,ob.path_id,ex,flush=True)
json.dump(meta,open(w/'meta.json','w'))
print({k:len(v) for k,v in meta.items()})
