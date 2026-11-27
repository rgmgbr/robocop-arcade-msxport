; msx/far22.asm: the twenty-second far bank (FAR22_BANK: tools/mkrom.py's twenty-second --far; F12b0, 2026-11-23),
; mapped at A000h while its code runs: map 7's (docs/ROM_ROOM_PLAN.md 4: ty_m7, $25 and the rescue). Here $25, ED-209
; with a missile pod, and its homing missile $26 (msx/ed25.asm). Its jump table first, at the boss banks' places
; (msx/far8.asm's order: map 7's boss bank once F12a sets its st_bbank), then its own. Nothing here maps A000h; its
; code ends below B800h (the MSX Pico+ rule: sfx may map the SCC's bank 3Fh at 9000h).
        include "main_labels.inc"
        org FAR_AT
        if M7_ON                ; (F12b1) map 7's boss bank (tools/mkrom.py boss_bank): its boss point first
j_vb_tick:   jp x_e25_vt         ; (msx/ed209.asm through bb_call) the boss point, then $25's and the missiles' tick
        endif
        if 1-M7_ON              ; (the product: no map 7, F12b0's bytes)
j_vb_tick:   jp x_e25_tick       ; (msx/ed209.asm through bb_call) $25's and the missiles' tick
        endif
        if M7_ON
j_vb_feed:   jp x_e7_feed        ; (F12b2) its picture's job step (msx/ed25pic.asm)
        endif
        if 1-M7_ON
j_vb_feed:   ret                 ; (F12b: its picture's job step, ED-209's cells)
             nop
             nop
        endif
        if M7_ON
j_van_wo:    jp x_e7_wo          ; (F12b4) the missiles' sprites: mk_xy's (A 0F0h) and mk_col's (A 0F1h) hooks (msx/ed25.asm)
        endif
        if 1-M7_ON
j_van_wo:    ret                 ; (map 2's van's passengers: none here)
             nop
             nop
        endif
j_e25_init:  jp x_e25_init       ; (F12b: from $27's action 2) $25 spawned, A = its energy
        include "ed25.asm"
        if M7_ON
        include "ed25pic.asm"   ; (F12b2) its picture: the page-flip job from ED7's cells
        include "kid27.asm"     ; (F12c2) $27's and $28's logic
        endif
        if $ > 0B800h
        error "msx/far22.asm: code at B800h on (the MSX Pico+ rule)"
        endif
