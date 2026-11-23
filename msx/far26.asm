; msx/far26.asm: the twenty-sixth far bank (FAR26_BANK: tools/mkrom.py's twenty-sixth --far; F10d, 2026-11-23), mapped
; at A000h while its code runs: map 5's boss bank (docs/ROM_ROOM_PLAN.md 4: boss5), $2D (msx/boss5.asm). Its jump
; table first, at the boss banks' places (msx/far25.asm's order), then its own. Map 5's st_bbank is this bank in lab 83's
; builds only (F10d2: the fight without its picture), 0 in the product until its picture is here (F10d3). The MSX Pico+
; rule (B800h-BFFFh) holds: the bank's code ends below B800h.
        include "main_labels.inc"
        org FAR_AT
j_vb_tick:   jp x_b5_vt          ; (msx/ed209.asm through bb_call) the boss point, the fight, the clear
j_vb_feed:   ret                 ; (F10d3) its picture's job step (A = ex_job)
             nop
             nop
j_van_wo:    ret                 ; (map 2's van's passengers: none here)
             nop
             nop
j_b5_init:   jp x_b5_init        ; $2D spawned: A = its energy, C = its variant
j_b5_tick:   jp x_b5_tick        ; its tick (logic, voice, death script)
        include "boss5.asm"
        if $ > 0B800h
        error "msx/far26.asm: code at B800h on (the MSX Pico+ rule)"
        endif
