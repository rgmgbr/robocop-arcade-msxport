; msx/far11.asm: the eleventh far bank (FAR11_BANK: tools/mkrom.py's eleventh --far; F7f), mapped at A000h while its
; code runs: map 4's boss bank (st_bbank: tools/mkrom.py's stages.inc), its boss set (msx/boss4.asm), reached from
; msx/ed209.asm through the fixed code's bb_call as map 2's van in FAR8 (RoboCop's state 3: msx/st3.asm, FAR10). Its
; jump table first, in msx/equ.inc's order (mkrom checks it); the boss bank's three entries at FAR8's places. The MSX
; Pico+ rule (B800h-BFFFh) holds: the bank's code ends below B800h.
        include "main_labels.inc"
        org FAR_AT
j_vb_tick:   jp x_b4_tick        ; (msx/ed209.asm through bb_call) the boss set's tick,
j_vb_feed:   jp x_b4_feed        ;   its picture's job step (A = ex_job)
j_van_wo:    ld a,FAR12_BANK     ; (map 2's van's VN_WO; here map 4's arrest sets it, F7h6) $29's own tick in FAR12,
             ld hl,ar_29         ;   FAR back after it (msx/isr.asm bb_call): msx/far12.asm x_ar_29
             jp kb_map
        include "gren_ram.inc"  ; (the grenades' slots, drawn over the boss's picture)
        include "bike_ram.inc"  ; (bk_res, the street actor's home held; the movers' types)
        include "boss4.asm"     ; (its pieces' table b4_tab: FAR10's, msx/equ.inc B4TAB_AT)
        if $ > 0B800h
        error "msx/far11.asm: code at B800h on (the MSX Pico+ rule)"
        endif
