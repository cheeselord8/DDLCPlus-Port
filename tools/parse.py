from pathlib import Path
import struct,json
w=Path('work')
def tree(lines):
 root=[]; stack=[root]
 for s in lines:
    depth=(len(s)-len(s.lstrip()))//2
    typ,name,meta=s.strip().rsplit(' ',2)
    sub=[]
    stack[depth].append((typ,name,int(meta),sub))
    stack[depth+1:]=[sub]
 return root[0]
class Reader:
 def __init__(self,data):
    self.data=data
    self.off=0
 def number(self,t):
    v=struct.unpack_from('<'+t,self.data,self.off)[0]
    self.off+=struct.calcsize('<'+t)
    return v
 def node(self,nd):
    t,n,flags,sub=nd
    if t=='Array':
        c=self.number('i')
        if not 0<=c<5000000:raise ValueError((self.off,'array',c))
        v=[self.node(sub[1]) for _ in range(c)]
    elif sub and sub[0][0]=='Array' and sub[0][3][1][0]!='char':
        v=self.node(sub[0])
    elif t=='string':
        c=self.number('i')
        if not 0<=c<1000000:raise ValueError((self.off,n,'string',c))
        v=self.data[self.off:self.off+c].decode('utf8')
        self.off+=c
    elif sub:v={s[1]:self.node(s) for s in sub}
    else:v=self.number({'UInt8':'B','float':'f','int':'i','unsigned int':'I','SInt64':'q','bool':'B','UInt16':'H','long long':'q','unsigned long long':'Q','double':'d','short':'h','UInt32':'I','SInt32':'i','SInt8':'b','SInt16':'h','UInt64':'Q'}[t])
    if flags&16384 or t=='string' or n=='m_Enabled':self.off=(self.off+3)&~3
    return v
 def read(self,t):
    v=self.node(t)
    assert self.off==len(self.data),(self.off,len(self.data))
    return v
if __name__=='__main__':
 t=tree((w/'tree.txt').read_text().splitlines())
 r=Reader((w/'blocks.bin').read_bytes())
 a=r.read(t)
 print(len(a['blockkeys']),len(a['blockcontents']))
 json.dump(dict(zip(a['blockkeys'],a['blockcontents'])),open('work/blocks.json','w'))
