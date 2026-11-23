; msx/far26.asm: the twenty-sixth far bank (FAR26_BANK: tools/mkrom.py's twenty-sixth --far; F10d, 2026-11-23), mapped
; at A000h while its code runs: map 5's boss bank (docs/ROM_ROOM_PLAN.md 4: boss5), $2D (msx/boss5.asm). Its jump
; table first, at the boss banks' places (msx/far25.asm's order), then its own. Map 5's st_bbank stays 0 until its
; picture, the boss point and the hits are here (F10d2): until then nothing reaches this bank in play. The MSX Pico+
; rule (B800h-BFFFh) holds: the bank's code ends below B800h.
        include "main_labels.inc"
        org FAR_AT
j_vb_tick:   ret                 ; (F10d2: msx/ed209.asm through bb_call) the boss point, the set-up, the fight
             nop
             nop
j_vb_feed:   ret                 ; (F10d2) its picture's job step (A = ex_job)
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
