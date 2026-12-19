# DDLC Plus! for PlayStation Vita

This personal homebrew adaptation runs locally on the Vita. It uses VitaSDK, Vita2D and a Lua 5.4 interpreter, with the story, music, art and localization data converted from the PC copy in this project. The installed game can run without this computer, Wi-Fi or the control bridge.

## Version 1.0.1

This update fixes speaker rumble and makes the title artwork float smoothly. It uses the same bubble, media and save format as v1.0. The Vita still displays **01.00**. To identify the update, look for `REVISION motion-audio-r1` near the top of `ux0:data/DDLP00001/session.log` after launch.

For a normal playthrough, install only **DDLP00001.vpk** from the [private release](https://github.com/cheeselord8/ddlcplusport/releases/tag/v1.0.1). Keep your existing saves. The separate **profile.sav** is an optional 100% profile with spoilers. It replaces the active profile, so back up the entire **ux0:data/DDLP00001/** folder before using it.

## Starting the game

Start **DDLC Plus!** from LiveArea for ordinary play. Its title ID is **DDLP00001**. The other bubble, **DDLC Plus QA** (DDLPQ0001), has its own saves, a test label in the upper right, and chapter shortcuts. For an unspoiled game, leave that bubble alone.

On the first launch, read the content warning. The story contains depictions of depression, self-harm and suicide. **Settings** includes optional warnings, reduced graphic effects and high contrast. On the title screen, choose **New Game**, enter a name with the onscreen keyboard and press **Start** to accept it.

At the title screen, choose **Exit DDLC** or press **Circle** to visit the fictional Plus desktop. During a story, press **Start** and choose **Exit DDLC**. This is how you reach Side Stories, Files, Pictures, Music, Mail and desktop settings. After visiting this desktop, launching the app may start at its simulated computer boot. Press **Cross** to skip the boot sequence, then **Cross** to sign in. Use **Start** on the desktop to return to DDLC. To close the app, select **Power off** on the game's desktop and choose **Close**. This returns to LiveArea.

## Controls

| In the story | Action |
| --- | --- |
| Cross or tap | Reveal the rest of the line, advance, or accept a choice |
| Circle | Hide or restore the dialogue window, or go back |
| Triangle or Start | Open or close the game menu |
| Square | Toggle automatic reading |
| L | Read recent dialogue. Use Up and Down to scroll, Left and Right for pages |
| Hold R | Fast-forward. By default this stops at unread text |
| Select | Quick save during eligible dialogue |
| D-pad or left stick | Move the cursor or navigate the poem word grid |
| Front touch | Select words and on-screen controls, including the shortcuts under dialogue |

Tap **Skip** for continuous fast-forward. **Settings** lets you allow skipping unread dialogue. The additional page on **R** controls whether skipping continues after choices, whether to skip the opening splash and whether to use the recording variant of the story. Recording mode is a story flag. It makes no recording. The optional **Desktop nickname** supplies a second name for the story without accessing your system account. During scripted interruptions the shortcuts may disappear. A tap outside an active control can advance dialogue.

- **Names** use Cross or touch to add a letter, Square to erase, L and R for case and Start to confirm. The keyboard supports up to 12 Latin letters, digits, spaces and hyphens.
- **Poems** use Up and Down to scroll. L and R move a page. Cross advances to the next page or continues the story. Circle closes the poem.
- **Save and Load** have 36 manual slots on six pages. L and R change pages. Triangle saves to the quick slot on Save and restores it on Load. Select on Load opens the autosave. Square requests deletion of a selected slot. To save in the middle of a poem, press Start, open Save Game and press Triangle. To resume that grid, open Load Game and press Triangle. Some parts of the story intentionally restrict saving or access to older slots.
- **Story language** is the last entry in Settings. The game supports English, German, French, Italian, Brazilian Portuguese, Spanish for Spain and Latin America, Russian, Japanese, Korean, Simplified Chinese and Traditional Chinese. You can change languages during play. Control hints, some custom dialogs and baked text in artwork remain in English.

## On the Plus desktop

| App or control | Action |
| --- | --- |
| Side Stories | Up and Down choose a story. Left and Right switch parts. Cross starts the selected part. More stories unlock through play |
| Files | Cross opens an entry. Circle goes up a level. Square requests deletion of a virtual character file. Some files use the local Vita clock |
| Pictures | Cross opens a picture or toggles zoom. Pan with the D-pad. L and R switch pictures. Triangle displays information. Square sets the desktop wallpaper. Select opens large, translated text for unlocked poems and letters |
| Music | Cross plays or pauses. Triangle switches lists. Square adds or removes a track. Start toggles repeat. L and R change tracks. Left and Right seek ten seconds. Tap the progress bar to seek |
| Mini player | Return to the desktop while music plays. Left pauses or resumes. L and R change tracks. Right reopens Music |
| Mail | Cross opens a message. Up and Down scroll. L and R page through it |
| Triangle | View the 19 local achievements. L and R move a page. Cross shows details |
| Square | Start drawing a selection box. Resize with the D-pad and finish with Cross or cancel with Circle. You can also drag on the wallpaper |

**Trust, Part 1** begins with about 27 seconds in an empty classroom while the music plays. Wait for the first line or press Cross to move past this pause.

When **Read text** appears, press **Select** to open the larger text. This also works on the two ending letters. Use Cross to turn the page, tap the top or bottom of a document to go back or forward, and press Circle to return. You can still view the original artwork.

The fictional Files app is isolated from Vita storage. Story file changes and the simulated reset happen inside the game's profile. The in-game reset clears main-story progress and main-story save slots. Side Story saves, the Plus collection, read mail, playlist and wallpaper carry over. Back up the entire **ux0:data/DDLP00001** folder with the app closed if you want to keep a separate copy. The **porttest-20261219-101859-969** subfolder holds the archived playtest saves. The game ignores that subfolder. The test title keeps its own saves and logs in **ux0:data/DDLPQ0001**.

## About this version

The desktop and menus use a Vita-specific layout. The game reads the supplied story from its own on-device data. It does not import PC saves. The game scales most full-screen artwork to 960 × 540 and uses compressed stereo audio. Some camera moves, transitions and distortion effects are simplified. Backgrounds, music and progression work locally. The achievements remain in the game profile and do not sync with PSN.

## Local development

The game data and builds are personal copies. Keep the PC game, extracted assets and packages in this workspace and on your device. The [build notes](BUILD.md) describe the supplied tools. The [v1.0.1 test results](TITLE-AUDIO.md) cover the rendering and audio changes. In the original workspace, the [v1.0 playtest report](outputs/history/v1.0/Playtest.html) and [recovery notes](outputs/RECOVERY.md) include story spoilers.
