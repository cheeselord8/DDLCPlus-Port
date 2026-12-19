"""Convert the owner's Unity story and desktop data to compact instructions for the native player."""
from listing import *
from textkeys import index as text_index,poem_keys
import re, os
from collections import Counter
build=w/'game'
build.mkdir(exist_ok=True)
def lua(x):
    if x is None:return 'nil'
    if isinstance(x,str):
        s=json.dumps(x,ensure_ascii=False)
        return re.sub(r'\\u00([0-9a-f]{2})',r'\\x\1',s)
    if isinstance(x,dict):return '{'+','.join('['+lua(k)+']='+lua(v) for k,v in x.items())+'}'
    if isinstance(x,(list,tuple)):return '{'+','.join(map(lua,x))+'}'
    if isinstance(x,bool):return 'true' if x else 'false'
    return str(x)
def clean(s):
    return s.replace('\\n','\n').replace('\r','').replace("\\'","'").replace('\\"','"').replace('\\t','    ').replace('\u200b','')
def expr(x):
    a=[]
    for op in x['instructions']:
        t,i=op['type'],op['argumentIndex']
        arg=(x['constantStrings'][i] if t in (7,8,18,22,23,24,25) else x['constantFloats'][i] if t==1 else i)
        if isinstance(arg,float) and arg.is_integer():arg=int(arg)
        a.extend([t,arg])
    return a
def params(ps):
    return [[p['name'],expr(p['expression'])] for p in ps]
def fade_program(name):
    """Linear opacity tracks, including the individual Plus illustration layers."""
    if not name or name not in B or name in ('cgfade','vignetteflicker'):return []
    frames=[]
    for t,x in lines(name):
        if t==30:continue
        if t==20:
            dur=x['PauseData']
            if dur=='t':frames.append([-1,-1,0])
            elif re.fullmatch(r'[0-9.]+',dur):frames.append([float(dur),-1,0])
            else:return []
        elif t in (18,19):
            cmd=x['TransformCommand']
            if cmd.startswith('additive '):continue
            match=re.fullmatch(r'(?:(linear|ease|easeout|easein) ([0-9.]+) )?alpha ([0-9.]+)',cmd)
            if not match:return []
            frames.append([float(match[2] or 0),float(match[3]),{'easein':1,'easeout':2,'ease':3}.get(match[1],0)])
        else:return []
    return frames
def shorten(b,t,x):
    if t==0:
        msg=clean(L[b][x['textID']])
        return [0,x['label'],x['variant'],msg,x['skipWait'],x['command_type'],x['cps'],x['waitTimes'],x['waitIndices'],text_index[b,x['textID']]]
    if t==1:
        s=x['show']
        tr=s['TransformName']
        op=[1,s['ImageName'],s['Variant'],tr,s['As'],s['ZOrder'] if s['HasZOrder'] else -1,s['Behind'],s['Layer'],expr(s['StringCall']),s['AllowAutoFocus']]
        ps=s['TransformCallParameters']
        assert len(ps)<=1
        track=fade_program(tr)
        if ps or track:op.append(expr(ps[0]['expression']) if ps else [])
        if track:op.append(track)
        return op
    if t==2:return [2,x['hide']['Name']]
    if t==3:return [3,x['scene']['Image'],x['scene']['Layer']]
    if t==4:return [4,x['WithData']]
    if t==5:
        p=x['play'];return [5,p['Asset'],p['Channel'],p['fadein'],p['fadeout']]
    if t==6:return [6,x['stop']['Channel'],x['stop']['fadeout']]
    if t==7:return [7,x['queue']['Asset']]
    if t==9:return [9,expr(x['m_OneLinePython']['compiledExpression'])]
    if t==10:
        p=x['m_InlinePython']
        return [10,p['functionName'],p['PythonData'].split('"""')[1] if b=='yuri_kill_2' else '']
    if t==11:
        e=x['entryPoint']
        entry[e['label']]=[b,e['startIndex']+2,params(e['callParameters'])]
        return [30]
    if t==12:return [12,x['targetLabel'],x['isCall'],expr(x['targetExpression']),params(x['callParameters'])]
    if t==13:return [13]
    if t==14:return [14,x['targetLine']+1]
    if t==15:
        test=expr(x['compiledExpression'])
        if b=='poem' and test[-2:]==[25,'perfect_poem']:test=[7,'persistent',22,'perfect_poem',18,test[1],9,0]
        return [15,x['targetLine']+1,test]
    if t==20:return [20,expr(x['expression'])]
    if t==26:return [9,expr(x['Expr'])]
    if t==27:return [27,x['screen']]
    if t==28:return [28,[[clean(L[b][p['textID']]),p['gotoLineTarget']+1,expr(p['compiledExpression']),text_index[b,p['textID']]] for p in x['entries']]]
    if t==29:return [29,x['window']['Mode']]
    if t==31:return [31,x['unlock']['UnlockName']]
    if t in (30,32):return [30]
    raise ValueError((b,t,x))
def images():
    refs={}
    for p in (w/'art').glob('*.png'):
        key=p.stem.replace('~','/')
        refs[key]=key
        refs.setdefault(key.split('/')[-1],key)
    def lookup(name):
        key=name.lower().rsplit('.',1)[0].strip('"')
        if key in refs:return key
        for p in ('cg/','bg/','poem_special/','gui/','os/','credits/'):
            k=p+key.split('/')[-1]
            if k in refs:return k
        return refs.get(key.split('/')[-1])
    cache={}
    def resolve(name,depth=0):
        if depth>7:return []
        if name in cache:return cache[name]
        result=[]
        for t,x in lines(name) if name in B and not B[name]['isMainLabel'] else []:
            if t==21:
                s=x['fullImageDetails']
                if 'Composite' in s:
                    for dx,dy,img in re.findall(r'\((-?\d+),\s*(-?\d+)\),\s*"([^"]+)"',s):
                        r=lookup(img)
                        if r:result.append([r,int(dx),int(dy)])
                else:
                    ref=lookup(s)
                    if ref:result.append([ref,0,0])
            if t==12 and not result:
                result=resolve(x['targetLabel'],depth+1)
            if result:break
        if not result:
            k=lookup(name)
            if k:result=[[k,0,0]]
        if result:cache[name]=result
        return result
    for name in B:
        if not B[name]['isMainLabel']:resolve(name)
    return cache
def awards():
    rows=[]
    for x in M['UnlockInfo']:
        p=x['PlatformIds']
        if not (p['Steam'] or p['PS4']>0):continue
        title=x['DisplayName'] or 'Perfect! '+x['Name'].split('_')[-1].title()
        rows.append((p['PS4'] if p['PS4']>0 else 99,x['Name'],title))
    return [[key,title] for _,key,title in sorted(rows)]
def tracks(a):
    def val(k):return (a[k]['constantFloats'] or [0])[0]
    return [a['simpleAssetName'].lower(),val('fromexpr'),val('toexpr'),val('loopexpr')]
def poems():
    s=Path('work/assembly/DDLCMain_ProxyLib.cs').read_text(encoding='utf-8-sig')
    poems={}
    for line in s.splitlines():
        if 'new Poem(' not in line:continue
        ss=re.findall(r'"(?:\\.|[^"\\])*"',line)
        name,author,title,text=[clean(json.loads(x.replace("\\'","'"))) for x in ss[:4]]
        poems[name]=[author,title,text]
    assert len(poems)==26
    return poems
def desktop():
    g=M['GalleryConfiguration'][0]['GalleryEntries']
    gallery=[]
    for a in g:
        name=a['ImageRef']['AssetName'].lower()
        match=next(f'{folder}/{name}' for folder in ('gallery','bg','cg','os','poem_special','gui','jukebox_images') if (w/'art'/(folder+'~'+name+'.png')).exists())
        gallery.append([a['Name'],a['Section'],match,a['UnlockId'],a['UnlockCondition'],a['Description']])
    songs=[[x['TrackName'],x['TrackArtist'],x['ShowUnlockName'],x['HideUnlockName'],x['ReshowUnlockName'],x['TriggerUnlockName'],tracks(x['PlayAudioData']),x['TrackImageRef']['AssetName'].lower(),round(x['Length'])] for x in M['JukeBoxTrackListInfo'][0]['TrackList']]
    mail=[[x['Subject'],x['From'],clean(x['Body']),x['UnlockName']] for x in M['MailEntries'][0]['Mails']]
    files={}
    for ln in (w/'inventory/resources.assets.txt').read_text(encoding='utf8').splitlines():
        if ln.startswith('TextAsset'):
            _,idx,_,name=ln.split(' ',3)
            files[name]=clean((w/'inventory/resources.assets'/(idx+'.bin')).read_text(encoding='utf-8-sig'))
    entries=[[x['Path'],x['Visible'],x['AccessHour'],x['AccessMinute'],files.get(Path(x['Path']).stem,'')] for x in M['FileBrowserEntries'][0]['Entries']]
    return gallery,songs,mail,entries
def system_data():
    from inventory import load,base
    folder=w/'inventory/sharedassets1.assets'
    hidden=next(o.read() for o in load(base/'resources.assets').objects if o.type.name=='Texture2D' and o.path_id==29)
    assert hidden.m_Name=='hxppy thxughts'
    hidden.image.save(build/'hidden.png')
    def read_event(i):
        actions=[]
        for row in (folder/(str(i)+'.bin')).read_text(encoding="utf-8-sig").splitlines():
            if row:
                t,line=row.split(']',1)
                actions.append([float(t[1:]),line])
        return actions
    s=(w/'ddlc/RenpyLauncher/VMApp.cs').read_text(encoding='utf8')
    data=s.split('quotesArray = new string[56]')[1].split('};')[0]
    items=re.findall(r'"((?:[^"\\]|\\.)*)"',data)
    assert len(items)==56
    return dict(bios=read_event(199),boot=read_event(198),restore=read_event(200),vm=[clean(x) for x in items])
def defaults():
    d=M['Defaults'][0]
    return {a['name']:([18,d['stringList'][a['index']]] if a['type']==0 else [1,d['floatList'][a['index']]] if a['type']==1 else expr(d['expressionList'][a['index']])) for a in d['declarations']}
if __name__=='__main__':
    entry={b:[b,1,params(B[b]['callParameters'])] for b in main}
    blocks={b:[shorten(b,t,x) for t,x in lines(b)] for b in main}
    gallery,songs,mail,files=desktop()
    words=[[p['word'],p['sayouriFavour'],p['natsukiFavour'],p['yuriFavour']] for p in M['PoetryWords'][0]['poetryWords']]
    assert [r[0] for r in words]==list(L['poetrywords'].values())
    aud={x['name']:tracks(x) for x in M['AudioDefines'][0]['audioValues']}
    im=images()
    from credits import staff
    misc=dict(Awards=awards(),OSData=system_data(),CreditRoll=staff(),Entries=entry,Images=im,Audio=aud,Poems=poems(),Words=words,Gallery=gallery,Songs=songs,Mail=mail,Files=files,Defaults=defaults(),Counted=[u['Name'] for u in M['UnlockInfo'] if not u['IgnoreInCompletion']],SpecialStrings=[clean(v) for v in L['persistent'].values()],Topics=[int(k[5:]) for k in B if re.fullmatch('ch30_[0-9]+',k)])
    with open(build/'script.lua','w',encoding='utf8') as f:
        print('PoemTextKeys='+lua(poem_keys),file=f)
        for name,value in misc.items():print(name+'='+lua(value),file=f)
        print('if Tex then Tex["files/hidden"]={-1,'+str((build/'hidden.png').stat().st_size)+',456,386,0,0,456,386} end',file=f)
        print('Script={}',file=f)
        for k,v in blocks.items():print('Script['+lua(k)+']='+lua(v),file=f)
    print(len(blocks),'blocks',sum(len(t) for t in blocks.values()),'commands',len(im),'image definitions')
    missing=Counter(k for v in blocks.values() for op in v if op[0] in (1,3) and (k:=(('bg ' if op[0]==3 and op[2]=='bg' else '')+op[1]+((' '+op[2]) if op[0]==1 and op[2] else ''))) not in im)
    print('procedural or missing:',str(missing)[:950])
    json.dump(misc,open(w/'misc.json','w'))
