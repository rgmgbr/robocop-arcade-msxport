; msx/far7.asm: the seventh far bank (FAR7_BANK: tools/mkrom.py's seventh --far; F5's b5, FAR2 and FAR6 being
; full), mapped at A000h while its code runs: map 2's scenery pieces in front of the sprites (msx/pieces.asm).
; Its jump table first, in msx/equ.inc's order (mkrom checks it). Nothing here maps A000h: the uploads it calls
; (rs_upload, en_upload, whose pools map other banks there) go through the fixed code's pc_up, which maps this
; bank back. It maps 8000h (the pieces' blob) and leaves it so: its caller (msx/frame.asm picture) needs nothing
; there. The MSX Pico+ rule (B800h-BFFFh) holds: the bank's code ends far below B800h.
        include "main_labels.inc"
        org FAR_AT
j_pc_mask:   jp x_pc_mask        ; (main's picture) the set being written: its patterns masked by the pieces
j_pc_init:   jp x_pc_init        ; (x_game_init, maps 2-7, through far_go) no set holds masks
        include "pieces.inc"    ; (pc_tab: tools/mkrom.py)
        include "pieces.asm"
        if $ > 0B800h
        error "msx/far7.asm: code at B800h on (the MSX Pico+ rule)"
        endif
