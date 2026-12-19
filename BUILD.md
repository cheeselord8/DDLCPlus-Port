# Local build and verification

Run the following from the supplied workspace in PowerShell 7. These commands do not connect to a Vita.

~~~powershell
Set-Location -LiteralPath 'C:\Users\captain\Documents\ports\ddlcplusport'
.\tools\rebuild.ps1 -Target Both -VerifyOnly
~~~

Verification uses the last generated ARM ELF, embedded Lua, generated media and VPKs in this workspace. The script rehashes the original PC files, runs the branch, scene, timing, controls, language and collection tests, reads each package's SFO, checks the bytes of all eight entries and checks the title-specific save paths. Only the QA build includes the test selector and artificial clock. Look for individual logs in the new timestamped directory under **outputs/checks**.

## Building locally

~~~powershell
# Update a test package from edited Lua or C sources.
.\tools\rebuild.ps1 -Target QA
# Recompile both packages using the already converted game data.
.\tools\rebuild.ps1 -Target Both
# Refresh script and localization bundles after changing the compiler.
.\tools\rebuild.ps1 -Target Both -Regenerate
~~~

The normal package is **outputs/DDLP00001/DDLP00001.vpk**. The test package is **outputs/DDLPQ0001/DDLPQ0001.vpk**. The adjacent JSON manifests include each package and member digest. Each build may receive a different whole-package hash because ZIP metadata includes file timestamps. Script data, generated files and build tools are also version sensitive. Verified earlier packages are in **outputs/rollback**, and the local builder moves superseded package copies to **work/archive**.

This is a workspace build. Keep the **work**, **third_party**, **outputs/source.sha256** and **Doki-Doki Literature Club Plus!** paths. These resources are intentionally excluded from the Git history. The code uses the Python executable recorded in **work/python.txt**, locally installed modules in **work/pylib**, the existing native VitaSDK toolchain in the setup project and the compiled shader objects under **third_party/libvita2d**. Use **-Sdk** or **-Python** to pass an alternative local path. Dependencies include Lua 5.4.8, Vita2D, stb_image and stb_vorbis. See **third_party/NOTICE.txt** for attribution.

## Recreating the conversion

For a fresh conversion, use a separate working copy with the same PC files, toolchain, local libraries and starting manifest. Run **.\tools\rebuild.ps1 -Target Both -Extract** there. This regenerates files inside the local work directory and reuses previously converted sound files and decompiled metadata if present. The complete extraction path is specific to the user's PC version. The incremental builds and verification commands above are the path used for iteration.

The supplied local Python environment includes UnityPy 1.25.4, TypeTreeGeneratorAPI 0.0.10, Pillow 13.0.0, Lupa 2.9, fontTools 4.69.1, imageio-ffmpeg 0.8.2, SoundFile 0.14.0 and NumPy 2.5.5. The original managed assemblies were inspected with local ILSpy command-line tools 11.3.0.10298 in **work/ilspy**.

1. **inventory.py**, **extract.py** and **parse.py** read the local Unity objects, script tables and metadata. **art.py** rebuilds sprite positions and **audio.py** prepares the compressed audio.
2. **compile_game.py**, **credits.py**, **textkeys.py** and **locales.py** turn the story, data tables, credits and translations into indexed data. **pack.py** lays out the bounded media archive. **live.py** prepares the icons and LiveArea.
3. **build.py** compiles the native engine, the selected Lua components and linked data with the VitaSDK. It creates a safe-mode executable and VPK with native Vita metadata. **verify.py** verifies the contents and the separation between player and QA code.
4. **src/main.c**, **media.c** and **text.h** implement controller and front touch input, clip playback, texture caching, font rendering and save I/O. **src/vm.lua** is the story interpreter. **state.lua** handles state and slots, **locale.lua** loads translations, **draw.lua**, **effects.lua** and **play.lua** render the game, and **menu.lua**, **desktop.lua** and **app.lua** manage interaction. **qa.lua** is included exclusively for DDLPQ0001.

## Reviewing the saved evidence

The [playtest report](outputs/Playtest.html) opens locally. Keep it alongside the **runs**, **checks**, **DDLP00001** and **DDLPQ0001** folders. Its links point at the captured files and the manifests in this workspace. The [recovery notes](outputs/RECOVERY.md) identify the exact recordings and revision.

- **tools/check_delivery.py** rechecks both VPKs, their rollback copies and the installation receipts. It works offline. Use **tools/check_delivery.py outputs/runs/20261219-101859-969 --initial** to check only the first player installation and its matching QA version.
- **tools/check_media.py --built** independently decodes every packaged image and audio stream in the shared archive. **tools/check_library.py --normal --built** opens each gallery entry, changes tracks and pages through all available messages using host-side unlocks. **tools/campaign.py --normal --built** checks that the player can earn all collection items.
- **tools/analyze_session.py** validates a downloaded log and its saved SHA-256, then computes timing from in-game frame counts.
- **tools/check_route.py** compares the regular game's saved and restored frames, checks the word grids, and verifies the four-act route in the regular log. **tools/check_snapshot.py** decodes archived slots and verifies their checksums.
- **tools/check_vita.py** and **tools/story_step.py** send live, bounded inputs. **tools/observe_vita.py** only reads the running app. These require the registered bridge, a current PID and a checked foreground. The recorded command lists are historical evidence. Never replay a previous session blindly.

### Rechecking the v1.0.1 update

The title test samples the normal Lua draw commands, checks the diagonal dot repeat, measures per-frame movement and verifies that the touch areas stay fixed. Only the QA executable samples pixels from the rendered framebuffer. See [the title and sound test](TITLE-AUDIO.md) for results and the differences between the builds.

From the original workspace, use these read-only checks to verify the two installed packages, the profile backups, the title frame intervals and the audio queue.

~~~powershell
$py=(Get-Content work/python.txt -Raw).Trim()
$env:PYTHONPATH="$pwd/work/pylib;$pwd/tools"
$env:PYTHONUTF8='1'
$run='outputs/runs/20261219-163757-374'
& $py -B tools/check_delivery.py $run
& $py -B tools/check_title_session.py "$run/022-qa-test.log" "$run/032-player-test.log"
& $py -B tools/check_snapshot.py "$run/player-original" "$run/player-after"
~~~

### Rechecking the v1.0 playtest

Run the following offline from the project root in PowerShell 7. These commands refer to the recorded sessions in **outputs/runs/20261219-101859-969** and **outputs/runs/20261218-213016-338**. The archived [original report](outputs/history/v1.0/Playtest.html), evidence and VPKs are under **outputs/history/v1.0**. Its checksum manifest uses paths relative to that directory. The old report generator and the two route scripts use the active session file. Run those only in a separate v1.0 workspace with the original run selected.

~~~powershell
$py=(Get-Content work/python.txt -Raw).Trim()
$env:PYTHONPATH="$pwd/work/pylib;$pwd/tools"
$env:PYTHONUTF8='1'
$run='outputs/runs/20261219-101859-969'
& $py -B tools/check_delivery.py $run
& $py -B tools/check_snapshot.py "$run/DDLP00001-r2-regular-plus" "$run/DDLP00001-r2-branch" "$run/DDLP00001-r2-quick" "$run/DDLP00001-test-saves" "$run/QA6-saves"
& $py -B tools/check_snapshot.py "$run/DDLP00001-clean" --fresh
~~~

**check_plus.py** compares the two corrected paper backgrounds, checks the Side Story sequences and credits, and verifies the regular player's virtual resets, playlist, collection and slot behavior. It uses the 20 manually reviewed word selections in **word-picks.tsv** and the saved grid from the quick slot for the second score check. **check_delivery.py** also checks the final device readback and confirms that the last session stayed at the opening warning with no progress recorded.

Do not run a build or installation to review an existing playtest. Rebuilding the packages can change their digests and invalidate the link to the installation evidence. **-VerifyOnly** leaves the packages in place.
