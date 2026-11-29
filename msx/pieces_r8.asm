; msx/pieces_r8.asm (TRX1; included by msx/far24.asm when PC_R8MAPS, run from FAR24_BANK at A000h): map 3's stair
; flights in front of the sprites on the turbo R's R800 only, as the arcade's (type $0A in its list 4, over every
; sprite: obj_scenery $8C88, draw_scenery $8C90). The user's decision of 2026-11-28: the MSX2 and the MSX2+ keep
; them behind RoboCop (Makefile PCMAPS 2,5; PCR8 3).
; - The same msx/pieces.asm as FAR7's, assembled with PC_1B 1. Its blob (tools/mkrom.py --pcr8: map 3's stream holds
;   the count, the records, the tables and the spans) has 1-bit strips, put by mkrom into far banks' tails (p1_shp,
;   7.7 KB where the pre-shifted strips took 9 banks); each row's keep bytes are made at run time (p1_keys, its loop
;   in RAM). Its keys, PC_MS and PC_SET lie at PCR + 0-56 (CB44h-CB7Ch), not at PCQ (map 3's row table, SB_SAV).
; - FAR7's x_pc_mask and x_pc_init come here on map 3 when cpu_r8 is set (msx/pieces.asm p1_r8); its pc_tab
;   (pieces1.inc) holds map 3's blob only. The fixed code's pc_get and pc_fuse map FAR7 back: this copy calls them
;   through P1_GET and P1_FUSE, stubs in RAM that map FAR24 back.
; - Its RAM (map 3 only, the R800 only): C7A0h-C832h, among maps 5-7's fighters' and dome robots' places
;   (C760h-C8FFh, msx/ram.inc FF_ST's note), after FAR9's bonus round's (C770h-C779h).
PC_1B:     equ 1
P1_BUF:    equ 0C7A0h          ; a row's keep bytes: the left column's 16 lines, then the right's (32-aligned)
P1_ZERO:   equ 0C7C0h          ; 16 zero bytes: a column outside the piece
P1_COL:    equ 0C7D0h          ; the three columns' places (words)
P1_BK:     equ 0C7D6h          ; the strips' bank
P1_WB:     equ 0C7D7h          ; the shape's bytes a row
P1_K:      equ 0C7D8h          ; k
P1_RAM:    equ 0C7E0h          ; msx/pieces.asm p1_tpl's copy: the stubs, then P1_RUN's loop
P1_GET:    equ P1_RAM
P1_FUSE:   equ P1_RAM+5
P1_RUN:    equ P1_RAM+17
P1_END:    equ 0C833h          ; (map 5's DBM_S2)
PCGETX:    equ P1_GET
PCFUSEX:   equ P1_FUSE
        include "pieces1.inc"   ; (pc_tab: tools/mkrom.py, map 3's 1-bit blob)
        include "p1shp.inc"     ; (p1_shp: its shapes' strips)
        include "pieces.asm"
