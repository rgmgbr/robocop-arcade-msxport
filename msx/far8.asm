; msx/far8.asm: the eighth far bank (FAR8_BANK: tools/mkrom.py's eighth --far; F5's b6b, FAR7 being full),
; mapped at A000h while its code runs: map 2's boss bank (st_bbank), the van $0C with its crew (msx/van.asm),
; reached from msx/ed209.asm through the fixed code's bb_call. Its jump table first, in msx/equ.inc's order
; (mkrom checks it). The MSX Pico+ rule (B800h-BFFFh) holds: the bank's code ends below B800h.
        include "main_labels.inc"
        org FAR_AT
j_vb_tick:   jp x_vb_tick        ; (msx/ed209.asm through bb_call) the van's tick,
j_vb_feed:   jp x_vb_feed        ;   its picture's job step (A = ex_job)
j_van_wo:    jp x_vb_run         ; (msx/enemies.asm en_step) a passenger's way out of the van (b6b)
        include "gren_ram.inc"  ; (b6v: the grenades' slots, drawn over the van's picture; gn_copy's state)
        include "bike_ram.inc"  ; (b6v: bk_res, the street actor's home held)
        include "van.asm"
        include "van_tab.inc"   ; (tools/msxvan.py, through tools/mkrom.py)
        if $ > 0B800h
        error "msx/far8.asm: code at B800h on (the MSX Pico+ rule)"
        endif
