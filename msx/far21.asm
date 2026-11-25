; msx/far21.asm: the twenty-first far bank (FAR21_BANK: tools/mkrom.py's twenty-first --far; M6a2, 2026-11-22), map 6's,
; mapped at A000h while its code runs: the lifts' cage of maps 6-7 (msx/cagevdp.asm) and the lifts' boxes against a
; row job (every map). Its jump table first, in msx/equ.inc's order (mkrom checks it). Its callers go through
; msx/isr.asm fx_far: msx/pvload_far.asm lv_load (FAR19), msx/liftvdp.asm lv_tick and lv_step (FAR5),
; msx/vscroll_far.asm lv_trim (FAR2). Nothing here maps A000h itself; it calls FAR5's helpers through fx_far. The code
; ends below B800h (the MSX Pico+ rule).
        include "main_labels.inc"
        org FAR_AT
j_cg_load:   jp x_cg_load       ; (lv_load, the map's start) the cage's picture and the two blocks
j_cg_tick:   jp x_cg_tick       ; (lv_tick, look 1) the blocks' lifts, a job started when a box changes
j_cg_step:   jp x_cg_step       ; (lv_step, look 1: C = ed_job - 72) its job's step
j_cg_trim:   jp x_cg_trim       ; (lv_trim, every map: C = the row) the boxes drawn leave the row's lines
j_cg_vneed21: jp cg_vneed       ; (M6b2c: msx/rbjob.inc dl_build, map 6) NZ while the view's rows are not all drawn
ed_job:    equ ED_PH+6         ; (the one VDP job: msx/far5.asm's)
        include "gren_ram.inc"  ; (gn_s, GS_LEN, GN_BW: the grenades' boxes, msx/gren.asm's)
        include "bike_ram.inc"  ; (bk_dx ... : the mover's box drawn, msx/bikevdp.asm's)
        include "cagepic.inc"   ; (tools/msxcage.py: before the code, its equs read there)
        include "cagevdp.asm"
        if CGP_H-CG_ROWS
        error "msx/far21.asm: cagepic.inc's rows are not msx/equ.inc's CG_ROWS (tools/msxcage.py)"
        endif
        if (CG_PY/128) - (CG_PY+CG_ROWS-1)/128
        error "msx/far21.asm: the cage's picture crosses a 16 KB block"
        endif
        if $ > 0B800h
        error "msx/far21.asm: code at B800h on (the MSX Pico+ rule)"
        endif
