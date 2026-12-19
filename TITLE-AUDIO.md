# Title motion and speaker audio in v1.0.1

The original player submitted 900 frames during a 15.015-second title interval. Its two-pixel animation was rounded to whole coordinates. Each character could sit at the same position for many consecutive frames even at 59.94 fps.

The new title keeps the five menu targets stationary. Each portrait follows its own small arc, and the renderer passes the fractional offset to the texture sampler. The dots scroll by one diagonal repeat every three seconds. During the static part of the introductory splash the player prepares one title texture at a time. Skipping the splash still loads any missing textures on demand.

The mixer now rotates through four aligned buffers. A worker reads music and sound effects, opens the Vorbis streams and seeks to the initial playback position. The mixer takes the latest requested stream when ready. The samples, volume settings and media archive are unchanged. The two audio changes were tested together, so the listening test does not isolate their individual contributions.

## Handheld checks

The owner heard the rumble disappear through the Vita speakers and confirmed smooth motion in the QA build. Testing used the regular desktop and title path, including a cold start, the full splash and an early skip. Controller and touch events were also sent through the Vita bridge. No story fixtures, shortcuts, save injection or input replay were used on the console.

The QA build sampled the rendered pixels of the foreground portrait, logo and dot pattern. Across four 600-frame samples, the portrait and logo each changed on all 2,400 transitions. Four frame intervals exceeded 25 ms. The background sample sometimes covered a solid white gap. The player build omits these framebuffer reads.

| On the Vita | Regular player | QA |
| --- | ---: | ---: |
| Full 15-second intervals on the title | 7 | 8 |
| Title frame rate | 59.87–59.94 fps | 59.74–59.96 fps |
| Audio buffers submitted during the session | 7,989 | 11,773 |
| Longest mix with a 21.33 ms budget | 4.58 ms | 4.34 ms |
| Late mixes, late output intervals or API errors | 0 | 0 |
| Title music loops observed | 1 | 1 |

A late mix takes at least one block period. A late output interval exceeds 1.5 block periods. Timing comes from the game clock. The frame ranges exclude intervals that included startup, the splash or other menus. They measure average throughput for each interval, so they can coexist with occasional longer frames. The speaker check was a listening test on QA. The regular player used the same audio code and was checked with session counters.

Both builds handled menu sounds, touch selection, Help and return, and normal shutdown. The separate QA run also covered Settings, track changes, seeking, pause and resume, and re-entry from the desktop. The regular player loaded the existing profile. Installation preserved both profile files exactly. Normal gameplay refreshed those files on exit, and a field-by-field comparison found no changes to progress or settings. The optional profile was tested separately on PC.

## Verification

The two VPKs each contain eight verified files. Only `eboot.bin` changed in each package. The optional profile matches the v1.0 download. See [the build notes](BUILD.md) for the corresponding checks.

| Package | SHA-256 |
| --- | --- |
| DDLP00001.vpk | `91bf65f44862b6fa26549dcd38aded4608c3467a6934a79bcab1b0dcfea02277` |
| DDLPQ0001.vpk | `9fc3122c905fcbdf70ac3dbaceed0c03abd0e04b0ba545a0f6ad4533625e016b` |
| Optional profile.sav | `e19fab8969a2c0cc21d6f1c238dfb733753239e0c7b6b83d5e7265d9c2768aa8` |

Both Vita packages keep version **01.00**. The private GitHub release is **v1.0.1**. After launch the log identifies this code with `REVISION motion-audio-r1`.
