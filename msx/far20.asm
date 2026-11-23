; msx/far20.asm: the twentieth far bank (FAR20_BANK: tools/mkrom.py's twentieth --far; M6a4, 2026-11-23), mapped at
; A000h while its code runs: map 6's boss bank (docs/ROM_ROOM_PLAN.md 4: boss6), its two robots $2A v2 and $2C v2
; (msx/boss6.asm). Its jump table first, at the boss banks' places (msx/far25.asm's order), then its own (msx/equ.inc
; b6_*). Map 6's st_bbank stays 0 until M6c (the boss point, the pictures, the hits): nothing calls this bank yet.
; The MSX Pico+ rule (B800h-BFFFh) holds: the bank's code ends below B800h.
        include "main_labels.inc"
        org FAR_AT
j_vb_tick:   ret                 ; (M6c: msx/ed209.asm through bb_call) the boss point, the fight, the clear
             nop
             nop
j_vb_feed:   ret                 ; (M6c) the pictures' job step (A = ex_job)
             nop
             nop
j_van_wo:    ret                 ; (map 2's van's passengers: none here)
             nop
             nop
j_b6_init:   jp x_b6_init        ; boss6_spawn: both robots
j_b6_tick:   jp x_b6_tick        ; their tick (A = those still there)
j_b6_bar:    jp x_b6_bar         ; boss_pair_bar: A = the energy the ENEMY bar shows
        include "boss6.asm"
        include "boss6_tab.inc" ; (tools/msxboss6.py: b6_t2c, b6_t2a, the load-time colour tables for M6c's pictures)
        if $ > 0B800h
        error "msx/far20.asm: code at B800h on (the MSX Pico+ rule)"
        endif
