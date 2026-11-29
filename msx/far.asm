; msx/far.asm: code run from a ROM bank (FAR_BANK, tools/mkrom.py --far) mapped at A000h-BFFFh while
; it runs: the room the fixed code banks and RAM2/RAM3 no longer have. tools/mkrom.py assembles it
; after msx/game.asm with that build's labels (main_labels.inc). Its callers map it (ld a,FAR_BANK /
; ld (BANK_A000),a) and call its jump table below, in the order msx/equ.inc names its entry points
; (mkrom checks: j_NAME at NAME). Nothing keeps data mapped at A000h across the enemies' tick (its
; users map it right before they read: pool_src, pool_src_e), and the interrupt routine runs from RAM;
; the code here must not call those that map A000h (pool_src, pool_src_e, map_load, fo_init) nor return
; through them. (sp_rec maps the spawn list at 8000h since F5a's a6.)
        include "main_labels.inc"
        org FAR_AT
j_ed_tick:   jp x_ed_tick
j_ed_feed:   jp x_ed_feed
j_ed_idle:   jp x_ed_idle
j_sw_plan:   jp x_sw_plan       ; (cf4b: the second sprite table, msx/swfar.asm)
j_en_passf:  jp en_pass        ; (cf4c: the attribute table's writers, FAR's since cf4c)
j_sw_prepf:  jp x_sw_prep
j_sw_nextf:  jp x_sw_next
j_satf:      jp x_sat
j_bm_tickf:  jp bm_tick        ; (F7t3g, msx/far16.asm x_edt16)
        if j_bm_tickf-bm_tickf
        error "msx/far.asm: j_bm_tickf is not msx/equ.inc's bm_tickf"
        endif
        include "bike_ram.inc"  ; (the motorcycle's state: msx/gren.asm reads BK_ANY; its code is FAR5's)
        include "ed209.asm"
        include "boom.asm"
        include "gren.asm"
GC_CMD:    equ cmd_p            ; (cf2h: gncopy.asm's command and its issue)
GC_ISSUE:  equ vdp_cmd_go
GC_VF:     equ 1               ; (b6v: its copies onto both of map 2's van's pages)
GC_WR:     equ 0               ; (FIX43: gcw left out, the bank full: its grenades never met map 7's right edge)
        include "gncopy.asm"
        include "swfar.asm"
        include "ed209_tab.inc"
