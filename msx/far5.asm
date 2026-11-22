; msx/far5.asm: the fifth far bank (FAR5_BANK: tools/mkrom.py's fifth --far), the engine bank: code that
; runs every tick, mapped at A000h while it runs as msx/far.asm's (room r1, 2026-11-14:
; build/archive/m2/room/r1.md). Its jump table first, in msx/equ.inc's order (mkrom checks it). Its
; callers are the fixed code's stubs (msx/isr.asm bk_tick_w, bk_clear_w, bk_feed_w): they map it and
; map back the bank their caller runs from. Nothing here maps A000h, and nothing here maps the sound's
; bank (3Fh) at 8000h itself (en_sfx's snd_far maps 8000h back before it returns): the MSX Pico+ rule
; (B800h-BFFFh) holds for code anywhere in this bank.
        include "main_labels.inc"
        org FAR_AT
j_bk_tick5:  jp bk_tick_d        ; (et_w0, ED-209's phase 0 in FAR: the motorcycle's box, then b4h's flying drum)
j_bk_clear5: jp bk_clear         ; (bm_load in FAR: the stage's first tick)
j_bk_feed5:  jp x_bk_feed        ; (x_ed_feed in FAR: the motorcycle's job, ed_job 48 on)
j_x5_copy:   jp vm_copy          ; (M6a2) helpers for maps 6-7's cage (msx/cagevdp.asm in FAR21, through fx_far)
j_x5_bksc:   jp bksc_h
j_x5_bpskip: jp x5_bpsk
j_x5_bpout:  jp bp_out
                                ; (ROOM1: the play-field objects' job, msx/fojob.asm, and the ITEM marker and the
                                ; grenade as a target, msx/m1far.asm, went to FAR18 with their entries)
ed_job:    equ ED_PH+6         ; (msx/ed209.asm's EDR+6: the one VDP job, shared with ED-209's, the crates'
                               ; explosion's and the grenades')
        include "gren_ram.inc"  ; (gn_copy's state, msx/gren.asm's)
        include "bikevdp.asm"   ; (the motorcycle's VDP picture, FAR's until room r1: docs/F5_DESIGN.md 6.2)
        include "bike_tab.inc"
        include "tkpics.inc"    ; (F5's b2: the hostage taker's pictures and bank, tools/msxtaker.py via tools/mkrom.py)
GC_CMD:    equ cmd_p            ; (cf2h: gncopy.asm's command and its issue)
GC_ISSUE:  equ vdp_cmd_go
GC_VF:     equ 0               ; (b6v: the motorcycle never runs with the van's two pages)
        include "gncopy.asm"    ; (its own copy of msx/gren.asm's gn_copy: F5_DESIGN's vm_copy)
        include "drumvdp.asm"   ; (b4h: the flying drum, SO-05)
x5_bpsk:                        ; (M6a2) bp_skip with the rectangle's first line in E (fx_far brings the bank in A)
        ld a,e
        jp bp_skip
        include "liftvdp.asm"   ; (F7b: the lifts' pictures, option A; RoboCop on the ground went to FAR10 for the room)
