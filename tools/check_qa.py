"""Exercise QA-only jumps and ensure that time overrides expire on the desktop."""
from host import Host
import sys
h=Host(qa=True,source="--built" not in sys.argv)
g=h.g
assert g.qaEvent
h.qa(41)
assert g.S.state=='poetry' and g.S.game.turn==19
h.press("x x")
assert g.G.unlocks.speed_poetry and g.S.b=='ch1_main'
h.qa(42)
assert g.G.boxes==48 and not g.G.unlocks.draw_boxes
h.press('sq r d x sq l u x')
assert g.G.boxes==50 and g.G.unlocks.draw_boxes
h.qa(43)
assert g.U.page=='desktop' and g.G.unlocks.act_2 and not g.G.unlocks.candy_heartz_first
h.qa(44)
for case in range(1,8):
    assert g.U.clockCase==case and g.U.page=='files'
    h.press('select x')
    assert g.U.dialog and g.U.dialog.message.startswith('Unknown error.')
    h.press('x select x')
    assert g.U.page=='reader' and g.U.reader.body
    print(case,g.U.reader.title, 'PASS adjacent minute blocked and exact minute open')
    h.press('o R')
assert g.U.clockCase==1 and g.G.unlocks.project_plan_open
h.press('o o o o o o')
assert g.U.page=='desktop' and not g.U.clockCase and g.walltime()[1:3]==(21,15)
for i in range(1,51):
    h.qa(i)
    for n in range(4):h.tick(dt=.1)
print("PASS 50 test entries with no time override outside the QA case")
