; msx/far14.asm: the fourteenth far bank (FAR14_BANK: tools/mkrom.py's fourteenth --far; F7t1e), mapped at A000h while its
; code runs: map 4's types of its own, the room FAR7, FAR8 and FAR11 no longer have for them (FAR11 full at the MSX
; Pico+ rule's 6,144 bytes; FAR7 and FAR8 hold map 2's pieces and boss). Its jump table first, in msx/equ.inc's order
; (mkrom checks it). Its caller: msx/frame.asm's tick after en_update, on the R800 only (TM1), through fx_far, which puts the
; caller's bank back. Nothing here maps A000h; the code ends below B800h (the MSX Pico+ rule).
        include "main_labels.inc"
        org FAR_AT
j_mg_tick:   jp x_mg_tick       ; map 4's magnets $21 (msx/magnet.asm)
j_mv_step14: jp x_mv_step       ; (F7t1f) their picture's job (msx/magvdp.asm; FAR5's lv_step through mg_step5)
j_mv_tick14: jp x_mv_tick       ;   its want after the presses' (msx/drumvdp.asm bk_tick_d through FAR5's mg_late5)
j_mv_load14: jp x_mv_load       ;   their pictures into page 3 at the map's start (msx/pvload_far.asm x_w2pv19)
j_mv_meet14: jp x_mv_meet       ;   a solid's cell under their picture waits (msx/far10.asm sd_meet)
j_mv_hold14: jp x_mv_hold       ;   (TM1) the R800's picture waits for theirs (msx/frame.asm picture)
ed_job:    equ ED_PH+6         ; (msx/ed209.asm's EDR+6: the one VDP job, msx/far5.asm's)
        include "press_ram.inc" ; (PMB: the magnets' job borrows the presses' band, msx/magvdp.asm MGJ)
        include "gren_ram.inc"  ; (gn_copy's state)
        include "magnet.asm"
        include "magvdp.asm"
        if MG_SLIDE
        include "magfast.asm"  ; (MAG9-S) the moves from precomposed strips
        endif
GC_CMD:    equ cmd_p            ; (gncopy.asm's command and its issue: msx/far5.asm's)
GC_ISSUE:  equ vdp_cmd_go
GC_VF:     equ 0               ; (map 4: never the van's two pages)
GC_WR:     equ 0
        include "gncopy.asm"
        if $ > 0B800h
        error "msx/far14.asm: code at B800h on (the MSX Pico+ rule)"
        endif
