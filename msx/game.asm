; ROBOCOP (Data East, 1988) on the MSX2, MSX2+ and turbo R: the game (docs/PORT_PLAN.md).
; M2: RoboCop walks, crouches, jumps, punches and draws his gun in stage 1, the camera following him
; as the arcade's does.
;
; Frame: the game logic runs every second VBL (30 Hz at 60 Hz, 25 Hz at 50 Hz; the arcade's runs at
; 28.72 Hz). A tick moves the camera by the step the last tick decided, runs RoboCop and the enemies,
; writes the sprites into the sprite tables' back buffer, updates the HUD and leaves the display
; registers in nx_*: the VBL sets them all at once, scroll and sprite tables together. Between ticks
; the main loop feeds the VDP (one tile command at a time, never waiting on it). The interrupts are
; ours, IM 2 (isr_rom, run from RAM): the line interrupt splits the screen for the HUD's strip under
; the play field (display lines 200-211), the VBL puts the play field's registers back.
;
; Play field (M1's engines):
; - V9958 (MSX2+, turbo R): a 512-pixel ring on pages 0+1 (R#25 SP2 + MSK); R#26/R#27 show the
;   camera. The columns from cx-1 to cx+17 (cx = camera / 16) are kept drawn from the tile cache.
; - V9938 (MSX2): two display pages. The shown one holds the world from its base B (a multiple of
;   16) and R#18 shifts it by B - X (-7..+8 px); the other is built with base B +- 16 (one HMMM of
;   the shown page shifted by 16 px, then the new column). Past [B - 8, B + 7] the display flips to
;   it; if the build is not done the camera waits at the edge.
; - The tile cache is VRAM lines 512-767 (slot s at x = 16 (s mod 16), y = 512 + 16 (s/16)), its tiles
;   loaded from the ROM as the scroll wants them (tiles.asm; engine 2).
;
; Sprites (sprite mode 2): two sets of tables, swapped by the VBL (R#5, R#6):
;   set 0: patterns 1F000h, colours 1F800h, attributes 1FA00h; set 1: 1E000h, 1E800h, 1EA00h.
; A test build's tag takes attributes 0-3 and pattern slots 60-63 in both; the enemy follows (SPR0),
; then RoboCop, the enemies' bullets and his shots (behind him, as the arcade draws them; a shot or
; bullet takes a row only while it is on the plane). RoboCop's composition (tools/msxsprites.py) in
; OR pairs, his patterns and colours uploaded when it changes, his attributes every tick. Pattern
; slots: RoboCop 0-19, the enemy 20-38, the bullets 39-47, the shots 55-59, the tag 60-63.
;
; RoboCop's logic is ported from the 68000 (docs/ARCADE_ANALYSIS.md, "RoboCop"; names from
; analysis/main_68k.sym). Positions are the arcade's world pixels in 16.8 fixed point; the map's
; column 0 is world x 256, the page's line 0 world y 256.
;
; Konami SCC MegaROM: banks 0-1 hold this code at 4000h; data banks are mapped at 8000h/A000h.
;
; Modules (one assembly, included in this order; robocop2's layout): equ.inc and ram.inc (the
; constants and the RAM map), then this file's start-up and main loop, frame.asm (the tick),
; isr.asm (the interrupts and the HUD's split), turbor.asm (the turbo R's R800), vdp.asm, tiles.asm (the tile cache), scroll.asm (the play field and the camera),
; input.asm, robocop.asm, shots.asm, robosprites.asm (his frames and sprites), budget.asm (the
; enemies' sprites and the sprite budget), enemies.asm (the spawn list, the slots, the thugs and
; gunmen), obj01.asm (type $01, the thugs who stop and shoot; the ground), bullets.asm, sprinit.asm (the sprite tables, a test build's tag), hud.asm, props.asm
; (the stage's props drawn into the play field: stage 1's police car's light); the data
; tools/mkrom.py writes (pal.inc, tag.inc, anim.inc, ground.inc) at the end; the spawn list is the blob SPN.
        include "rom.inc"
        include "equ.inc"
        include "ram.inc"

        org 04000h
        db "AB"
        dw init
        ds 12, 0
        db "ROM_KON5"               ; (4010h: the mapper's tag, Konami SCC: the MSX Pico+ firmware
                                    ;  starts the ROM with it as a sure detection, as in robocop2)

init:
        di
        ld sp,0F380h
        call page2_rom
        call cpu_detect         ; (a turbo R: this code into its RAM, the game on the R800)
        ld a,(cpu_r8)
restart:                        ; (A = cpu_r8 + 2 x the front's mode: 0 the attract, 1 the start at
        di                      ; once; interrupts off, IM 1, no line interrupt: the game's end,
                                ; msx/far2.asm, comes back here for the title) the game's RAM
        ld sp,0F380h            ; (C000h-F37Fh) zeroed: a real machine powers on with anything there
        ld hl,0C000h            ; (the Hotbit's HUD showed STAGE CLEAR from a stray ED_PH, hud_init
        ld de,0C001h            ; running before its clear; on C-BIOS test43's pump ran a stray
        ld bc,0F37Fh-0C000h     ; motorcycle job): no state is ever read unset
        ld (hl),0
        ldir
        ld b,a
        and 1
        ld (cpu_r8),a
        ld a,b
        rrca
        and 07Fh
        ld (front_mode),a
        call vdp_detect
        ld a,FAR3_BANK          ; the attract, the title and the start (msx/far3.asm: it returns with
        call mapa               ; the display off, IM 1; the set-up below makes the screen the game's)
        call front
        ld a,FAR2_BANK          ; (the screen's set-up: msx/scrinit_far.asm)
        call mapa
        call scr_init
        call tc_init            ; (the tile cache: tiles come in as the scroll wants them)
        call map_load
        ld a,RAM2_BANK          ; the code run from RAM (msx/ram2.asm)
        call map8
        ld hl,08000h
        ld de,RAM2_AT
        ld bc,RAM2_END-RAM2_AT
        ldir
        call cr_init
        ld a,FAR2_BANK          ; (the sprite tables: msx/sprinit_far.asm)
        call mapa
        call spr_init
        ld hl,cmd_tile0
        ld de,cmd_t
        ld bc,15
        ldir
        ld hl,0
        ld (cam_x),hl
        xor a
        ld (show_pending),a
        ld (flip_wait),a
        ld (cam_rem),a
        ld (cam_step),a
        ld (pal_pending),a
        ld a,GRADE0             ; the palette screen_init wrote
        ld (grade),a
        ld a,CJ_END
        ld (cj_row),a
        call robo_init
        ld a,(is9958)
        or a
        jr z,init38
        call v58_start
        jr init_go
init38:
        call v38_start
init_go:
        call hud_init
        call an_init
        call fo_init            ; (the play-field objects: their atlas into VRAM)
        ld hl,ED_PH             ; (ED-209 not yet, nor the crates' explosion: msx/ed209.asm, msx/boom.asm;
        ld de,ED_PH+1           ; their bytes, ERAM_END to RAM2_AT, held power-on RAM's FFh)
        ld bc,RAM2_AT-ERAM_END-1
        ld (hl),0
        ldir
        ld a,SND_BANK           ; the sound: the chips silent (msx/sound.asm), stage 1's tune ($33)
        call map8
        call snd_init
        ld a,SPR_BANK           ; (the SCC off again: with 3Fh at 9000h the MSX Pico+ answers B800h-BFFFh
        call map8               ; with the SCC's registers, and the far bank's code runs up to BDFFh;
        ld a,FAR2_BANK          ; test41 did not start on the SX-2; the tune: msx/far2.asm st_open)
        call mapa               ; the picture into page 1, page 0 black with PLAYER 1 READY? (the
        call st_prep            ; display still off: the split turns it on, msx/isrfar.asm)
        call isr_install
        ld a,(cpu_r8)           ; (the R800's split routine, isr8_rom, has no display-off band to end:
        or a                    ; the display on here; up to test64 the turbo R's game ran unseen, the
        ld bc,06201h            ; screen black after the intro)
        call nz,wrreg
        ld a,FAR2_BANK          ; READY?'s time, the shutter's opening, the tune (msx/far2.asm)
        call mapa
        call st_open
        ld a,(vbl_count)
        ld (last_tick),a
main:
        call wait_tick
        call tick
        ld a,(flow)             ; the stage's end or the game's (msx/far2.asm: back to restart)
        or a
        jr z,main
        ld a,FAR2_BANK
        call mapa
        jp flow_go

        include "frame.asm"
        include "isr.asm"
        include "turbor.asm"
        include "vdp.asm"
        include "tiles.asm"
        include "scroll.asm"
        include "input.asm"
        include "robocop.asm"
        include "shots.asm"
        include "robosprites.asm"
        include "budget.asm"
        include "enemies.asm"
        include "obj01.asm"
        include "field.asm"
        include "bullets.asm"
        include "sprinit.asm"
        include "hud.asm"
        include "props.asm"

        include "pal.inc"
        if TAGSPR
        include "tag.inc"
        endif
        include "anim.inc"
        include "ground.inc"
        include "field_tab.inc"
