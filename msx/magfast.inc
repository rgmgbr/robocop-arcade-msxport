; msx/magfast.inc (included by msx/magfast.asm in FAR14 and msx/magfast12.asm in FAR12, MG_SLIDE builds only; MAG9-S, 2026-11-29): map 4's
; moving magnets (MAG 2, the chain sliding as the arcade's) drawn from precomposed strips on the turbo R, a move in 8-9
; commands, issued at the picture's hold (x_mv_hold) before anything waits: the picture waits for them, the ticks never
; do, and the presses' job under way no longer holds them (the magnets' own command block and strips, PMB borrowed and
; given back).
; The strips (V9958 only; the tile cache's slots held once a map, tc_ref 2: rows 6-15 columns 2-7, rows 6-9 column 8,
; rows 6-7 columns 9-15; their tc_tile entries hold this file's state, boss6's way):
;   BG: the map's tiles under a magnet's 32 px (column C - 1's right half, C, C + 1's left half), map lines 288-447
;       (rows 18-27) at VRAM lines 608-767, x 32-63 (magnets 0 and 2) or x 80-111 (magnet 1);
;   PS: the chain column's bytes 2 and 5 (px 4-5, 10-11: the background and the joints at x 5 and 10) at the 4 phases
;       (y mod 16 = 3, 7, 11, 15), 4 px a phase, x 64-79 or 112-127, the same lines;
;   CS: the cell's core (px 6-9, opaque on all 16 rows) 4 times, x 128-131 of 608-671; JP: the cell's px 4, 5, 10, 11
;       (x 132-135 of 608-623), the joints' source.
; A move (old bottom map line A, new B, the view's first row's line T; the page line is the map line's low byte):
;   the union of the old and new magnet's lines from BG (HMMM 32 px); the core (px 6-9) from CS onto T to B - 16, 48
;   lines a command (FIX51: MAG9-S's HMMM of the page onto itself carried a projectile the VDP draws with the chain,
;   and msx/vdp.asm pv_chk records no copy from a shown page onto one); PS's phase bytes 2 and 5 over T to B - 12 (the
;   knob's rows get the background there); the magnet: rows 0-4 LMMM
;   TIMP, rows 5-14 HMMM (opaque), row 15 LMMM TIMP.
; Only when the page holds the magnet exact at its old y (mv_dok's "only the change"), all three columns in the page,
; both pictures within T to 447 and the view, nothing over its region (lv_obst, fo_jmeet), no flying drum and no crates'
; explosion, the strips' 30 map words unchanged (else composed again first). Anything else: the jobs, as before.
MF_VY:     equ 608             ; BG's and PS's first line (map line MF_L0)
MF_L0:     equ 288
MF_L1:     equ 447             ; their last map line
MF_CSX:    equ 128
MF_CSY:    equ 608
MF_JPX:    equ 132
MF_JPY:    equ 608
MF_ST:     equ tc_tile+2*(16*6+2) ; (held slot 98 on, 28 bytes) +0 the owner of BG/PS at x 32 (a magnet, FFh none),
                               ;   +1 its words' sum, +3 the owner at x 80, +4 its sum, +6 the command (15 bytes),
                               ;   +27 1: only tried (x_mv_tick)
MF_BLK:    equ MF_ST+6
MF_W:      equ tc_tile+2*(16*7+2) ; (held slot 114 on, 28 bytes)
MF_A:      equ MF_W            ; the old bottom map line
MF_B:      equ MF_W+2          ; the new
MF_T:      equ MF_W+4          ; the view's first row's map line
MF_X:      equ MF_W+6          ; the page x of column C
MF_P:      equ MF_W+7          ; its page
MF_G:      equ MF_W+8          ; BG's x (PS at + 32)
MF_PH:     equ MF_W+9          ; the new phase x 4
MF_K:      equ MF_W+10         ; the owner's offset in MF_ST (0, 3)
MF_D:      equ MF_W+11         ; mv_want's D, E
MF_E:      equ MF_W+12
MF_HL:     equ MF_W+13         ; mv_rr's rows (L, H)
MF_M:      equ MF_W+15         ; the magnet

MF_PX:     equ 160             ; (msx/magvdp.asm MV_PX, MV_PY, MV_CX: the magnet's and the cell's pictures in page 3)
MF_PY:     equ 880
MF_CX:     equ 192
