; msx/far25.asm: the twenty-fifth far bank (FAR25_BANK: tools/mkrom.py's twenty-fifth --far; F8c, 2026-11-23), mapped
; at A000h while its code runs: map 3's boss bank (st_bbank: tools/mkrom.py's stages.inc), the crane (msx/crane.asm),
; reached from msx/ed209.asm through the fixed code's bb_call as map 2's van in FAR8. Its jump table first, in
; msx/equ.inc's order (the boss bank's three entries at FAR8's places). The MSX Pico+ rule (B800h-BFFFh) holds: the
; bank's code ends below B800h.
        include "main_labels.inc"
        org FAR_AT
j_vb_tick:   jp x_vb_tick        ; (msx/ed209.asm through bb_call) the crane's tick,
j_vb_feed:   jp x_vb_feed        ;   its picture's job step (A = ex_job)
j_van_wo:    jp x_ch             ; (msx/enemies.asm en_step's van_wo: VN_WO stays 0 on map 3 since GUN3; F8c5) the
                                 ;   chain's sprites: msx/m1far.asm mk_xy (A 0F0h) and mk_col (A 0F1h, E the set)
        include "gren_ram.inc"  ; (the grenades' slots, drawn over the crane's picture; gn_copy's state)
        include "bike_ram.inc"  ; (bk_res, the street actor's home held)
        include "crane.asm"
        include "crane_tab.inc" ; (tools/msxcrane.py, through tools/mkrom.py)
        if $ > 0B800h
        error "msx/far25.asm: code at B800h on (the MSX Pico+ rule)"
        endif
