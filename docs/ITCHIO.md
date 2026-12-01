# ROBOCOP on itch.io: the page, its theme and its settings (release 1.0.1)

**For release 1.0.1 (2026-12-01):** on the page, replace the upload with ROBOCOP_ARCADE_v1.0.1.ROM
(below, "Uploads"), and paste the page's text again: its requirements, TESTED, THE DOWNLOAD and LINKS parts changed.
The theme, the pictures and the settings stay as they were for 1.0.0.

**The devlog post for 1.0.1** (plain text: paste it into itch.io's devlog editor as it is):

```
ROBOCOP 1.0.1: fixes for disk drives and the MegaFlashROM SCC+ SD

Version 1.0.1 fixes two problems players reported with 1.0.0. The game itself is unchanged.

- The game now starts on machines whose disk drive starts before it, such as the Sony HB-F500P or an MSX2
  with a disk interface in a lower slot than the game (a Gradiente Expert with a DDX in slot 1, for one).
  1.0.0 stopped at a black screen there.
- The game now starts on a MegaFlashROM SCC+ SD flashed from its menu. The cartridge's older flash tool
  leaves out the ROM's last 8 KB, and 1.0.0 then said it needed a 2 MB device.

MegaFlashROM SCC+ SD: put the cartridge in a primary slot (not in a slot expander), copy the ROM to its SD
card, choose it in MultiMente and reset. The older 1 MB MegaFlashROM SCC+ cannot hold the game.

Thanks to the players who reported these problems.

Download: ROBOCOP_ARCADE_v1.0.1.ROM (2 MB, Konami SCC MegaROM)
SHA-256: a1276cd4634ccd0d24afa6a3b49801042c415995e9601bb692e089691cb2eae2
Release notes: https://github.com/rgmgbr/robocop-arcade-msxport/releases/tag/v1.0.1

ROBOCOP (c) 1988 Data East Corporation; RoboCop TM & (c) 1987 Orion Pictures Corporation. An unofficial,
free fan port. Problems or removal requests: https://github.com/rgmgbr/robocop-arcade-msxport/issues
```

The itch.io page is built by hand in the author's own itch.io account. This file holds what it needs:
the pictures, the theme for itch.io's "Edit theme" panel, the page's text and a checklist of the
project's settings. Nothing here is uploaded or published by the port's tools.

The workspace's rules for store pages apply (msxports/CLAUDE.md, "Purpose"):
- free of charge: itch.io's "No payments", so no price and no donations;
- the original game, its publisher and its authors are credited, with their names;
- never presented as official, endorsed or affiliated;
- the page says how a rights holder asks for removal (an issue on GitHub), and such a request is
  honoured;
- the minimum hardware is on the page.

## 1. The pictures

`tools/itchart.py` makes them from the release's own pictures (docs/media). Every picture is an HTML page
that headless Google Chrome renders, as tools/rommap.py does: a new empty profile folder for each render,
local files only, each Chrome waited for and gone before the next starts. They go to build/itch (not
committed):

```
~/.venvs/msxports/bin/python tools/itchart.py \
    --cbios "/Applications/openMSX.app/Contents/Resources/share/machines/cbios_main_msx2+.rom" \
    --out build/itch
```

| File (build/itch) | Size | On itch.io | What it shows |
|---|---|---|---|
| cover_a.png | 630 x 500 | Cover image, variant A | The title screen's logo over round 1's duel: RoboCop against ED-209 and its red lasers. "MSX2 / MSX2+ / TURBO R", "UNOFFICIAL FAN PORT OF THE 1988 ARCADE GAME" |
| cover_b.png | 630 x 500 | Cover image, variant B | The title screen's tagline, logo and port credit, the HUD (POWER, TIME, ENEMY), "MSX2 / MSX2+ / TURBO R", "AN UNOFFICIAL FAN PORT", round 1's street at night |
| banner_a.png | 960 x 280 | Theme: banner, variant A | The tagline and the logo beside round 1's duel |
| banner_b.png | 960 x 264 | Theme: banner, variant B | The logo and the HUD between the two sides of round 1's street at night |
| background.png | 1920 x 640 | Theme: background image | Round 1's street at night on both sides of the page's column, fading into the background colour |
| screenshot_01_title.png, screenshot_02_round1_ed209.png, screenshot_03_round4_magnets.png, screenshot_04_round8_robots.png, screenshot_05_round9_last_fight.png | 768 x 636 each | Screenshots (the gallery), in this order | docs/media's five at 3x, square pixels |
| theme_preview.png | 1920 x 1200 | not uploaded | The page in the theme, roughly (stand-in fonts) |
| contact_sheet.png | 1340 x 2190 | not uploaded | All of the above on one sheet, with the theme's colours |

A sixth screenshot is optional: docs/media/rom_map_v1.0.0.png (the ROM's map, 1400 x 1400).

How they are made:
- docs/media's screenshots are 512 x 424, every MSX pixel 2 x 2. The tool takes them back to the MSX's
  256 x 212 and scales them by whole numbers only (2x, 3x). Each gallery picture is checked pixel for
  pixel against a plain 3x enlargement of the MSX picture.
- The logo with its T.M., the tagline ("THE FUTURE OF LAW ENFORCEMENT") and the port's credit lines are
  crops of the port's title screen, unchanged, on black. No other logo and no box art: nothing that looks
  like a Data East or Orion product. The covers and the banners say "unofficial fan port".
- "At night": round 1's street mapped onto the logo's blues (MSX palette values), its yellow lights kept,
  with scanlines (one row in three darker at 3x).
- The captions use C-BIOS's MSX font (read from the C-BIOS main ROM installed with openMSX), 6 pixels a
  character as in the MSX's text mode.

## 2. The theme

itch.io's "Edit theme" panel, on the project's page. Every colour is one of the port's own (MSX palette
values from docs/media).

| Panel | Field | Value | From |
|---|---|---|---|
| Background | Colour (BG) | `#002448` | The ROBOCOP logo's dark-blue shading: the night |
| Background | Image | background.png | Round 1's street at night |
| Background | Repeat | Don't repeat | The picture is 1920 wide; the colour carries on below and beside it |
| Background | Position | Center | The street shows on both sides of the column |
| Banner | Image | banner_a.png (or banner_b.png) | It takes the place of the page's title |
| Colours | BG2 (the page's column) | `#000000`, opacity 100 % if the panel shows one | The MSX screen |
| Colours | Text | `#dadada` | The title screen's text |
| Colours | Link | `#0091ff` | The HUD's POWER bar |
| Colours | Button | `#da0000` | ED-209's laser on round 1 (itch.io picks the button's text colour) |
| Colours | Border, if the panel shows one | `#002448` | The logo's dark blue |
| Fonts | Header font | Press Start 2P (VT323 if the list lacks it) | A pixel font for the headings |
| Fonts | Body font | Lato | itch.io's default, a readable sans-serif |
| Fonts | Sizes | itch.io's defaults | The description's headings are short, for the pixel font |

- The HUD's magenta (`#ff006d`, the ENEMY bar) is in the pictures (cover B, banner B, every gameplay
  screenshot); the panel has no field it fits.
- Contrast on the black column: text 15.0 : 1, links 6.5 : 1; white on the red button 5.3 : 1.
- On a screen narrower than the column the background picture does not show; the page stays black,
  grey and blue.

## 3. The page's text

**Title:** ROBOCOP (Data East, 1988 arcade) for the MSX2, MSX2+ and turbo R

**Short description or tagline:** The 1988 Data East arcade game, all nine rounds, on the MSX2, MSX2+
and turbo R: an unofficial fan port.

**Description:** the HTML below. Paste it into the description editor's HTML (source) view if it offers
one; otherwise paste the text and make the headings (Heading 2) and the lists with the editor's buttons.
The headings are short and in capitals, for Press Start 2P.

```html
<p><strong>The whole arcade game on one 2 MiB Konami SCC MegaROM:</strong> the arcade's nine rounds in its order (seven maps and the shooting bonus round twice), the ending with the arcade's credits, and BEST PLAYERS with the name entry. Three lives a game and no coins; the difficulty is Normal, the arcade's factory setting.</p>
<p>An unofficial, non-commercial fan port of Data East's 1988 arcade game ROBOCOP to the MSX2, MSX2+ and MSX turbo R, by Rodrigo G. M. Garcia. Free of charge: no sales, paid tiers or donations. The port is not affiliated with or endorsed by the rights holders. It keeps the arcade's logic and graphics as far as the MSX allows; the differences are listed below.</p>

<h2>THE MACHINES</h2>
<ul>
<li><strong>MSX2 (V9938):</strong> the baseline. The effects are synthesized on the SCC and the PSG from the arcade's sounds. Where the machine is slow, a picture shows up to 4 game steps (round 1 up to 3).</li>
<li><strong>MSX2+ (V9958):</strong> the V9958's scroll registers; otherwise as the MSX2.</li>
<li><strong>The Z80 turbo (5.37 MHz):</strong> on the Panasonic FS-A1WX, FS-A1WSX and FS-A1FX (MSX2+) and on the OCM-PLD machines with KdL's firmware (1chipMSX, Zemmix Neo, SX-2, SM-X), while you play; the title, the bonus rounds and the ending run at the standard 3.58 MHz. To play without the turbo, hold N while you switch on or reset the machine, until the title appears.</li>
<li><strong>MSX turbo R:</strong> the R800, about the arcade's pace on most rounds. The arcade's samples for every effect; RoboCop and the enemies pass behind round 5's stair flights, the ceiling lasers are animated and round 4's magnets move on their chains, as in the arcade.</li>
</ul>
<p>On the MSX2 and the MSX2+ the game runs slower than the arcade: about half its pace on the busiest rounds. The sound: the arcade's tunes on the SCC and the PSG; its voices, the shutter, the attract's sounds and the jingle are the arcade's samples.</p>

<h2>REQUIREMENTS</h2>
<ul>
<li>An <strong>MSX2 with 128 KiB of VRAM</strong> (V9938), an <strong>MSX2+</strong> (V9958) or an <strong>MSX turbo R</strong>.</li>
<li>A device that runs a <strong>Konami SCC MegaROM</strong> (the Konami5 mapper) of <strong>2 MiB</strong>; its SCC plays the music and the effects with the PSG. On a device that holds less, the game says so at power-on and stops. No original cartridge is that large: a flash or multi-ROM cartridge with the Konami SCC mapper and 2 MiB, an FPGA MSX that offers it, or an emulator (openMSX: -romtype KonamiSCC).</li>
<li><strong>MSX Pico+:</strong> the mapper is "ROM_KON5" (Konami SCC). The ROM carries that tag at 4010h, so the Pico+'s firmware picks the mapper by itself.</li>
<li><strong>MegaFlashROM SCC+ SD</strong> (Manuel Pazos): in a primary slot, not in a slot expander. Copy the ROM to its SD card and flash it from its menu (MultiMente: 2, then RETURN on the file), or at the DOS prompt with OPFXSD (<code>OPFXSD ROBOCOP.ROM</code>; the mapper is Konami SCC, <code>/K5</code> forces it), then reset. The older MegaFlashROM SCC+ (1 MiB) and MegaFlashROM SCC (512 KiB) cannot hold the game.</li>
<li>A disk drive or a disk interface may sit in any other slot, a lower one included (since 1.0.1).</li>
</ul>

<h2>CONTROLS</h2>
<ul>
<li>Joystick in port 1: the stick walks, crouches (down) and aims (up: straight up; up with a side: diagonally up); button A attacks (RoboCop punches or shoots, as with the arcade's attack button); button B jumps. An attack held repeats, as in the arcade.</li>
<li>Keyboard: the cursor keys as the stick, SPACE attacks, M jumps.</li>
<li>No coins: attack or jump starts a game. The bonus rounds are played with the same stick and buttons.</li>
<li>BEST PLAYERS' entry: left and right choose a character; attack or jump enters it.</li>
<li>On the machines with a Z80 turbo: N held at power-on (or at a reset) plays without it.</li>
</ul>

<h2>DIFFERENCES</h2>
<ul>
<li>No coins: three lives a game (the arcade has one, and continues with coins).</li>
<li>The screen shows 200 of the arcade's 240 lines; every kind of ED-209 is drawn at 80 % of the arcade's size.</li>
<li>On the MSX2 and the MSX2+: a slower pace (the TIME counts game time, so it runs slower than a clock), no magnets on round 4, RoboCop and the enemies in front of round 5's stair flights, a lit ceiling laser keeps one picture, and the effects synthesized from the arcade's sounds.</li>
<li>Round 7's troopers and the dome robots come one at a time. On rounds 7, 8 and 9 the red ball or a dome robot's bomb is not drawn in the pictures where a big enemy high up needs the same sprite shapes.</li>
<li>Round 8's two big robots stand still in the picture while RoboCop rides lift 2 away from the fight; the lift cages trail the scrolling picture by a few lines (16 at most).</li>
</ul>
<p>The full list is in the README ("Differences from the arcade"), and the known issues are in the release notes.</p>

<h2>TESTED</h2>
<ul>
<li>In emulation: openMSX 22.0, on freshly powered machines: the Gradiente Expert 2.0 (MSX2, V9938), the Sony HB-F1XDJ (MSX2+), the Panasonic FS-A1FX (MSX2+, with its Z80 turbo), the Panasonic FS-A1GT (turbo R), and C-BIOS 0.31's MSX2 and MSX2+ machines. The arcade's reference for every comparison: MAME 0.289 (driver dataeast/dec0.cpp, set robocop, "Robocop (World, revision 4)"). Since 1.0.1, also machines whose disk drive starts before the game: the Sony HB-F500P (the ROM in slot 1 and in slot 2), the Gradiente Expert 2.0 with a DDX 3.0 disk interface in slot 1 and the ROM in slot 2 (and the reverse), and the Expert with a slot expander holding both; and a MegaFlashROM SCC+ SD (openMSX's emulation, with its firmware) flashed by its own OPFXSD 1.18.</li>
<li>On real hardware, by the author: an SX-2 (an FPGA MSX2+ with KdL's OCM-PLD firmware) with the MSX Pico+ cartridge in slot 1, the PicoVerse 2350 cartridge, and an MSX2 Hotbit (V9938).</li>
</ul>

<h2>THE DOWNLOAD</h2>
<p>ROBOCOP_ARCADE_v1.0.1.ROM: 2,097,152 bytes (2 MiB), a Konami SCC MegaROM image.<br>SHA-256: a1276cd4634ccd0d24afa6a3b49801042c415995e9601bb692e089691cb2eae2</p>
<p>New in 1.0.1: the game starts on machines whose disk drive starts before it (the Sony HB-F500P, or a disk interface in a lower slot than the game), where 1.0.0 stopped at a black screen; and on a MegaFlashROM SCC+ SD flashed from its menu, whose older flash tool leaves out the ROM's last 8 KiB (1.0.0 then said it needed a 2 MB device).</p>

<h2>CREDITS</h2>
<ul>
<li>ROBOCOP: &copy; 1988 Data East Corporation, licensed from Ocean Software Ltd. RoboCop: TM &amp; &copy; 1987 Orion Pictures Corporation, as the arcade's title screen states; the port shows that title screen with its credits.</li>
<li>The arcade's own credits are kept in the ending, as the arcade shows them.</li>
<li>MSX port: Rodrigo G. M. Garcia, as the port's title screen and its ending name him.</li>
</ul>

<h2>LICENSE AND LEGAL</h2>
<ul>
<li>The port's own source code, tools and documentation are released under the MIT License, copyright 2026 Rodrigo G. M. Garcia (the LICENSE file in the GitHub repository).</li>
<li>ROBOCOP is a 1988 arcade game, &copy; Data East Corporation, licensed from Ocean Software Ltd.; RoboCop is TM &amp; &copy; 1987 Orion Pictures Corporation. The original game's code, graphics, music, sounds and texts belong to their respective rights holders, and RoboCop is a trademark of its owners. This is an unofficial, non-commercial fan port, not affiliated with or endorsed by them.</li>
<li>The GitHub repository holds none of the original game's files: its tools read the data from your own copy of the arcade ROM set at build time. The released ROM and the screenshots contain material converted from the original game; they are distributed free of charge, for non-commercial use only. The port has no sales, paid tiers or donations.</li>
</ul>

<h2>REMOVAL</h2>
<p>Rights holders who want something removed can open an issue at <a href="https://github.com/rgmgbr/robocop-arcade-msxport/issues">github.com/rgmgbr/robocop-arcade-msxport/issues</a>: it will be taken down. Problems and questions go there too.</p>

<h2>LINKS</h2>
<ul>
<li>The source code and the documentation: <a href="https://github.com/rgmgbr/robocop-arcade-msxport">github.com/rgmgbr/robocop-arcade-msxport</a></li>
<li>Release 1.0.1, its notes and the ROM: <a href="https://github.com/rgmgbr/robocop-arcade-msxport/releases/tag/v1.0.1">github.com/rgmgbr/robocop-arcade-msxport/releases/tag/v1.0.1</a></li>
</ul>
```

## 4. The settings checklist

The project's edit page ("Edit game"), field by field.

| Field | Value |
|---|---|
| Title | ROBOCOP (Data East, 1988 arcade) for the MSX2, MSX2+ and turbo R |
| Project URL | robocop-arcade-msxport (as the GitHub repository) |
| Short description or tagline | The 1988 Data East arcade game, all nine rounds, on the MSX2, MSX2+ and turbo R: an unofficial fan port. |
| Classification | Games |
| Kind of project | Downloadable (only files to download) |
| Release status | Released |
| Pricing | No payments (no price, no donations) |
| Uploads | ROBOCOP_ARCADE_v1.0.1.ROM only (it replaces 1.0.0's): build/msx's copy or the GitHub release's, 2,097,152 bytes, SHA-256 a1276cd4634ccd0d24afa6a3b49801042c415995e9601bb692e089691cb2eae2 (check it on the copy you upload). Not the test ROMs beside it in build/msx: the release ships the game's ROM only |
| The upload's platforms | None ticked: a ROM image for MSX machines and emulators, not an executable |
| The upload's display name | ROBOCOP_ARCADE_v1.0.1.ROM (MSX2/MSX2+/turbo R, 2 MiB Konami SCC MegaROM) |
| The upload's note | The SHA-256 above, if the upload offers a note; the description's THE DOWNLOAD section carries it in any case |
| Description | Section 3's HTML |
| Genre | Action |
| Tags | msx, msx2, msx2plus, turbo-r, retro, arcade-port, 8-bit, homebrew (8 of itch.io's 10; "fangame" and "side-scroller" would fit the last two) |
| AI generation disclosure | See below |
| Inputs, if asked | Keyboard, Joystick |
| Languages, if asked | English |
| Cover image | cover_a.png or cover_b.png |
| Screenshots | The five screenshot_*.png in order (the ROM's map optional) |
| Trailer | None |
| Community | Comments |
| Visibility | Draft first; public once the page looks right in the theme |

**AI generation disclosure.** The facts, for an honest answer:
- The port's code, tools and documentation were written and tested with Claude Code (Anthropic's AI
  coding assistant), working with the author, who tested the game on real hardware. This page's text
  and its pictures were prepared the same way; the pictures are compositions of the port's own
  screenshots by tools/itchart.py, with no image generator.
- The game's graphics, music, voices and texts are the arcade's, converted by the port's tools; the
  synthesized effects are computed from the arcade's sounds by those tools.
- So, if the form asks by kind: code and text, yes; graphics and sound, not generated by AI (converted
  from the arcade).
