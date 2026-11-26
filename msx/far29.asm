; msx/far29.asm: the twenty-ninth far bank (FAR29_BANK: tools/mkrom.py's twenty-ninth --far; M6c3c, 2026-11-26), mapped
; at A000h while its code runs: map 6's two robots' logic (msx/boss6l.asm), moved out of FAR20 so that map 6's boss bank
; has room for M6c4. M6_ON 1 builds only (the Makefile adds the bank then). Reached from FAR20 through msx/isr.asm fx_far
; (msx/boss6.asm x_b6_init, x_b6_tick, x_b6_bar). Nothing here maps A000h nor reads B800h-BFFFh (the MSX Pico+ rule).
        include "main_labels.inc"
        org FAR_AT
j29_init:    jp x_b6_init        ; boss6_spawn: both robots
j29_tick:    jp x_b6_tick        ; their tick (A = those still there)
j29_bar:     jp x_b6_bar         ; boss_pair_bar: A = the energy the ENEMY bar shows
        include "boss6_eq.inc"
        include "boss6l.asm"
        if $ > 0B800h
        error "msx/far29.asm: code at B800h on (the MSX Pico+ rule)"
        endif
