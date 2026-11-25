; msx/rbfight.inc (F10f4c; under RBV, included by msx/rbjob.inc in FAR23 and msx/b5rob.inc in FAR26): the dome robots'
; RAM that $2D's job (FAR26) reads, as msx/far23.asm and msx/rbjob.inc define it (rbjob.inc checks each copy)
RF_N:      equ 2                ; RB_N
        if M6_ON
RF_BLK:    equ RBM_AT           ; RB_BLK: RF_N blocks of SL_LEN - 1 bytes, en_type first   (M6b2b)
        else
RF_BLK:    equ LF_RAM           ; RB_BLK: RF_N blocks of SL_LEN - 1 bytes, en_type first
        endif
RF_SL:     equ SL_LEN-1
RF_ON:     equ RF_BLK+RF_N*RF_SL ; RB_ON
RF_TK:     equ RF_ON+RF_N       ; RB_TK: the ticks on map 5
        if M6_ON
RF_SBD:    equ RBM_AT+83        ; SB_D: RF_N x 5 (the box's map x, FFFFh none; its top's map line; its kind)   (M6b2b)
        else
RF_SBD:    equ MAPRAM+73        ; SB_D: RF_N x 5 (the box's map x, FFFFh none; its top's map line; its kind)
        endif
        if M6_ON
RF_OFF:    equ RBM_B+12     ; RJ_OFF: 1 from the fight's set-up's last step on (msx/b5rob.inc rf_hand)   (M6b2b)
        else
RF_OFF:    equ LF_RAM+83+12     ; RJ_OFF: 1 from the fight's set-up's last step on (msx/b5rob.inc rf_hand)
        endif
        if M6_ON
RF_AMX:    equ RBM_B+14     ; RJ_AMX   (M6b2b)
        else
RF_AMX:    equ LF_RAM+83+14     ; RJ_AMX
        endif
RF_AH:     equ MAPRAM+236       ; RJ_AH: 8 words
RF_B5S:    equ tc_slot+404      ; b5_set: the fight's set-up's step (msx/boss5.asm)
RF_CAMX:   equ 1536             ; B5_CAMX: the view's first world x at the boss point
; the fight's RAM (msx/b5rob.inc checks it against B5J and B5O)
RF_A:      equ tc_slot+336      ; (tiles 336-383: none of map 5's 331, as B5J's)
rf_r0:     equ RF_A             ; page 0's robots: RF_N x 5, the box's page x (word, 8000h none), its top's page line
rf_r1:     equ RF_A+10          ; (word), its kind (bits 0-3 the pose, 4-6 the flame 1-4, 7 the flash); page 1's
rf_rj:     equ RF_A+20          ; the job's
rf_hk:     equ RF_A+30          ; RF_N: the picture each home holds (0-12, FFh none)
RF_A_END:  equ RF_A+32
RF_B:      equ tc_slot+422      ; (tiles 422-447: B5J_END on)
rf_x:      equ RF_B             ; RF_XN x 4: the exclusions (x0, x1, y0, y1 inclusive, view lines; x0 FFh none):
RF_XN:     equ 1+RF_N           ; $2D's union, then each robot's
rf_jr:     equ RF_B+12          ; the job's robot, its cell's first line (16 R; FFh: none yet) and column (16 C),
rf_cr:     equ RF_B+13          ; its strip and the flash's pass
rf_cc:     equ RF_B+14
rf_js:     equ RF_B+15
rf_jf:     equ RF_B+16
rf_t0:     equ RF_B+17          ; the job's first tick (RF_TK's low byte)
rf_pmp:    equ RF_B+18          ; 1: this step called by the pump
rf_nf:     equ RF_B+19          ; word: the flips that showed a robot
RF_B_END:  equ RF_B+21
RF_H0X:    equ 32               ; the homes: robot 0's x and page 1 line, robot 1's
RF_H0L:    equ 24
RF_H1X:    equ 0
RF_H1L:    equ 246
; (BM3d) the bombs' bursts in the fight (msx/far27.asm bf_*): their poses in BU_P (both pages': page 0's in the low
; nibble, page 1's in the high) and BU_H (the job's), free in the fight; their anchors and unions here
        if M6_ON
BF_PG:     equ RBM_B+15       ; BU_P   (M6b2b)
        else
BF_PG:     equ MAPRAM+118       ; BU_P
        endif
        if M6_ON
BF_PJ:     equ RBM_B+19       ; BU_H   (M6b2b)
        else
BF_PJ:     equ MAPRAM+122       ; BU_H
        endif
        if M6_ON
BF_X:      equ RBM_AT+118       ; DBM_N words: each burst's anchor's page x (msx/rbjob.inc's DW_X, DW_Y: the walk's)   (M6b2b)
        else
BF_X:      equ MAPRAM+108       ; DBM_N words: each burst's anchor's page x (msx/rbjob.inc's DW_X, DW_Y: the walk's)
        endif
BF_Y:      equ tc_slot+331      ; DBM_N: its anchor's page line (tiles 331-334: none of map 5's 331)
rf_xb:     equ LVD+5            ; DBM_N x 4: its union, as rf_x's (BM3e: C167h-C176h, LVD's lift part, maps 4, 6 and 7
                                ;   only; LVD + 0-4 stay the VDP objects' shared box: msx/drum6.asm reads it on every map,
                                ;   the robots' job writes it on map 5; under H_BLK. BM3d had it at tc_slot + 368, bomb
                                ;   slot 2's DBM_S2: tools/ramlint.py finds that now)
        if (rf_xb < LVD+5) | (rf_xb+4*DBM_N > H_BLK)
        error "msx/rbfight.inc: rf_xb leaves LVD's lift part (C167h-C177h, free on map 5)"
        endif
BF_VY:     equ 544              ; the strip in the fight: the tile cache's rows 2-3, x 0-127 ($2D's homes take rows 10-15)
BF_S0:     equ 2*16             ; its first slot (16 held: columns 0-7 of rows 2-3)
