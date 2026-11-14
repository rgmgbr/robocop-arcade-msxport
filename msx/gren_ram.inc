; msx/gren_ram.inc (included by msx/gren.asm in FAR and by msx/far5.asm): the grenades' state at GNR
; (msx/gren.asm's header) and gn_copy's (msx/gncopy.asm), shared by both banks since the motorcycle's
; VDP picture moved to FAR5 (msx/bikevdp.asm; docs/F5_DESIGN.md 6.2 step 1).
gn_s:      equ GNR             ; two slots of GS_LEN: its bullet (FFh none, FEh its end), its box's x
GS_LEN:    equ 6               ; (word, FFFFh: none drawn), y, picture, the picture's offset in it (0, 1)
gn_js:     equ GNR+12          ; the job's slot
gn_nx:     equ GNR+13          ; word: the job's new box: x, y, picture, offset
gn_ny:     equ GNR+15
gn_nf:     equ GNR+16
gn_no:     equ GNR+17
gn_ux:     equ GNR+18          ; word: the job's union: x, y, width, height (tools/checkframe.py: unchecked)
gn_uy:     equ GNR+20
gn_uw:     equ GNR+21
gn_uh:     equ GNR+22
gn_part:   equ GNR+23          ; a copy's second part pending (the V9958's ring)
; GN_ANY (GNR+24, msx/ram.inc): a picture on the pages
gn_rr:     equ GNR+25          ; the next slot looked at first
gc_x:      equ GNR+26          ; word: a copy: the page side's map x, line, width, height, the page 3
gc_y:      equ GNR+28          ; side's x and line (word), to the page (0) or from it (1), the page
gc_w:      equ GNR+29          ; shown (0) or being built (1)
gc_h:      equ GNR+30
gc_ox:     equ GNR+31
gc_oy:     equ GNR+32
gc_dir:    equ GNR+34
gc_pg:     equ GNR+35
GN_LEN:    equ 36
GN_BW:     equ 18              ; a box: 18 x 16 (the 16-px picture at either x parity, copied by bytes)
; (GN_BH: msx/equ.inc, F4: the fixed code's gy_line uses it too)
