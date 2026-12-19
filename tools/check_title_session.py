"""Check a complete handheld title test recorded with the normal or QA player."""
import re
import sys
from pathlib import Path
from analyze_session import report


def check(path):
    assert path.with_suffix('.log.sha256').is_file(), 'Use a stable log verified against the device'
    data=report(path)
    qa='DDLPQ0001' in data['app']
    assert qa or 'DDLP00001' in data['app']
    assert data['normal_exit'] and not data['errors'] and not data['qa_jumps']
    assert {'title','desktop','login','splash'}<=set(data['screens'])
    assert data['media']['misses']=='0'
    mixer,queue=data['mixer'],data['audio_queue']
    assert mixer['status']=='1' and mixer['errors']==mixer['output_errors']=='0'
    music,_,effects=map(int,mixer['signal'].split(','))
    assert music and effects
    assert int(queue['slots'])>=2 and int(queue['peak_mix_us'])<int(queue['budget_us'])
    assert queue['late_mix']==queue['late_output']=='0'
    assert int(queue['loads'])>0
    assert int(queue['rest_samples'].split(',')[1])>0
    print(path.name,'music blocks',music,'UI sound blocks',effects,'peak mix',queue['peak_mix_us'],'of',queue['budget_us'],'us')
    # Only count complete intervals spent on the title. Startup reads and
    # visits to other screens must be excluded from this measurement.
    on_title=whole=False
    readings=[]
    source=path.read_text(encoding='utf-8')
    assert ' REVISION motion-audio-r1' in source
    for line in source.splitlines():
        if ' STATE ' in line:
            on_title=' STATE title ' in line
            whole=whole and on_title
        if ' TIMING ' in line:
            if whole:readings.append(float(re.search(r'fps=([\d.]+)',line)[1]))
            whole=on_title
    assert readings and min(readings)>=58,readings
    print('Full title intervals',len(readings),'fps range',min(readings),max(readings))
    assert int(mixer['loops'].split(',')[0])>=1
    print('Title music loops',mixer['loops'].split(',')[0])
    if qa:
        samples=[row for row in data['motion'] if int(row['frames'])>=600]
        assert samples
        for row in samples:
            count=int(row['frames'])
            assert int(row['portrait_changes'])==int(row['logo_changes'])==count
            # This small area sometimes contains only the solid white gap.
            assert int(row['dots_changes'])>=count*.9
            assert int(row['over_25ms'])<count*.01
        print(len(samples),'complete 600-frame pixel checks')
    else:
        assert not data.get('motion')
    print('PASS',data['sha256'])


if __name__=='__main__':
    assert len(sys.argv)>1, 'Supply at least one .log path'
    for name in sys.argv[1:]:
        check(Path(name))
