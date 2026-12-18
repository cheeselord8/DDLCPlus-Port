from pathlib import Path
import collections,json,sys
w=Path('work')
B=json.load(open(w/'blocks.json'))
L={l['label']:dict(zip(l['keys'],l['values'])) for l in json.load(open(w/'lang.json'))['linesdict']}
kinds='dialogcontents showContents hideContents sceneContents withContents playAudioContents stopAudioContents queueAudioContents functionContents onelinePythonContents inlinePythonContents entryPoints gotoContents return gotoLineContents gotoLineUnlessContents gotoLineTimeoutContents forkGotoLineContents immediateTransforms easedTransforms pauses images sizes times setRandomRanges texts expressions waitForScreen menuInputContents windowContents nop unlocks windowAuto'.split()
def lines(b):
 for e in B[b]['contents']:
    t=e['type'];i=e['index']
    yield t,(B[b][kinds[t]][i] if t not in (13,30) else {})
if __name__=='__main__':
 print(len(L),sum(map(len,L.values())))
 print(collections.Counter(e['type'] for v in B.values() for e in v['contents']))
 for b in sys.argv[1:]:
    print(b,len(B[b]['contents']))
    for i,(t,x) in enumerate(lines(b)):
        if i<18 or (t not in (0,1,2,4,5,6,3,29,30,31,32) and i<400):print(i,t,str(x)[:450])
