; msx/far28.asm: the twenty-eighth far bank (FAR28_BANK: tools/mkrom.py's twenty-eighth --far; M6b3b, 2026-11-25),
; mapped at A000h while its code runs: the fixed fighters (the wall turret $1F and the floor spike $17 of maps 5-7) and
; every map's fighter tables, out of FAR23, whose room map 6's 40 fighters (1,321 B of tables) overran (M6b3). M6_ON 1
; builds only: the Makefile adds this bank then, and M6_ON 0 builds keep msx/fighters.inc in FAR23, main's byte for byte.
; Reached through msx/isr.asm fx_far from msx/sdinit_far.asm, msx/solids.asm and msx/scroll.asm (FAR23's entries,
; same offsets: msx/equ.inc ff_init23-ff_job23 with FAR28_BANK). Its code is msx/fighters.inc and msx/pjfire.inc
; unchanged (the turrets' shots: pj_fire, a copy of FAR23's). Nothing here maps A000h nor reads B800h-BFFFh (the MSX
; Pico+ rule).
        include "main_labels.inc"
        org FAR_AT
j_ff_init28: jp x_ff_init       ; (msx/sdinit_far.asm x_sd_init's end) the map's fighters
j_ff_tick28: jp x_ff_tick       ; (msx/solids.asm x_sd_tick) their tick and their pictures' requests
j_pj_fire28: jp x_pj_fire       ; (FAR23's offset kept; FAR23's own pj_fire23 serves the other callers)
j_ff_hook28: jp x_ff_hook       ; (msx/scroll.asm sdh_ff, through fx_far) C = 40h + a fighter, DE -> its cell's words
j_ff_job28:  jp x_ff_job        ; (msx/solids.asm sdf_go, through fx_far) the fighters' solid's job

        include "fighters.inc"

        include "pjfire.inc"

        include "flames.inc"    ; (the flames' ages: pj_fire's flame, x_ff_tick)

        if RBV
        include "rjcmeet.inc"   ; (the dome robots' region: x_ff_job's dry pass, msx/rbjob.inc's)
        endif

        if $ > 0B800h
        error "msx/far28.asm: code at B800h on (the MSX Pico+ rule)"
        endif
