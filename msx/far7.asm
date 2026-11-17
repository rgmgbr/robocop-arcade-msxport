; msx/far7.asm: the seventh far bank (FAR7_BANK: tools/mkrom.py's seventh --far; F5's b5, FAR2 and FAR6 being
; full), mapped at A000h while its code runs: map 2's scenery pieces in front of the sprites (msx/pieces.asm).
; Its jump table first, in msx/equ.inc's order (mkrom checks it). Nothing here maps A000h: a row's pattern is
; read from its pool (mapped there) by the fixed code's pc_get, which maps this bank back. It maps 8000h (the
; pieces' blob) and leaves it so: its caller (msx/frame.asm picture) needs nothing there. The MSX Pico+ rule (B800h-BFFFh) holds: the bank's code ends far below B800h.
        include "main_labels.inc"
        org FAR_AT
j_pc_mask:   jp x_pc_mask        ; (main's picture) the set being written: its patterns masked by the pieces
j_pc_init:   jp x_pc_init        ; (x_game_init, maps 2-7, through far_go) no set holds masks
j_bk2_ai:    jp x_bk2            ; (b5b: msx/isr.asm bk_ai_x) the motorcycle's tick in maps 2-7
j_vb_tick:   jp x_vb_tick        ; (F5's b6, map 2's boss bank: msx/ed209.asm through bb_call) its tick,
j_vb_feed:   jp x_vb_feed        ;   its picture's job step (A = ex_job)
        include "pieces.inc"    ; (pc_tab: tools/mkrom.py)
        include "pieces.asm"
        include "bike2.asm"
        include "van.asm"
        include "van_tab.inc"   ; (tools/msxvan.py, through tools/mkrom.py)
        if $ > 0B800h
        error "msx/far7.asm: code at B800h on (the MSX Pico+ rule)"
        endif
