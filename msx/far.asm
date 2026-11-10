; msx/far.asm: code run from a ROM bank (FAR_BANK, tools/mkrom.py --far) mapped at A000h-BFFFh while
; it runs: the room the fixed code banks and RAM2/RAM3 no longer have. tools/mkrom.py assembles it
; after msx/game.asm with that build's labels (main_labels.inc). Its callers map it (ld a,FAR_BANK /
; ld (BANK_A000),a) and call its jump table below, in the order msx/equ.inc names its entry points
; (mkrom checks: j_NAME at NAME). Nothing keeps data mapped at A000h across the enemies' tick (its
; users map it right before they read: pool_src, pool_src_e, sp_rec), and the interrupt routine runs
; from RAM; the code here must not call those that map A000h (pool_src, pool_src_e, sp_rec, en_spawn,
; map_load, fo_init) nor return through them.
        include "main_labels.inc"
        org FAR_AT
j_ed_tick:   jp x_ed_tick
j_ed_feed:   jp x_ed_feed
j_spr_init:  jp sprites_init
j_kb_hit:    jp x_kb_hit
j_kb_tick:   jp x_kb_tick
j_scr_init:  jp screen_init
j_isr_copy:  jp x_isr_copy
        include "ed209.asm"
        include "boom.asm"
        include "gren.asm"
        include "bikevdp.asm"
        include "knock.asm"
        include "bike_tab.inc"
        include "ed209_tab.inc"
        include "sprinit_far.asm"
        include "scrinit_far.asm"
        include "isrfar.asm"
