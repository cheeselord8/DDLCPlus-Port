from story import *
M=json.load(open(w/'meta.json'))
main=[k for k in B if B[k]['isMainLabel']]
def dis(expr):
    st=[]
    for op in expr['instructions']:
        t,i=op['type'],op['argumentIndex']
        if t==1:v=str(round(expr['constantFloats'][i],4)).removesuffix('.0')
        elif t in (2,15):v=('-' if t==2 else '!')+st.pop()
        elif t in (3,4,5,6,9,10,11,12,13,14,16,17):
            b=st.pop();a=st.pop()
            v='('+a+' '+('~ ~ ~ + - * / ~ ~ == != > >= < <= ~ && ||'.split()[t])+' '+b+')'
        elif t in (7,18,22,24,25,8,23):
            key=expr['constantStrings'][i]
            if t==7:v=key
            if t==18:v=repr(key)
            if t==22:v=st.pop()+'.'+key
            if t==24:v=key+'='+st.pop()
            if t==25:v=st.pop()+'.'+key+'='+st.pop()
            if t in (8,23):
                v=(st.pop()+'.' if t==23 else '')+key
                kw=[]
                for _ in range(int(st.pop())):
                    val=st.pop();kw.append(st.pop().strip("'")+'='+val)
                vals=[st.pop() for _ in range(int(st.pop()))][::-1]
                v+='('+','.join(vals+kw)+')'
        elif t==20:v='['+','.join([st.pop() for _ in range(i)][::-1])+']'
        elif t in (21,26):
            index=st.pop()
            v=st.pop()+'['+index+']'
            if t==26:v+='='+st.pop()
        elif t==27:
            cond,yes,no=st.pop(),st.pop(),st.pop();v='('+cond+' ? '+yes+' : '+no+')'
        elif t==28:v='None'
        else:raise ValueError(t)
        st.append(v)
    return ','.join(st)
def fmt(b,t,x):
    if t==0:return x['label']+' '+L[b].get(x['textID'],'???')[:50]
    if t==1:return x['ShowData']
    if t==2:return x['HideData']
    if t==3:return x['SceneData']
    if t==4:return 'with '+x['WithData']
    if t==5:return 'play '+x['play']['Asset']
    if t==6:return 'stop '+str(x['stop']['Channel'])
    if t==9:return dis(x['m_OneLinePython']['compiledExpression'])
    if t==10:return x['m_InlinePython']['PythonData']
    if t==11:return x['NestedLabelData']
    if t==12:return ('call ' if x['isCall'] else 'jump ')+(x['targetLabel'] or dis(x['targetExpression']))+' '+','.join(p['name']+'='+dis(p['expression']) for p in x['callParameters'])
    if t==13:return 'return'
    if t==14:return 'goto '+str(x['targetLine'])
    if t==15:return 'unless '+dis(x['compiledExpression'])+' goto '+str(x['targetLine'])
    if t==20:return 'wait '+x['PauseData']
    if t==26:return dis(x['Expr'])
    if t==28:return 'choices '+','.join(str(p['gotoLineTarget'])+':'+L[b].get(p['textID'],'?')+' '+dis(p['compiledExpression']) for p in x['entries'])
    if t==29:return x['WindowData']
    if t==31:return x['UnlockData']
    return str(x)
if __name__=='__main__':
    dest=w/'story'
    dest.mkdir(exist_ok=True)
    ops=collections.Counter()
    for b in main:
        with (dest/(b+'.txt')).open('w',encoding='utf8') as f:
            for i,(t,x) in enumerate(lines(b)):
                v=fmt(b,t,x)
                if t in (9,10,26):ops[v]+=1
                print(i,t,v,file=f)
    (w/'ops.txt').write_text('\n'.join(f'{n} {v}' for v,n in ops.most_common()),encoding='utf8')
    print(len(ops))
