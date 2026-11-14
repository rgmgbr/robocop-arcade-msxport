; msx/far5.asm: the fifth far bank (FAR5_BANK: tools/mkrom.py's fifth --far), the engine bank: code that
; runs every tick, mapped at A000h while it runs as msx/far.asm's (room r1, 2026-11-14:
; build/archive/m2/room/r1.md). Its jump table first, in msx/equ.inc's order (mkrom checks it). Its
; callers are the fixed code's stubs (msx/isr.asm bk_tick_w, bk_clear_w, bk_feed_w): they map it and
; map back the bank their caller runs from. Nothing here maps A000h, and nothing here maps the sound's
; bank (3Fh) at 8000h itself (en_sfx's snd_far maps 8000h back before it returns): the MSX Pico+ rule
; (B800h-BFFFh) holds for code anywhere in this bank.
        include "main_labels.inc"
        org FAR_AT
j_bk_tick5:  jp bk_tick          ; (et_w0, ED-209's phase 0 in FAR: the motorcycle's box)
j_bk_clear5: jp bk_clear         ; (bm_load in FAR: the stage's first tick)
j_bk_feed5:  jp x_bk_feed        ; (x_ed_feed in FAR: the motorcycle's job, ed_job 48 on)
ed_job:    equ ED_PH+6         ; (msx/ed209.asm's EDR+6: the one VDP job, shared with ED-209's, the crates'
                               ; explosion's and the grenades')
        include "gren_ram.inc"  ; (gn_copy's state, msx/gren.asm's)
        include "bikevdp.asm"   ; (the motorcycle's VDP picture, FAR's until room r1: docs/F5_DESIGN.md 6.2)
        include "bike_tab.inc"
        include "gncopy.asm"    ; (its own copy of msx/gren.asm's gn_copy: F5_DESIGN's vm_copy)
