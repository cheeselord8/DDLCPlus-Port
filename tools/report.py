"""Produce a local, self-contained index to the original 960 x 544 captures and verified logs.

The HTML links to the data beneath outputs. It does not retrieve any remote
resources, execute scripts or copy private media outside the project.
"""
from pathlib import Path
import hashlib, json, re, html
from PIL import Image
from analyze_session import report

out=Path('outputs')
current=Path(Path('work/run.txt').read_text(encoding="utf-8-sig").strip()).resolve().relative_to(out.resolve())
old=Path('runs/20261218-213016-338')
def esc(s):
    return html.escape(str(s),quote=True)
def href(file,label):
    assert (out/file).is_file(),file
    return '<a href="'+esc(file.as_posix())+'">'+esc(label)+'</a>'
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def stats(run):
    records=[]
    for f in (out/run).glob('*.stats.json'):
        log=f.with_suffix('').with_suffix('.log')
        a=json.loads(f.read_text(encoding="utf-8"))
        assert a==report(log),f
        assert log.with_suffix('.log.sha256').is_file(),log
        assert a['normal_exit'] and not a['errors'] and a['media']['misses']=='0'
        if a.get('mixer'):
            assert a['mixer']['errors']==a['mixer']['output_errors']=='0'
        records.append((int(re.match(r'\d+',f.stem)[0]),a,log.relative_to(out),f.relative_to(out)))
    return sorted(records)
def shots(head,body,items,run=current,expanded=False):
    data=[]
    for base,caption in items:
        path=run/(base+'.png')
        with Image.open(out/path) as pic:
            assert pic.size==(960,544) and pic.format=='PNG'
            pic.verify()
        p=esc(path.as_posix())
        data.append(f'<figure><a href="{p}"><img loading="lazy" src="{p}" alt="{esc(caption)}" width="960" height="544"></a><figcaption>{esc(caption)}</figcaption></figure>')
    attr=" open" if expanded else ""
    return f'<details{attr}><summary>{esc(head)}</summary><p>{esc(body)}</p><div class="grid">{"".join(data)}</div></details>'
def timings(records):
    rows=[]
    for number,s,log,meta in records:
        fps=s['timing']
        link=href(log,log.stem)
        j=href(meta,'Summary')
        fixtures=s.get('qa_jumps') or []
        note='Checkpoints '+', '.join(fixtures) if fixtures else 'No checkpoint jumps'
        length=f"{fps['seconds']/60:.1f}"
        rows.append(f"""<tr><td>{link}<br><small>{note}</small></td>
<td>{fps['weighted_fps']:.2f}</td><td>{fps['median_fps']:.2f}</td><td>{fps['min_fps']:.2f}</td><td>{length}</td>
<td>{s['button_events']} / {s['touch_events']}</td><td>{j}<details class="dig"><summary>SHA-256</summary><code>{s['sha256']}</code></details></td></tr>""")
    return """<div class="scroll"><table><thead><tr><th>Session log</th><th>Mean fps</th><th>Median</th><th>Lowest</th>
<th>Minutes</th><th>Buttons / taps</th><th>Details</th></tr></thead><tbody>"""+''.join(rows)+'</tbody></table></div>'
def packages():
    rows=[]
    for id in ('DDLP00001','DDLPQ0001'):
        f=Path(id)/(id+'.json')
        info=json.loads((out/f).read_text(encoding='utf-8'))
        assert info['id']==id and len(info['members'])==8
        pkg=Path(id)/(id+'.vpk')
        assert digest(out/pkg)==info['sha256']
        link=href(f,"All eight files")
        rows.append(f"""<article><h3>{esc(info['title'])}</h3>
<p>{id} &nbsp;·&nbsp; {info['version']}</p><small>VPK &nbsp;·&nbsp; SHA-256</small><code>{info['sha256']}</code>
<small>eboot.bin</small><code>{info['members']['eboot.bin']}</code><small>sce_sys/param.sfo</small><code>{info['members']['sce_sys/param.sfo']}</code>{link}</article>""")
    return '<div class="grid">'+''.join(rows)+'</div>'

page="""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>DDLC Plus! · Vita playtest</title>
<style>
*{box-sizing:border-box}body{margin:0 auto;background:#f6f7fb;color:#192340;font:16px/1.53 Segoe UI,system-ui,sans-serif}
main,header>div{max-width:1160px;margin:auto;padding:28px 34px}
header{background:#192340;color:white;border-bottom:5px solid #ff8fbe}
h1{font-size:clamp(30px,5vw,47px);letter-spacing:-.043em;line-height:1.04;margin:12px 0}
h2{font-size:24px;letter-spacing:-.025em;margin:28px 0 6px}
h3{margin:0;font-size:21px}
p{max-width:89ch;margin:6px 0 18px}
header p{color:#dbe2f9;margin:6px 0}
nav{display:flex;flex-wrap:wrap;gap:6px 21px;margin:0 0 18px;font-size:15px}nav a{text-underline-offset:4px}h2{scroll-margin-top:12px}
.eyebrow{font-size:13px;font-weight:650;letter-spacing:.13em;color:#ffb4d2}
a,summary{color:#334f98;font-weight:625;text-decoration-thickness:1px;text-underline-offset:3px}
a:hover,summary:hover{color:#b0205e}summary{cursor:pointer}
details,article{background:white;border:1px solid #d5ddf0;border-radius:10px;padding:14px 18px;margin:12px 0}
article{min-width:0;margin:0;padding:19px 22px}
details>p{margin:10px 0 14px}details[open] summary{color:#1b2f63}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:15px}
figure{margin:0}img{display:block;width:100%;height:auto;box-shadow:0 2px 6px #15243b20;border-radius:4px}
figcaption{font-size:14px;color:#425274;margin:6px 0 2px}
small{color:#566585;font-size:13px}
code{font:13px/1.45 Consolas,monospace;display:block;overflow-wrap:anywhere;margin:3px 0 12px}
.scroll{overflow:auto}table{border-collapse:collapse;font-variant-numeric:tabular-nums;width:100%;background:#fff;text-align:right}
td,th{padding:9px 13px;border-bottom:1px solid #d9e0f0;vertical-align:top}th{font-size:14px;background:#233359;color:#fff;white-space:nowrap}td:first-child,th:first-child{text-align:left}
td:first-child{min-width:192px}td:last-child{width:128px}
.dig{font-size:12px;border:0;margin:0;padding:0}.dig code{white-space:normal;width:120px;text-align:left}
.note{background:#ffedf4;padding:12px 20px;border-left:4px solid #ba2664;border-radius:4px;margin:18px 0}
footer{padding-top:26px;color:#51617b;font-size:14px}
@media(max-width:700px){.grid{grid-template-columns:1fr}main,header>div{padding:18px 14px}details{padding:12px}body{font-size:15px}}
</style>
<header><div><div class="eyebrow">PLAYSTATION VITA &ensp; / &ensp; LOCAL TEST RECORD</div><h1>DDLC Plus!</h1>
<p>On-device captures, frame timing and package verification</p></div></header>
<main><nav aria-label="Report sections"><a href="#start">Install</a><a href="#route">Main game</a><a href="#revised">Revised player</a><a href="#qa">QA tests</a><a href="#fps">Performance</a><a href="#pc">PC checks</a><a href="#hashes">Packages</a></nav><p>These screenshots came from the Vita over the control bridge. Select a picture to see its original 960 × 544 capture. Log summaries link to the original files. Keep this page with the adjacent runs and checks folders.</p>"""
def earlier():
    text=shots('QA3 · poetry, language switching and the first unlock',
        "QA3, ordinary play with the game's Skip option. All 20 words were chosen by touch from the pages shown. The score for the target was 60 out of 60. A save from the choice screen also loaded after closing and reopening the app.",[
        ('27-poem-01','First word selection'),('27-poem-20','Twentieth word selection'),
        ('30-QA3-choice-Yuri','Branching dialogue'),('32-QA3-read-ja','Japanese poem reader'),
        ('34-QA3-sides','Earned Side Stories'),('44-QA3-slot35','Cold launch and slot 35')])
    text+=shots('Story languages on the handheld',
        'QA3 in manual mode. Each setting changed the current story. The interface also uses English control hints.',[
        ('24-QA3-en','English'),('18-QA3-de','German'),('19-QA3-fr','French'),('20-QA3-it','Italian'),
        ('21-QA3-pt','Brazilian Portuguese'),('22-QA3-spa','Spanish for Spain'),('23-QA3-spa9','Latin American Spanish'),
        ('13-QA3-ru-restored','Russian after quick load'),('09-QA3-ja-first','Japanese'),('15-QA3-ko','Korean'),
        ('16-QA3-zh-cn','Simplified Chinese'),('17-QA3-zh-tw','Traditional Chinese')])
    text+=shots('Pictures, music and desktop interaction',
        'QA4. The mini player, seeking, Pictures and badges were tested before using any chapter jumps. The touch toggle and two-song playlist were tested later on the same QA profile.',[
        ('74-QA4-mini','Desktop player'),('75-QA4-mini-pause','Seeking while paused'),('76-QA4-gallery','Unlocked pictures'),
        ('101-QA4-touchdisabled','Touch disabled'),('102-QA4-touchrestored','Touch restored and nickname editor'),('105-QA4-myplaylist-two','Two-track playlist')])
    text+=shots('Clock puzzles and music variants',
        'QA4 checkpoints supplied the clock and story conditions. Each of seven files rejected a time one minute later. Playback triggered the two variants at 52.800 and 20.117 seconds. No clock changes on the Vita.',[
        ('80-QA4-wrong-minute','Outside the minute'),('81-QA4-clock1','Inside the minute'),
        ('82-QA4-clock2','Second file'),('83-QA4-clock3','Third file'),('84-QA4-clock4','Fourth file'),
        ('85-QA4-clock5','Fifth file'),('86-QA4-clock6','Sixth file'),('87-QA4-clock7','Seventh file'),
        ('91-QA4-candy25-unlock','First unlock'),('94-QA4-candy27','Hidden track on the desktop')])
    text+=shots('Later acts, endings and extra modes',
        'Spoilers. Earlier QA builds with chapter and unlock checkpoints. Both full credit sequences ran on the handheld. The two versions of Test VM are included in the timing history.',[
        ('111-testvm2','Test VM after optimizing text'),('118-long-poem','Long poem'),
        ('122-forced-choice','Scripted choice'),('126-plus-staff','Plus credits'),('134-main-staff','Main credits'),
        ('136-clear-dialog','Special ending'),('149-monika-saveblocked','Scripted save restrictions'),
        ('152-virtual-delete-entry','Virtual deletion'),('160-early-restore','Fictional system reset'),
        ('166-old-save-rejected','Old save restriction')],old)
    return text
def host_checks(folder):
    assert re.fullmatch(r'[0-9-]+',folder)
    def link(name,title):
        path=Path('checks')/folder/(name+'.txt')
        assert (out/path).stat().st_size>0
        return href(path,title)
    for name,pkg in [('verify','DDLP00001'),('verify_qa','DDLPQ0001')]:
        summary=(out/'checks'/folder/(name+'.txt')).read_text(encoding="utf-8-sig")
        sha=json.loads((out/pkg/(pkg+'.json')).read_text(encoding="utf-8"))['sha256']
        assert ('PASS '+pkg+' 01.00 ') in summary and sha+' bundle ' in summary
    items=[('source_check','PC file integrity'),('verify','Regular VPK'),('verify_qa','QA VPK'),('branches','Branch coverage'),('fullcheck','Simulated draw states'),
           ('check_media_built','All images and audio'),('check_credits','Credits'),('regress_normal_-built','Saves and controls'),('campaign_normal_-built','Full collection'),
           ('check_features_normal_-built','Story options and desktop'),('check_library_normal_-built','Gallery reader and playlists'),
           ('check_controls_normal_-built','Four acts via controls'),('check_text_built','Language and glyph checks'),('check_scenes_built','Scene samples'),('check_qa_built','QA shortcuts')]
    return '<p>'+' &nbsp;·&nbsp; '.join(link(a,b) for a,b in items)+'</p>'
def testing(logs):
    return """
<h2 id="fps">Handheld performance</h2>
<p>Each session ended through the in-game power menu. The log digest was compared with the Vita after exit. Averages use total frames divided by time across complete intervals. The median and minimum use about 15-second intervals and include idle screens. Network latency is never used to estimate frame rate.</p>
<p>The first two logs cover the initial executable, including the slow Test VM screen. Text batching improved that screen in the third log. Later builds also counted mixer output errors. Audio verification used the app’s decoder, sample and output counters. The bridge does not supply speaker audio.</p>"""+timings(logs)+"""
<h2 id="pc">PC verification</h2>
<p>On the PC, the original game data feeds the same Lua interpreter logic through a host backend. The controller test simulates button and touch events and time. The larger collection test accelerates narrative progression and covers additional routes. Only the Vita captures above demonstrate native display and input.</p>"""
def finish(body):
    target=out/'Playtest.html'
    target.write_text(body+'<h2 id="hashes">Package manifests</h2>'+packages()+
        '<footer>Personal workspace copy &nbsp;·&nbsp; '+href(Path('RECOVERY.md'),'Recovery and verification notes')+'</footer></main></html>',encoding='utf-8')
    content=target.read_text(encoding='utf-8')
    refs=re.findall(r'(?:href|src)="(.*?)"',content)
    linked=set()
    for ref in refs:
        if ref.startswith('#'):
            assert content.count('id="'+ref[1:]+'"')==1,ref
            continue
        f=out/html.unescape(ref)
        assert f.is_file() and f.resolve().is_relative_to(out.resolve()),f
        linked.add(f)
    print(target,'links checked',len(refs),'unique files',len(linked),'screenshots',content.count('<img '))
    # Hash only the linked artifacts plus the page and the two local VPKs.
    linked.add(target)
    linked.update(out/id/(id+'.vpk') for id in ('DDLP00001','DDLPQ0001'))
    (out/'Playtest.sha256').write_text(''.join(digest(f)+'  '+f.relative_to(out).as_posix()+'\n'
                                               for f in sorted(linked)),encoding='utf-8')

def new_features():
    return shots('QA5 · reader, playback and accessibility',
        'The first four images include one earned poem, first read in English and then in Japanese, and a playlist restored from the earlier test. Opening DDLC on this earlier test profile led to an early ending because it had only one virtual character file. This was confirmed from a backup. The later music, letter and contrast tests used QA checkpoints.',[
        ('119-QA5-read','Select from artwork · English'),
        ('120-QA5-read-ja','Touch in the gallery · Japanese'),
        ('121-QA5-playlist','Playlist restored after update'),
        ('123-QA5-recovered','Returned to the desktop after an early ending'),
        ('124-QA5-minibefore','New song notification before opening the player'),
        ('125-QA5-miniafter','Returning from Music cleared the badge'),
        ('126-QA5-message','First page of a letter'),
        ('127-QA5-message-end','Last page of the letter'),
        ('130-QA5-letter-ru','Alternate letter from the gallery · Russian'),
        ('131-QA5-contrast','High contrast after closing the menu with Triangle')])+shots('QA4 · real playback time and controller input',
        'The QA build supplied a music prerequisite. The 20-minute timer counted active playback in the app. Moving the left stick up and down selected the music achievement and released cleanly. The snapshot after exit held 1,200 seconds.',[
        ('108-QA4-leftstick','Achievement 16 before the threshold'),('109-QA4-20minutes','Achievement 16 after the threshold')])


def regular():
    return shots('Regular game · first launch and cold load',
        'DDLP00001 launched from a new installation. A bridge tap on the Start button in LiveArea reopened it after an ordinary exit. The background and dialogue above row 469 matched the pre-exit capture pixel for pixel. The test used the on-screen name Vita.',[
        ('150-regular-title','Title screen on the Vita'),
        ('152-regular-typed','Name entry after the empty-name check'),
        ('153-regular-start','Opening scene'),
        ('154-regular-history','History after hiding and restoring the dialogue'),
        ('156-regular-save','Before the first exit · chapter 0'),
        ('157-regular-desktop','First visit to the Plus desktop'),
        ('159-regular-exit','Closed to LiveArea'),
        ('162-regular-login','Cold start · sign in after boot'),
        ('168-regular-slot36','Manual slot 36, quick save and autosave'),
        ('170-regular-loaded','After loading · same position and dialogue')],expanded=True)+shots(
        'Regular game · first three writing rounds',
        'Spoilers. Skip stopped for choices, poems and other prompts. The first two rounds used checked batches of up to ten touches. For the third, each word was chosen from the visible grid using the scoring table. It was possible to score 59 for Natsuki with the words on these pages. The log shows scores of 41 / 59 / 20 and the three-character unlock.',[
        ('164-regular-fast','Continue Skip after choices enabled for the test'),
        ('165-regular-fastverify','Instant text, 1-second Auto and Skip unread enabled'),
        ('172-act1-teach','First instructions'),
        ('173-act1-poem','First writing round'),
        ('176-act1-share','Sharing menu with four choices'),
        ('177-act1-sayori','A poem before scrolling'),
        ('178-act1-sayori2','The last line after pressing Cross'),
        ('188-act1-choice','Third option tested by touch'),
        ('190-act1-word2','Second writing round'),
        ('201-day2-return','Second day decision'),
        ('205-word-04','Third round · page with no 3-point Natsuki option'),
        ('205-word-08','The special word earned on page 8'),
        ('205-word-20','Twentieth word selection'),
        ('208-day3-n','A newly earned poem')])


def acts():
    return shots('Regular game · first act change and special poems',
        'Spoilers. This sequence used the same continuous session. The chapter transition intentionally prevents loading the earlier save. After the new title started, special artwork could be accepted or declined. Frame 227 was captured mid-transition and shows parts of two scenes. The next capture of the same line is clear. The control bridge cannot establish what appeared on the panel at that instant.',[
        ('213-day3-end','Weekend choice'),
        ('214-day4-outing','Later dialogue branch'),
        ('218-act1-continue','Automatic reading reached the first ending'),
        ('219-act2-title','Altered title'),
        ('220-act2-slot','Earlier save thumbnail still present'),
        ('221-act2-refused','Story-specific refusal and unlock'),
        ('222-act2-new','Changed opening dialogue'),
        ('223-act2-intro','Special-poem prompt'),
        ('224-act2-special1','Accepted artwork'),
        ('225-act2-words','Changed writing round'),
        ('227-act2-day1','Composite captured during the transition'),
        ('227b-act2-recover','Same line after the transition'),
        ('235-act2-specialmenu','Start of repeating choice'),
        ('237-act2-shake','After alternating touch and Cross'),
        ('238-act2-zoom','Camera at the last repetition'),
        ('239-act2-repeat-end','Ninth input leads to the next poem')])


def second_act():
    return shots('Regular game · later choices and special artwork',
        'Spoilers. A subsequent dialog stopped a running skip. Automatic reading then stopped at the next choice. The last special poem has a blank question in the script. The camera and cursor effects are deliberate. The D-pad wrapped from the first to the last of ten rows. The game logged choice 10. Graphic frames from the following sequence are excluded here.',[
        ('242-act2-day2share','Two responses initially visible'),
        ('246-act2-d2reply','Dialog interrupted Skip'),
        ('248-act2-afterok','Final response opened after the dialog'),
        ('251-act2-special2','Second special artwork'),
        ('254-act2-six11','Sixth writing round · turn 11'),
        ('258-act2-d3respond','Single-option prompt'),
        ('259-act2-d3respond2','Confirmation'),
        ('260-act2-d3respond3','Return to the list'),
        ('266-act2-specialprompt','Blank question as scripted'),
        ('267-act2-special3','Third special artwork'),
        ('270-act2-rigged','Selection returned to the scripted row'),
        ('271-act2-ten','All ten choices visible at once')])

def third_act():
    return shots('Regular game · last writing round and desktop',
        'Spoilers. Act 3 waited 24.99 seconds before its first random topic. R triggered the scripted fast-forward response. From the in-game desktop, the virtual Files app read the real Vita clock. No system time change or QA clock was active.',[
        ('279-act3-begin','Act 3 prompt'),
        ('281-act3-word1','Last writing round · turn 1'),
        ('282-act3-word11','Last writing round · turn 11'),
        ('283-act3-win','After the final input and achievement'),
        ('284-act3-paper','In-game poem reader'),
        ('286-act3-talk','Initial wait before a conversation'),
        ('287-act3-topic','First conversation after the wait'),
        ('288-act3-skip','Response to R'),
        ('289-act3-desktop','Progress, unlocked content and notifications'),
        ('290-act3-root','Virtual root directory'),
        ('291-act3-clockfolder','Nested time-locked file'),
        ('292-act3-locked','Real time · 12:54 · locked'),
        ('294-act3-open','Real time · 12:55 · opened'),
        ('295-act3-endpage','Last page of the file after R and touch'),
        ('297-act3-chars','Only one character remains in this profile'),
        ('298-act3-confirm','Confirmation defaults to Cancel'),
        ('299-act3-empty','After cancelling once, then confirming'),
        ('300-act3-reentry','Returning to DDLC triggered the next scene')])


def additional():
    return shots('Earlier handheld tests · saves, locked content, Mail and Equals',
        'QA1 used ordinary controls first. The side save in slot 4 came from a checkpoint and loaded on a cold launch. A later all-unlocked QA checkpoint supplied the populated inbox, Equals and Test VM. The final two images show a timed special poem in the revised QA2 build.',[
        ('29-overwrite','Manual slot overwrite prompt'),
        ('33-delete-second-slot','The second slot after deleting a test save'),
        ('35-sidelock','Locked Side Story'),
        ('37-restricted','Protected virtual file'),
        ('39-poemwords','The file containing the word table'),
        ('80-side-cold-slot','Side save after a cold launch'),
        ('81-side-resumed','Side Story resumed'),
        ('82-lockedart','Collection with locked pictures'),
        ('84-wallpaper','Wallpaper set from Pictures'),
        ('90-mail-empty','Mail before the unlock checkpoint'),
        ('92-mail-read','Reading a message'),
        ('94-sides-unlocked','Unlocked stories and Test VM'),
        ('97-equals','Equals'),
        ('103-repeat-seen','Repeat track in Music'),
        ('120-special5','Timed special poem before the reveal'),
        ('121-special-timer','Same artwork after the timer')],old)+shots(
        'Earlier handheld tests · desktop, side chapters, files and camera',
        'QA3 in manual mode through both parts of Understanding. Later scenes used checkpoints for their prerequisites. Recording mode is a dialogue option only. It never starts a real recording.',[
        ('05-QA3-draw','Selection box on the desktop'),('06-QA3-awards','Local achievements'),
        ('35-QA3-understanding','Understanding Part 1'),('36-QA3-sy1-end','Back to the desktop'),
        ('37-QA3-sy-part2','Understanding Part 2'),('38-QA3-sy2-end','Second completion'),
        ('47-QA3-close-up','Character close-up'),('48-QA3-respect','Respect'),
        ('54-QA3-open2','Story-created file'),('56-QA3-open3','File with a long name'),
        ('57-QA3-timed-pause','Pause during the timed interruption'),('60-QA3-read-trace','The story’s fictional error log'),
        ('62-QA3-recording','Recording mode dialogue'),('63-QA3-stream-zoom','Camera zoom')])


def fourth_act():
    return shots('Regular game · standard ending and credits',
        'Spoilers. The Act 4 title, autosave, altered dialogue and message sequence followed the in-game file change. One stale screenshot reference was rejected before sending a button. A fresh capture verified the scene. The credits ran without input. The app log records the opening cue, the changes to the song and staff roll and the return to the final message.',[
        ('301-act4-resume','Last title screen'),
        ('302-act4-start','Chapter opened with an autosave'),
        ('303-act4-pause','Scripted stop during Skip'),
        ('304-act4-auto','Auto stopped at a message after the standard ending unlock'),
        ('305-act4-dialog1','Dialogue between messages'),
        ('311-act4-dialogs','Last dialog before the credits'),
        ('312-act4-creditstart','Start of the credit sequence'),
        ('313-act4-creditlyrics','Lyrics timed to the song'),
        ('314-act4-roll','First staff credit'),
        ('315-act4-roll-mid','Later staff credit'),
        ('316-act4-letter','Final artwork after the credits'),
        ('317-act4-read','Large text with Select'),
        ('318-act4-endread','End of the letter with Cross'),
        ('319-act4-explain','Instructions for the in-game reset'),
        ('320-regular-complete','Desktop with 41% collected'),
        ('322-regular-exit','Back in LiveArea after a normal exit')])

def overview(s):
    t=s['timing']
    assert s['normal_exit'] and not s['qa_jumps'] and 'DDLP00001' in s['app']
    assert 'final_message' in s['unlocks'] and 'postcredits_loop' in s['labels']
    assert len(s['poems'])==7
    return f"""
<h2 id="route">Regular game on the handheld</h2>
<p>The first player package, version 01.00, ran this route. The subsequent revision corrected the paper texture behind one Side Story poem. All seven other package members are unchanged. The later galleries show the retest in the revised player. I began with an empty profile, closed to LiveArea, reopened the game by touch and loaded the opening scene. The next session followed one continuous route through all four acts, seven writing rounds and the standard ending. It used the real Vita control bridge, the user-facing Skip and Auto settings and bounded touch selections. The regular package contains no chapter jumps or input replay.</p>
<div class="grid"><article><h3>140 selections</h3>All 20 turns in seven rounds appeared in the log. The selected words from the third round gave exactly the scores expected from the supplied word table.</article><article><h3>{t['weighted_fps']:.2f} fps</h3>Weighted mean across {t['samples']} complete intervals in the continuous session. Includes reading and menu time. The lowest interval was {t['min_fps']:.2f} fps.</article></div>
<p style="margin-top:16px">{href(current/'final-verification.txt','Installation and archive checks')} &nbsp;·&nbsp; {href(current/'route.txt','Run verification')} &nbsp;·&nbsp; {href(current/'inputs.txt','Bridge commands')} &nbsp;·&nbsp; {href(current/'observations.txt','Observations')}</p>
<div class="note"><strong>Story spoilers</strong> are grouped in the expandable galleries below. Raw files can include distressing images. The first gallery covers the opening and a cold load.</div>"""

def bonus():
    return shots('Regular game · earning Trust, Part 2',
        'The Plus desktop retained 41% after a cold start. Trust, Part 2 was locked until completing Part 1. Its second poem exposed a filename lookup problem in the player build. Both poems call for the same sheet with two ink stains.',[
        ('326-regplus-cold','Progress intact after closing the first playthrough'),
        ('328-regplus-trustlock','Attempt to play Part 2 before Part 1'),
        ('331-regplus-trustline','First line after the timed opening'),
        ('333-regplus-sideread','Page turn in Trust, Part 1'),
        ('338-regplus-trustunlocked','Part 2 available after Part 1'),
        ('339-regplus-trust2','Part 2 opened from the list'),
        ('340-regplus-trust2finish','First use of the stained paper'),
        ('342b-regplus-paper','Second use before the correction · dark text against the classroom')])

def more_qa():
    return shots('QA6 · Trust correction and the later Side Stories',
        'Spoilers. Checkpoint 12 opened the extra content. Every part started from the Side Stories list. User-facing Skip advanced the dialogue. It stopped for the poems and the timed sequence in Respect. The two Trust poems now resolve the same background in the packaged texture list.',[
        ('351-QA6-checkpoints','Only QA shortcut used in this session'),
        ('352-QA6-trust','Opening line of Trust, Part 2'),
        ('354-QA6-stain','First page of the pair'),
        ('356-QA6-trustpaper','Restored background on the second page'),
        ('357-QA6-past-paper','Story continued after Cross'),
        ('361c-QA6-nmend','Respect resumed after the timed sequence'),
        ('362-sn1','Balance, Part 1'),
        ('363b-sn3','Balance, Part 2 · first page'),
        ('364-QA6-read-page','Second page with R'),
        ('365-QA6-read-end','Third page with touch and Cross'),
        ('368-ym1','Reflection, Part 1'),
        ('370-ny1','Self-Love, Part 1')])+shots('QA6 · Equals, full Plus credits and Mail',
        'The log shows 147.658 seconds between the credits cue and the desktop, without any further input. Afterward the nine available messages were opened from the list. The read status for all nine persisted after exit. The QA shortcut had already granted the associated unlock.',[
        ('372-epilogue','Equals opening'),
        ('374-QA6-rolldown','Start of the Plus credits'),
        ('375-QA6-plusstaff','Credits with illustration'),
        ('376-QA6-plusstaff-mid','Staff roll and scenery change'),
        ('377-QA6-plusstaff-close','Late staff roll'),
        ('378-QA6-equals-return','Automatic return to the desktop'),
        ('379-QA6-allmail','Nine unread'),
        ('380-QA6-mail-3','Third message'),
        ('382-QA6-mail-9','Ninth message'),
        ('383-QA6-read-all','Zero unread'),
        ('385-QA6-exit','QA closed through the game menu')])

def revised():
    return shots('Revised player · Trust and Understanding',
        'Both Trust sheets and the repeated second page matched the corrected QA captures in every pixel of the 623 × 535 paper area. Understanding, Part 2 was gated behind Part 1. This session used the ordinary game, with Skip and no QA shortcuts.',[
        ('393-r2-desktop','Resumed with 48% collected'),
        ('395-r2-trust','Trust, Part 2 opened again'),
        ('397-r2-first-paper','First paper with the corrected background'),
        ('398-r2-second-paper','Second paper with the corrected background'),
        ('399-r2-paper-recheck','Repeat capture after the text settled'),
        ('400-r2-past-paper','Returned to the classroom'),
        ('402-r2-trust-complete','50% after Trust'),
        ('404-r2-understanding-lock','Part 2 locked before finishing Part 1'),
        ('405-r2-understanding1','Understanding, Part 1'),
        ('408-r2-understanding2-unlock','Part 2 available from the menu'),
        ('409-r2-understanding2','Understanding, Part 2'),
        ('411-r2-understanding2-end','53% after Understanding')])+shots('Revised player · Pictures and Music',
        'The music app advanced automatically at the end of one song, then repeated the next song with repeat enabled. The mini player resumed from the paused position. Both tracks and the selected wallpaper were retained after a full restart.',[
        ('413-r2-trust-reader','Text view in Pictures'),
        ('414-r2-trust-reader-end','End of the document'),
        ('416-r2-gallery-trust','Picture information'),
        ('418-r2-gallery-zoom','Zoom and pan with the stick'),
        ('419-r2-gallery-desktop','Chosen desktop wallpaper'),
        ('422-r2-playlist','Two-track playlist'),
        ('423-r2-seek-playlist','Seek close to the end of the first song'),
        ('424-r2-next-track','Second song began'),
        ('426-r2-repeated','Repeat current track'),
        ('427-r2-mini','Mini player paused'),
        ('434-r2-wall-signin','Sign-in screen after restarting'),
        ('436-r2-restored-playlist','Playlist restored')])

def reset_and_load():
    return shots('Revised player · virtual Files, reset and the first poem',
        'The in-game reset was first cancelled, then confirmed from the Files app. The profile changed from cycle 6 to 7, restored all four virtual characters, cleared the main game slots and kept the Plus collection, pictures, playlist and wallpaper. A new playthrough then scored 60 / 35 / 25 with 20 chosen words.',[
        ('438-r2-traceback','Virtual traceback file'),
        ('440-r2-poemwords','Poem word file'),
        ('441-r2-reset-prompt','In-game reset with Cancel selected'),
        ('442-r2-reset-cancel','Desktop after cancellation'),
        ('443-r2-reset','Virtual machine restoring'),
        ('446-r2-slots-check','Last six manual slots after reset'),
        ('447-r2-empty-attempt','Empty slot, quick load and autosave checks'),
        ('449-r2-restored-characters','All four character files'),
        ('450-r2-reset-playlist','Both tracks remain'),
        ('453-r2-new','New game with a different name'),
        ('455-poem-01','First grid'),
        ('455-poem-20','Twentieth grid')])+shots('Revised player · manual load, deletion and autosave',
        'The opening choice was saved to slot 1 and restored after a full exit and restart. The 960 × 469 scene, including the prompt and all four buttons, matched exactly. Cancelling deletion kept the test slot. Confirming removed it from the list. Select still loaded the autosave. The replayed scene followed a different sharing order.',[
        ('456-r2-choice','Choice before saving'),
        ('458-r2-choice-saved','Saved to slot 1'),
        ('466-r2-load-menu','After relaunch, slot 1 and autosave populated'),
        ('468-r2-restored','Same four choices after load'),
        ('470-r2-page','Page turn in the first poem'),
        ('471-r2-return','Three characters left'),
        ('473-r2-delete-prompt','Slot 1 with Cancel selected'),
        ('474-r2-cancel','Still present after Cancel'),
        ('475-r2-removed','Slot cleared with the autosave intact'),
        ('476-r2-autoload','Autosave restored the first line of the chapter'),
        ('478-r2-reorder','Another choice opened a different poem'),
        ('479-r2-share3','Another set of three characters left')])


def grid():
    return shots('Revised player · quick save in mid-poem',
        'After two choices with the D-pad and analog stick, the quick slot recorded scores of 4 / 6 / 2. Selecting another word earned a picture. After restarting, Triangle loaded the same ten words at turn three. The new picture stayed unlocked. I used the backed-up word order and the PC word table to plan the remaining 18 taps. The final score matched 36 / 65 / 24 including five points from the dialogue choice.',[
        ('486-r2-decision','The dialogue choice before writing'),
        ('487-r2-second-01','First grid, D-pad'),
        ('488-r2-second-02','Second grid, analog stick'),
        ('489-r2-second-03','Third grid before saving'),
        ('490-r2-poem-save','Quick slot empty'),
        ('491-r2-grid-quick','Triangle saved the round'),
        ('492-r2-word-unlock','Fourth grid after selecting the bonus word'),
        ('500-r2-grid-load','A cold start with both quick slot and autosave'),
        ('501-r2-grid-restored','Restored grid · all 539 × 544 compared pixels match'),
        ('502-r2-grid-08','Turn eight'),
        ('503-r2-grid-15','Turn fifteen'),
        ('504-r2-grid-final','Autosave after the last word')])+shots('Revised player · earning mail and a new Side Story',
        'The collection reached 55% on a perfect poem and 56% on the next exclusive scene. Both notifications appeared. A message became available through ordinary progression. Respect, Part 1 opened from the list.',[
        ('494-r2-before-mail','No mail at 54%'),
        ('506-r2-mail-unlocked','A message and a new Side Story'),
        ('507-r2-mail-first','Inbox with one unread message'),
        ('508-r2-mail-read','Message opened from the inbox'),
        ('509-r2-inbox-return','Mail marked read, Side Story badge still visible'),
        ('510-r2-respect','Part 1 unlocked, Part 2 locked')])


def respect():
    return shots('Revised player · Side Story save across an in-game reset',
        'After the virtual machine reset, the main game’s quick slot and autosave were empty. The Side Story save in slot 1 loaded at the saved line with an exact match in the scene and dialogue. Finishing Part 1 unlocked Part 2. The timed sequence ran without input. The first message stayed read, and a second message appeared at 60%.',[
        ('511-r2-respect-open','Regular entry from the list'),
        ('512-r2-respect-dialogue','Scene before saving'),
        ('513-r2-side-save','Saved in slot 1'),
        ('515-r2-side-prompt','Virtual Files reset prompt'),
        ('518-r2-side-retained','Slot 1 survived the reset'),
        ('519-r2-side-reload','Scene after loading'),
        ('520-r2-respect-end','Part 1 finished at 58%'),
        ('521-r2-respect2','Part 2 available through the desktop'),
        ('522-r2-timed','Timed sequence'),
        ('523-r2-timed-end','Back to dialogue'),
        ('524-r2-respect2-end','Both parts complete'),
        ('525-r2-mail-second','First message read with one new message above it')])


def release(records):
    sessions=[s['timing'] for _,s,l,_ in records if re.match(r'(431|462|497|529)-r2-',l.stem)]
    assert len(sessions)==4
    duration=sum(t['seconds'] for t in sessions)
    fps=sum(t['frames'] for t in sessions)/duration
    snapshots=[('DDLP00001-r2-regular-plus','After Trust and Understanding'),
               ('DDLP00001-r2-branch','Choice save'),('DDLP00001-r2-quick','Mid-poem save'),
               ('DDLP00001-test-saves','After Respect'),('DDLP00001-clean','Fresh player verification')]
    evidence=' &nbsp;·&nbsp; '.join(href(current/d/'verified.txt',label) for d,label in snapshots)
    return f"""
<h2 id="revised">Revised player on the handheld</h2>
<p>Four gameplay sessions after the paper fix covered {duration/60:.1f} minutes of measured intervals at {fps:.2f} fps overall. This includes time reading and checking the menus. The logs show zero texture misses and zero decoder or output errors. The test profile reached 60% with the regular controls.</p>
<p>{href(current/'plus-checks.txt','Side Stories and save checks')} &nbsp;·&nbsp; {href(current/'word-picks.tsv','Word scores')} &nbsp;·&nbsp; {evidence}</p>"""+revised()+reset_and_load()+grid()+respect()

def handover():
    return f"""
<h2 id="start">Installed and ready for a new player</h2>
<p>Choose <strong>DDLC Plus!</strong> with the white and pink icon. The dark QA bubble is a separate build, with its own progress. The test saves were archived on the Vita and the PC. The last player launch reached the content warning. The app closed from that screen. The current profile contains default settings, no name, empty slots and no unlocks.</p>
<p>{href(current/'536-final-check.txt','Final on-device hashes')} &nbsp;·&nbsp; {href(current/'DDLP00001-clean'/'verified.txt','Fresh profile')} &nbsp;·&nbsp; {href(current/'DDLP00001-test-saves'/'on-device-archive.txt','Test archive receipt')}</p>
"""+shots('Final install · first-run state',
    'The game is closed in LiveArea. On launch the player can read the warning and choose whether to continue.',[
    ('532-r2-fresh-start','The regular package opened with the first-run warning'),
    ('534-r2-livearea-final','Final LiveArea screen after closing the game')],expanded=True)

def main(folder):
    records=stats(old)+stats(current)
    route=next(s for _,s,log,_ in records if log.stem=='323-regular-route')
    assert all(t in (out/current/'plus-checks.txt').read_text(encoding="utf-8-sig") for t in
               ['All 20 touchscreen selections','Mail unlocked and marked read','Timed scene in Respect'])
    assert 'fresh start verified' in (out/current/'DDLP00001-clean'/'verified.txt').read_text(encoding="utf-8-sig")
    body=page+handover()+overview(route)+regular()+acts()+second_act()+third_act()+fourth_act()+bonus()
    body+=release(records)+"""
<h2 id="qa">Separate QA title</h2>
<p>DDLPQ0001 provided access to rare and late-game conditions. Some of these checks used explicitly selected chapter, clock or collection checkpoints. Across the two titles the Vita ran all 13 Side Story parts, including Equals. I used the bridge for buttons, analog movement and touch. No automatic replay was armed. I did not play every route, random variation or language from beginning to end on the handheld.</p>"""
    body+=more_qa()+new_features()+earlier()+additional()
    body+="""
<div class="note"><strong>Limits of this test</strong> &nbsp; Fast-forward captures occasionally contain strips from adjacent frames. Stationary comparisons were clear. The screenshots cannot establish what those transitions looked like on the physical panel. The remote tests also cannot assess button feel or speaker quality.</div>"""
    body+=testing(records)+host_checks(folder)
    body+="""<p>The original 274 PC files matched the initial manifest. The player simulation reached 122 of 122 counted entries, reloaded a 100% profile and opened Test VM. The host checks covered 258 branch cases, 113 pictures, 28 music requests and 108 mail views. The local decoder read all 960 image keys and 101 audio streams. The language checks covered 15,157 dialogue entries and 42 choices per language.</p>"""
    finish(body)

if __name__=='__main__':
    import sys
    main(sys.argv[1])
