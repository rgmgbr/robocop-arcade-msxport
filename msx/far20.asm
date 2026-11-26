; msx/far20.asm: the twentieth far bank (FAR20_BANK: tools/mkrom.py's twentieth --far; M6a4, 2026-11-23), mapped at
; A000h while its code runs: map 6's boss bank (docs/ROM_ROOM_PLAN.md 4: boss6), its two robots $2A v2 and $2C v2
; (msx/boss6.asm). Its jump table first, at the boss banks' places (msx/far25.asm's order), then its own (msx/equ.inc
; b6_*). Map 6's st_bbank is this bank with M6_ON (M6c2b): msx/ed209.asm's tick calls j_vb_tick (the boss point, the
; fight's frame, the homes and the loader on the V9958, msx/boss6.asm x_b6_vt).
; The MSX Pico+ rule (B800h-BFFFh) holds: the bank's code ends below B800h.
        include "main_labels.inc"
        org FAR_AT
j_vb_tick:   jp x_b6_vt          ; (msx/ed209.asm through bb_call) the boss point, the fight (the clear: M6c4)
j_vb_feed:   jp x_b6_feed        ; (M6c2c) the pictures' job step (A = ex_job)
j_van_wo:    jp x_b6_wo          ; (M6c5) msx/enemies.asm en_step's van path: the street slot's tick goes on (msx/boss6.asm)
j_b6_init:   jp x_b6_init        ; boss6_spawn: both robots
j_b6_tick:   jp x_b6_tick        ; their tick (A = those still there)
j_b6_bar:    jp x_b6_bar         ; boss_pair_bar: A = the energy the ENEMY bar shows
j_b6_rv:     jp x_b6_rv          ; (M6c3) the V9938's flip held for a reveal (msx/scroll.asm camv_rdy_w)
j_b6_sk:     jp x_b6_sk          ; (M6c3c) the split's hook on the V9958 (msx/isr.asm b6_spg, interrupts off)
        include "boss6_cells.inc" ; (tools/msxboss6.py: the cells' and strips' tables)
        include "boss6.asm"
        if $ > 0B800h
        error "msx/far20.asm: code at B800h on (the MSX Pico+ rule)"
        endif
