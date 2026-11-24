; A lab build under RBV (F10f4-F10f4c): this job draws the robots until the fight's set-up's last step; from then on
; $2D's page-flip job draws them (RJ_OFF; msx/b5rob.inc, f10f4c.md).
; msx/rbjob.inc (F10f4; included by msx/far23.asm under RBV): map 5's dome robots drawn into the play field by the VDP,
; with map 3's slabs' job (msx/far17.asm: its header says how). The code from sb_dnone to sb_go is far17.asm's, its names
; and comments kept so that the two compare line by line (a "slab" there is a robot here); what differs is marked F10f4:
; - the entries are the robots' blocks (RB_BLK, RB_ON: msx/far23.asm), their pictures the blob RB5 (tools/msxrobot.py:
;   poses 0-8 32 x 32 from (x - 16, y - 32), the flames 9-12 32 x 48 from (x - 16, y - 48), over pose 8), loaded at the
;   map's start into pages 0-1's lines 0-31 (x_rb_load); an entry's kind: bits 0-3 the pose, 4-6 the flame (1-4: 9-12),
;   bit 7 the hit flash (each piece twice: LMMM TNOT, then TOR: every opaque pixel 15);
; - the pieces come from robot5_pcs.inc (the body's, then the flame's 16 lines lower in the box);
; - the scratch: page 2's x 160-239 of 704-767 (the tile cache's columns 10-14 of rows 12-15: 20 slots held, tc_ref 2,
;   from the first robot on: rj_hold), 5 cells by 64 lines, or folded 2 by 128 (x + 32);
; - the job is ed_job RB_JOB (msx/liftvdp.asm lv_step); its region for the other VDP objects is LVD + 0-4 with LV_ANY,
;   as the slabs' (map 5 has no lift); a fighter's cell (x_ff_job's dry pass) waits under it (rj_cmeet: f10e3.md 3);
; - from the boss point on (the camera at its last x) none is drawn: $2D's bodies take pages 0-1's lines 0-31 and page 2's
;   rows 4-15 (msx/boss5.asm, tools/msxboss5.py HOMES5), RB5's bands and the scratch (f10f4.md);
; - the latency counters: RJ_AGE (each entry's ticks with its picture not drawn), RJ_AH (the pictures drawn by that age,
;   1-7 and over: words), RJ_AMX (the largest).
RB_DRAW:   equ 1                ; (checkframe: the robots are drawn)
RB_JOBX:   equ RB_JOB           ; (msx/equ.inc)
SB_N:      equ RB_N
SB_ON:     equ RB_ON
SB_SAV:    equ RB_SAV           ; (free outside the blocks' ticks)
; (F10f4b) the job's RAM in map 5's three free places (f10f4b.md 1: a write watch on main's map 5 found no writer):
; - RJR, MAPRAM + 73-127 (C049h-C07Fh): the row table's tail between RB_SAV (MAPRAM + 32-72) and FF_RAM (MAPRAM + 128);
; - RJB, LF_RAM + 83-97 (C153h-C161h): the lifts' slots' tail between RB_TK and LVD (map 5 has no lift);
; - RJ_AH, MAPRAM + 236-251 (C0ECh-C0FBh): after FF_AGE's EB_N bytes (MAPRAM + 230-235), before LF_RAM.
RJR:       equ MAPRAM+73
SB_D:      equ RJR              ; RB_N x 5, drawn: the box's map x (word, FFFFh none), its top's map line (word), its kind
SB_W:      equ SB_D+5*SB_N      ; RB_N x 5, wanted this tick (the same)
SBJ:       equ SB_W+5*SB_N      ; the job (far17.asm's fields)
SBJ_C0:    equ SBJ
SBJ_NC:    equ SBJ+1
SBJ_Y0:    equ SBJ+2
SBJ_NL:    equ SBJ+4
SBJ_ST:    equ SBJ+5
SBJ_I:     equ SBJ+6
SBJ_J:     equ SBJ+7
SBJ_M:     equ SBJ+8
SBJ_X0:    equ SBJ+9
SBJ_W:     equ SBJ+11
SBJ_PH:    equ SBJ+12
SBU:       equ SBJ+13
SBJ_O:     equ SBJ+23
SBJ_HF:    equ SBJ+24
SBJ_FD:    equ SBJ+25
SBT:       equ SBJ+26           ; 7
RJ_AGE:    equ SBT+7            ; RB_N: each entry's ticks with its picture not drawn
RJR_END:   equ RJ_AGE+SB_N
RJB:       equ LF_RAM+83
SB_E:      equ RJB              ; RB_N x 2
RJ_FP:     equ SB_E+2*SB_N      ; the flash's pass (1: the TNOT done)
RJP:       equ RJ_FP+1          ; 6: the piece being drawn (dx, dy, w, h, VRAM x, line)
RJ_HLD:    equ RJP+6            ; 1: the scratch's slots held
RJ_OFF:    equ RJ_HLD+1         ; 1: the boss point reached, none drawn
RJ_T0:     equ RJ_OFF+1         ; the job's first tick (RB_TK)
RJ_AMX:    equ RJ_T0+1          ; the largest age
RJB_END:   equ RJ_AMX+1
RJ_AH:     equ MAPRAM+236       ; 8 words: pictures drawn at ages 0-7 (7: 7 or more)
        if (RJR < RB_SAV+SL_LEN) | (RJR_END > FF_RAM)
        error "msx/rbjob.inc: the robots' job's RAM meets RB_SAV or FF_RAM"
        endif
        if (RJB < RB_TK+1) | (RJB_END > LVD)
        error "msx/rbjob.inc: the robots' job's RAM meets RB_TK or LVD"
        endif
        if (RJ_AH < FF_AGE+EB_N) | (RJ_AH+16 > LF_RAM)
        error "msx/rbjob.inc: the robots' counters meet FF_AGE or LF_RAM"
        endif
        if (RJ_WT < RJ_AH+16) | (RJ_SU != RJ_WT+1) | (RJ_SU >= LF_RAM)
        error "msx/rbjob.inc: RJ_WT or RJ_SU (msx/equ.inc) meets RJ_AH or LF_RAM"
        endif
        include "rbfight.inc"   ; (F10f4c) FAR26's copies of this RAM
        if (RF_N != RB_N) | (RF_BLK != RB_BLK) | (RF_ON != RB_ON) | (RF_TK != RB_TK) | (RF_SBD != SB_D) | (RF_OFF != RJ_OFF) | (RF_AMX != RJ_AMX) | (RF_AH != RJ_AH)
        error "msx/rbjob.inc: msx/rbfight.inc differs from the robots' RAM"
        endif
SB_SX:     equ 160              ; the scratch (page 2, the tile cache's columns 10-14, rows 12-15)
SB_SY:     equ 704
SB_SC:     equ 5
SB_SL:     equ 64
SB_FX:     equ 32
RJ_S0:     equ 12*16+10         ; its first slot
OFS_FR:    equ en_frame-en_type ; a block's fields (en_type first)
OFS_X:     equ en_x-en_type
OFS_Y:     equ en_y-en_type
OFS_DEAD:  equ en_dead-en_type
OFS_HID:   equ en_hid-en_type
OFS_FL:    equ en_flash-en_type
OFS_F1E:   equ en_f1e-en_type
ed_job:    equ ED_PH+6
sb_on:     equ rb_on
sb_blk:    equ rb_blk

        include "robot5_pcs.inc"
        include "gren_ram.inc"  ; (gn_copy's state: the copies' gc_*)

; --- the map's start (msx/pvload_far.asm x_w2pv19; the screen off, the VDP idle): map 5's pictures, the blob RB5's
; slabs, into pages 0-1's lines 0-31 (msx/bikevdp.asm bk_load's way; the bank at 8000h put back)
x_rb_load:
        ld a,(st_map)
        cp 5
        ret nz
        ld a,(sh_8)
        push af
        ld a,RB5_BANK
        call map8
        ld iy,08000h+6          ; the slabs: x, line (word), width, lines, first row, picture, column
        ld hl,08000h+RB5_DATA
        ld b,RB5_SLABS
rbl1:
        push bc
        ld e,(iy+1)
        ld d,(iy+2)
        ld b,(iy+4)
rbl2:
        push bc
        push de
        push hl
        ld a,e                  ; A = A16-A14 (the line / 128), HL = A13-A0 ((the line mod 128) x 128 + x / 2)
        rla
        ld a,d
        rla
        and 7
        push af
        ld a,e
        and 127
        srl a
        ld h,a
        ld a,e
        rrca
        and 128
        ld l,a
        ld a,(iy+0)
        srl a
        or l
        ld l,a
        pop af
        call vram_ati
        pop hl
        ld a,(iy+3)
        srl a
        ld b,a
        ld c,VDP_DATA
        call outi_b
        pop de
        inc de
        pop bc
        djnz rbl2
        ld bc,8
        add iy,bc
        pop bc
        djnz rbl1
        pop af
        jp map8

; --- (rb_init, map 5's start) none drawn, no job's state, the counters 0
rj_init:
        ld hl,RJR
        ld b,RJR_END-RJR
        call rji1
        ld hl,RJB
        ld b,RJB_END-RJB
        call rji1
        ld hl,RJ_AH
        ld b,16
        call rji1
        jp sb_dnone
rji1:
        ld (hl),0
        inc hl
        djnz rji1
        ret

; --- (x_rb_new) the scratch's slots held from the first robot on (msx/bikevdp.asm bk_slot's way: their tiles forgotten)
rj_hold:
        ld a,(RJ_HLD)
        or a
        ret nz
        inc a
        ld (RJ_HLD),a
        ld c,RJ_S0
        ld b,4
rjh1:
        push bc
        ld b,5
rjh2:
        push bc
        ld a,c
        ld l,a
        ld h,0
        ld de,tc_ref
        add hl,de
        ld (hl),2
        ld l,a
        ld h,0
        add hl,hl
        ld de,tc_tile
        add hl,de
        ld e,(hl)
        ld (hl),0FFh
        inc hl
        ld d,(hl)
        ld (hl),0FFh
        ld a,e
        and d
        inc a
        jr z,rjh3
        ld hl,tc_slot
        add hl,de
        ld (hl),0FFh
rjh3:
        pop bc
        inc c
        djnz rjh2
        pop bc
        ld a,c
        add a,16
        ld c,a
        djnz rjh1
        ret

; --- (x_rb_tick's end, every tick of map 5) each robot's wanted picture, the cells given up, the job's choice, the region
rj_want:
        push ix
        push iy
        ld a,(RJ_OFF)           ; (F10f4c) from the fight's set-up's last step (msx/b5rob.inc rf_hand) $2D's job draws
        or a                    ; them: none here, no region
        jr z,sbt_w
        call sb_dnone
        call sb_region
        pop iy
        pop ix
        ret
sbt_w:                          ; each slab's wanted picture: live, not dying, not hidden
        xor a
sbw1:
        push af
        ld e,a
        add a,a
        add a,a
        add a,e
        ld e,a
        ld d,0
        ld iy,SB_W
        add iy,de               ; IY -> its wanted entry
        ld a,(ed_job)           ; (F8b2) a slab the job under way moves keeps the job's wanted picture until the job's
        cp RB_JOBX               ; end (sb_done makes it the one drawn): taken anew each tick, it recorded as drawn a
        jr nz,sbw1a             ; place the job never drew, and the next job left the picture drawn behind (the walks'
        pop af                  ; trails)
        push af
        call sb_bit
        ld hl,SBJ_M
        and (hl)
        jr nz,sbw2
sbw1a:
        ld (iy+0),0FFh
        ld (iy+1),0FFh
        pop af
        push af
        call sb_on
        ld a,(hl)
        or a
        jr z,sbw2
        pop af
        push af
        call sb_blk
        push hl
        pop ix                  ; IX -> its block
        ld a,(ix+OFS_DEAD)
        or (ix+OFS_HID)
        jr nz,sbw2
        call sb_kind            ; (F8b5) C = its kind, DE = its box's left from x, (SB_SAV) its top from y
        jr c,sbw2               ; (F10f4) not drawn
        ld l,(ix+OFS_X)
        ld h,(ix+OFS_X+1)
        add hl,de
        ld a,h                  ; (F8b4) x -1 is FFFFh, "none": a slab rolling off the map's left edge would vanish
        and l                   ; for that tick; it is drawn at -2 then (one pixel left, one tick; checkframe reads
        inc a                   ; the place drawn)
        jr nz,sbw1b
        dec hl
sbw1b:
        ld (iy+0),l
        ld (iy+1),h
        ld (iy+4),c
        ld l,(ix+OFS_Y)
        ld h,(ix+OFS_Y+1)
        ld de,(SB_SAV)
        add hl,de
        ld (iy+2),l
        ld (iy+3),h
sbw2:
        pop af
        inc a
        cp SB_N
        jr c,sbw1
        call rj_ages            ; (F10f4) the latency counters
        call sb_shrink
        ld a,(ex_job)           ; (F10f4c4) the fight's set-up: jobs through its band's cells (ex_job 20: msx/bikevdp.asm
        cp 21                   ; x_bk_feed gives them the pump's calls, the band feed_step's) and its wait (b5_set 1),
        jr nc,rjw_n             ; cut to the page shown (sb_hc: the band is built in the free page); none while its
        ld a,(RF_B5S)           ; home, slots or pages wait (ex_job 21-22, b5_set 2-3: the home's copy overwrites the
        sub 2                   ; tile cache's rows 4-9 until b5_hold empties them; x_ed_feed serves a job first, and
        cp 2                    ; step 22's hand-over needs none under way). F10f4c's first lab run, a job free through
        jr c,rjw_n              ; the set-up, held it 10-17 s and dirtied the HB-F1XDJ's band
        ld a,(ed_job)
        or a
        call z,sb_job
rjw_n:
        call sb_region
        pop iy
        pop ix
        ret

; --- the job's choice: the slabs whose wanted picture differs from the one drawn, the first one's old and new
; rectangles, then the others' while the union fits the scratch (8 cells, 48 lines; the first alone too big: its
; picture taken off this time, then drawn by the next job); cut to the map rows the ring holds and to the columns the
; page holds; none where another VDP picture lies (lv_obst) or while the scroll's work comes first (bksc_h)
sb_dnone:                       ; none drawn, none wanted
        ld hl,SB_D
        ld b,2*SB_N
sbd1:
        ld (hl),0FFh
        inc hl
        ld (hl),0FFh
        inc hl
        inc hl
        inc hl
        inc hl
        djnz sbd1
        ret

sb_kind:                        ; (F10f4) IX -> a block: C = its picture's kind (bits 0-3 the pose, 4-6 the flame 1-4, bit 7
        ld a,(RJ_OFF)           ; the hit flash), DE = its box's left from its x, (SB_SAV) its top from its y (the map's: the
        or a                    ; world's less 256); C (the flag): not drawn (no pose, or the boss point)
        scf
        ret nz
        ld a,(ix+OFS_FR)
        dec a
        cp 9
        ccf
        ret c
        ld c,a
        ld a,(ix+OFS_F1E)
        or a
        ld de,-32-256
        jr z,rbk1
        sub 9
        cp 4
        ccf
        ret c
        inc a
        add a,a
        add a,a
        add a,a
        add a,a
        or c
        ld c,a
        ld de,-48-256
rbk1:
        ld (SB_SAV),de
        ld a,(ix+OFS_FL)
        or a
        jr z,rbk2
        set 7,c
rbk2:
        ld de,-16-256
        or a
        ret

rj_ages:                        ; (F10f4) each entry's age: + 1 while its picture wanted differs from the one drawn, else 0
        ld c,0
rja1:
        push bc
        ld a,c
        call sb_ents
        call sb_same
        pop bc
        ld hl,RJ_AGE
        ld e,c
        ld d,0
        add hl,de
        jr z,rja_z
        ld a,(hl)
        inc a
        jr z,rja2
        ld (hl),a
        jr rja2
rja_z:
        ld (hl),0
rja2:
        inc c
        ld a,c
        cp SB_N
        jr c,rja1
        ret

rj_rec:                         ; (F10f4; sb_done) C = an entry its job drew or took off: its age counted, then the ticks
        ld hl,RJ_AGE            ; since the job's start (its newer picture's wait)
        ld e,c
        ld d,0
        add hl,de
        ld a,(hl)
        push hl
        ld hl,RJ_AMX
        cp (hl)
        jr c,rjr1
        ld (hl),a
rjr1:
        cp 7
        jr c,rjr2
        ld a,7
rjr2:
        add a,a
        ld e,a
        ld hl,RJ_AH
        add hl,de
        inc (hl)
        jr nz,rjr3
        inc hl
        inc (hl)
rjr3:
        ld a,(RJ_T0)
        ld b,a
        ld a,(RB_TK)
        sub b
        pop hl
        ld (hl),a
        ret

rj_cmeet:                       ; (F10f4; x_ff_job's dry pass) NZ when the cell (cr_strip's map x, cr_row's page line, 16 x
        ld a,(LV_ANY)           ; 16) meets the robots' region (LVD + 0-4, sb_region's: x word, page line, width, lines;
        or a                    ; the lines modulo 256)
        ret z
        ld hl,(cr_strip)
        ld de,(LVD)
        or a
        sbc hl,de
        ld de,15
        add hl,de               ; (x - its x + 15: under its width + 15)
        push hl
        ld a,(LVD+3)
        ld l,a
        ld h,0
        ld de,15
        add hl,de
        ex de,hl
        pop hl
        or a
        sbc hl,de
        jr nc,rjc_no
        ld a,(LVD+2)
        ld b,a
        ld a,(cr_row)
        sub b
        add a,15
        ld b,a
        ld a,(LVD+4)
        add a,15
        cp b
        jr c,rjc_no
        jr z,rjc_no
        or 1
        ret
rjc_no:
        xor a
        ret

SBV:       equ SB_SAV           ; (8: the union before a slab's, SB_SAV free outside the slabs' ticks)
sb_job:
        ld a,(SBJ_M)            ; (F8b7) the scan starts after the last job's first entry (round robin): from entry 0
        ld hl,SBJ_O             ; each time, the left clamp (3), moving a pixel every tick or two, took every job and the
        or (hl)                 ; right one (4) waited the whole approach, drawn at its spawn place (the Expert's lab
        ld c,0                  ; start: ticks 41-194)
        jr z,sbj0b
sbj0a:
        inc c
        rrca
        jr nc,sbj0a
        ld a,c
        cp SB_N
        jr c,sbj0b
        ld c,0
sbj0b:
        ld hl,0FFFFh
        ld (SBU),hl
        xor a
        ld (SBJ_M),a
        ld (SBJ_O),a
        ld (SBJ_HF),a
        ld b,SB_N
sbj1:
        push bc
        ld a,c
        call sb_ents            ; IX -> drawn, IY -> wanted
        call sb_same
        call z,sb_stale         ; (F8b3) the same place, but cells the page holds now that were not drawn
        jr z,sbj_nx
        ld hl,SBU
        ld de,SBV
        ld bc,8
        ldir
        push ix
        pop hl
        call sb_uadd
        push iy
        pop hl
        call sb_uadd
        call sb_fits
        pop bc
        push bc
        jr nc,sbj3
        ld a,c
        call sb_bit
        ld hl,SBJ_M
        or (hl)
        ld (hl),a
        jr sbj_nx
sbj3:
        ld hl,SBV
        ld de,SBU
        ld bc,8
        ldir
        ld a,(SBJ_M)
        ld hl,SBJ_O
        or (hl)
        jr nz,sbj_nx            ; (others taken: this one waits)
        pop bc
        push bc
        ld a,c
        call sb_bit
        ld b,a
        ld a,(ix+0)
        and (ix+1)
        inc a
        jr z,sbj3w
        push bc
        push ix
        pop hl
        call sb_uadd
        pop bc
        ld a,b
        ld (SBJ_O),a
        jr sbj_nx
sbj3w:
        push bc
        push iy
        pop hl
        call sb_uadd
        pop bc
        ld a,b
        ld (SBJ_M),a
sbj_nx:
        pop bc
        inc c
        ld a,c
        cp SB_N
        jr c,sbj_n1
        ld c,0
sbj_n1:
        djnz sbj1
        ld a,(SBJ_M)
        ld hl,SBJ_O
        or (hl)
        ret z
        ld hl,(SBU)
        ld a,h
        and l
        inc a
        jp z,sb_dn0             ; (nothing drawn nor wanted: their state only)
        ld a,(st_flags)         ; the rows the ring holds (the maps of one page: all)
        rrca
        jr nc,sbj5
        ld a,(dr0)
        call sb_x16
        ex de,hl
        ld hl,(SBU+4)
        call sb_max
        ld (SBU+4),hl
        ld a,(dr1)
        inc a
        call sb_x16
        ex de,hl
        ld hl,(SBU+6)
        call sb_min
        ld (SBU+6),hl
sbj5:
        ld hl,(SBU+6)
        ld de,(SBU+4)
        or a
        sbc hl,de
        jp c,sb_dn0             ; (none of it in those rows: their state only)
        jp z,sb_dn0
        ld a,l
        ld (SBJ_NL),a
        ld (SBJ_Y0),de
        cp SB_SL+1              ; (F8b5) over 64 lines: folded
        ld a,0
        adc a,a
        xor 1
        ld (SBJ_FD),a
        ld hl,(SBU)             ; (F8b4) the map's left edge: a slab rolling off it (x < 0) cut to column 0. Its column
        bit 7,h                 ; -1 (FFh) gave a copy at map x 4080, none of it in the page, so the job's slabs were
        jr z,sbj6               ; recorded drawn while their old picture stayed (the Expert's walk from tick 488)
        ld hl,(SBU+2)
        dec hl
        bit 7,h
        jp nz,sb_dn0            ; (all of it left of the map: their state only)
        ld hl,0
        ld (SBU),hl
sbj6:
        ld hl,(SBU)             ; the cells: x0 / 16 to (x1 - 1) / 16
        call sb_d16
        ld (SBJ_C0),a
        ld c,a
        ld hl,(SBU+2)
        dec hl
        call sb_d16
        sub c
        inc a
        ld (SBJ_NC),a
        call sb_held            ; the copy: the cells cut to the columns the page holds
        push hl
        ld a,(SBJ_C0)
        call sb_x16
        call sb_max
        ld (SBJ_X0),hl
        ld a,(SBJ_C0)
        ld hl,SBJ_NC
        add a,(hl)
        call sb_x16
        pop de
        call sb_min
        ld de,(SBJ_X0)
        or a
        sbc hl,de
        jp c,sb_dn0             ; (none of it in the page: their state only)
        jp z,sb_dn0
        ld a,l
        ld (SBJ_W),a
        ld hl,(SBJ_X0)          ; the job's box against the other VDP pictures (msx/liftvdp.asm lv_obst)
        ld (LVD+13),hl
        ld a,(SBJ_Y0)
        ld (LVD+15),a
        ld a,(SBJ_W)
        ld (LVD+16),a
        ld a,(SBJ_NL)
        ld (LVD+17),a
        ld a,FAR5_BANK
        ld hl,lv_obst5
        call fx_far
        ld a,(LVD+16)
        or a
        ret z                   ; (one lies there: the next tick)
        ld a,(st_flags)         ; (F5x2) the vertical maps: none while a row job is under way, as a mover's (bk_scroll):
        rrca                    ; dr0-dr1 change only at its end, so a band cut to them took the departing row's tiles
        jr nc,sbj7              ; and put them over the new row's columns drawn so far, which stayed so (the Expert's
        ld a,(rj_on)            ; map 3, 135 s: map x 288-383 of lines 723-742 showed lines 467-486)
        or a
        ret nz
sbj7:
        ld a,FAR5_BANK
        ld hl,bksc_h5
        call fx_far
        ret nz                  ; (the scroll's work first)
        call sb_eset            ; (F8b3) the cells its slabs get: the page's at its start
        xor a
        ld (SBJ_ST),a
        ld (SBJ_I),a
        ld (SBJ_J),a
        ld (SBJ_PH),a
        ld (gn_part),a
        ld (vm_vp),a
        inc a
        ld (LV_ANY),a
        ld a,RB_JOBX
        ld (ed_job),a
        ld a,(RB_TK)            ; (F10f4) its first tick
        ld (RJ_T0),a
        call rj_sut             ; (F10f4c4) RJ_SU: started in the set-up (msx/bikevdp.asm x_bk_feed)
        sbc a,a
        and 1
        ld (RJ_SU),a
        ret

sb_dn0:                         ; (F8b3) no job: the slabs' cells the page holds now (none in the cases above), then
        call sb_eset            ; their state
sb_done:                        ; the job's slabs: drawn at their wanted places (bit k), or not drawn (bit 4 + k)
        ld c,0
sbe1:
        ld a,c
        call sb_ents
        ld a,c
        call sb_bit
        ld b,a
        push bc                 ; (F10f4) the entries it drew or took off: their age
        ld a,(SBJ_M)
        ld hl,SBJ_O
        or (hl)
        and b
        call nz,rj_rec
        pop bc
        ld a,(SBJ_M)
        and b
        jr z,sbe2
        push bc
        push iy
        pop hl
        push ix
        pop de
        ld bc,5
        ldir
        pop bc
sbe2:
        ld a,(SBJ_O)
        and b
        jr z,sbe3
        ld (ix+0),0FFh
        ld (ix+1),0FFh
sbe3:
        inc c
        ld a,c
        cp SB_N
        jr c,sbe1
        ret

; --- the slabs' region for the other VDP objects (the fixed code's df_meet, LV_ANY 1): the union of the pictures
; drawn and, while the job runs, its box (width and lines at most 255: the groups lie far apart, I)
sb_region:
        ld hl,0FFFFh
        ld (SBU),hl
        ld c,0
sbr1:
        ld a,c
        call sb_ents
        push ix
        pop hl
        push bc
        call sb_uadd
        pop bc
        inc c
        ld a,c
        cp SB_N
        jr c,sbr1
        ld a,(ed_job)
        cp RB_JOBX
        jr nz,sbr2
        ld hl,(SBU)             ; (the job's box: x0, x0 + width, y0, y0 + lines)
        ld de,(SBJ_X0)
        ld a,h
        and l
        inc a
        jr nz,sbr1a
        ld h,d                  ; (nothing drawn: the box alone)
        ld l,e
        ld (SBU),hl
        ld (SBU+2),hl
        ld hl,(SBJ_Y0)
        ld (SBU+4),hl
        ld (SBU+6),hl
sbr1a:
        ld hl,(SBU)
        call sb_min
        ld (SBU),hl
        ld a,(SBJ_W)
        ld l,a
        ld h,0
        add hl,de
        ex de,hl
        ld hl,(SBU+2)
        call sb_max
        ld (SBU+2),hl
        ld de,(SBJ_Y0)
        ld hl,(SBU+4)
        call sb_min
        ld (SBU+4),hl
        ld a,(SBJ_NL)
        ld l,a
        ld h,0
        add hl,de
        ex de,hl
        ld hl,(SBU+6)
        call sb_max
        ld (SBU+6),hl
sbr2:
        ld hl,(SBU)
        ld a,h
        and l
        inc a
        jr nz,sbr3
        xor a                   ; (nothing: no region)
        ld (LVD+3),a
        ld (LV_ANY),a
        ret
sbr3:
        ld (LVD),hl
        ld a,(SBU+4)
        ld (LVD+2),a
        ld de,(SBU)
        ld hl,(SBU+2)
        call sb_cap
        ld (LVD+3),a
        ld de,(SBU+4)
        ld hl,(SBU+6)
        call sb_cap
        ld (LVD+4),a
        ld a,1
        ld (LV_ANY),a
        ret
sb_cap:                         ; A = HL - DE, 255 at most
        or a
        sbc hl,de
        ld a,h
        or a
        ld a,l
        ret z
        ld a,255
        ret

sb_ents:                        ; A = a slab: IX -> its drawn entry, IY -> its wanted one (C, B kept)
        ld e,a
        add a,a
        add a,a
        add a,e
        ld e,a
        ld d,0
        ld ix,SB_D
        add ix,de
        ld iy,SB_W
        add iy,de
        ret
sb_same:                        ; IX, IY -> two entries: Z when the same picture (both none, or the 5 bytes alike)
        ld a,(ix+0)
        and (ix+1)
        ld b,a
        ld a,(iy+0)
        and (iy+1)
        and b
        inc a
        ret z
        ld b,5
        push ix
        push iy
sbs1:
        ld a,(ix+0)
        cp (iy+0)
        jr nz,sbs2
        inc ix
        inc iy
        djnz sbs1
sbs2:
        pop iy
        pop ix
        ret
sb_uadd:                        ; HL -> an entry: its box (by its kind: sb_wh) into the union SBU (none: nothing; IX, IY
        ld e,(hl)               ; kept)
        inc hl
        ld d,(hl)
        inc hl
        ld a,d
        and e
        inc a
        ret z
        ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
        ld a,(hl)
        push bc                 ; (y0)
        push de                 ; (x0)
        call sb_wh
        ld a,c
        ld (SBT),a              ; (its lines)
        pop de
        ld l,b
        ld h,0
        add hl,de
        ld (SBT+2),hl           ; (x1)
        pop bc                  ; DE = x0, BC = y0
        ld hl,(SBU)
        ld a,h
        and l
        inc a
        jr nz,sbu1
        ld (SBU),de             ; (the union empty: this rectangle)
        ld hl,(SBT+2)
        ld (SBU+2),hl
        ld (SBU+4),bc
        ld a,(SBT)
        ld l,a
        ld h,0
        add hl,bc
        ld (SBU+6),hl
        ret
sbu1:
        call sb_min
        ld (SBU),hl
        ld de,(SBT+2)
        ld hl,(SBU+2)
        call sb_max
        ld (SBU+2),hl
        ld d,b
        ld e,c
        ld hl,(SBU+4)
        call sb_min
        ld (SBU+4),hl
        ld a,(SBT)
        ld l,a
        ld h,0
        add hl,de
        ex de,hl
        ld hl,(SBU+6)
        call sb_max
        ld (SBU+6),hl
        ret
sb_wh:                          ; (F10f4) A = a kind: B = its box's width, C = its lines (DE spent, HL kept)
        ld b,32
        and 070h
        ld c,32
        ret z
        ld c,48
        ret
sb_fits:                        ; C when the union fits the scratch: 10 cells across ((x1 - 1) / 16 - x0 / 16 < SB_SC) and
        ld hl,(SBU)             ; 64 lines at most, or (F8b5) folded, 5 cells and 128 lines
        call sb_d16
        ld c,a
        ld hl,(SBU+2)
        dec hl
        call sb_d16
        sub c
        ld b,a
        ld hl,(SBU+6)
        ld de,(SBU+4)
        or a
        sbc hl,de
        ld a,h
        or a
        ret nz                  ; (NC: 256 lines or more)
        ld a,l
        cp SB_SL+1
        jr nc,sbf_f
        ld a,b
        cp SB_SC
        ret
sbf_f:
        cp 2*SB_SL+1
        ret nc
        ld a,b
        cp SB_SC/2
        ret
rj_sut:                         ; (F10f4c4) CY: the fight's set-up runs (b5_set 0-3; FFh before it, 4 after: msx/boss5.asm)
        ld a,(RF_B5S)
        cp 4
        ret

sb_held:                        ; DE = the first map x the page holds, HL = past its last (sb_hc's columns)
        call sb_hc
        ld a,b
        call sb_x16
        push hl
        ld a,c
        inc a
        call sb_x16
        pop de
        ret
sb_hc:                          ; B = the first map column the page holds, C = its last (B > C: none; A, HL spent): the
        ld a,(is9958)           ; V9938's page shown (d_base, a multiple of 16 on map 3); the V9958's columns drawn
        or a                    ; within [cx - 1, cx + 17] (msx/liftvdp.asm lv_page), (F8b3) less the one the column
        jr nz,shc58             ; job is drawing: col_hi or col_lo take it at its start (v58_columns) and its tiles go
        ld hl,(d_base)          ; on over a job's copy (the cells a slab's job drew there lost)
        call sb_d16
        ld b,a
        add a,15
        ld c,a
        ret
shc58:
        ld hl,(cam_x)
        call sb_d16
        ld c,a                  ; C = cx
        call rj_sut             ; (F10f4c4) in the fight's set-up the page shown only, [cx, cx + 15]: its band is built in
        jr nc,shc5a             ; the free page, whose x 240-255 held cx - 1 (the HB-F1XDJ's dirty band, F10f4c)
        ld a,c
        ld b,a
        add a,15
        ld c,a
        jr shc5b
shc5a:
        ld a,c
        or a
        jr z,shc1
        dec a
shc1:
        ld b,a                  ; B = max(cx - 1, col_lo)
        ld a,(col_lo)
        cp b
        jr c,shc2
        ld b,a
shc2:
        ld a,c
        add a,17
        ld c,a                  ; C = min(cx + 17, col_hi)
shc5b:
        ld a,(col_hi)
        cp c
        jr nc,shc3
        ld c,a
shc3:
        ld a,(cj_row)
        cp CJ_END
        ret nc                  ; (no column under way)
        ld a,(cj_col)
        cp c
        jr nz,shc4
        dec c
        ret
shc4:
        cp b
        ret nz
        inc b
        ret

; --- (F8b3) what each slab's record of a drawn picture covers. F8b2's FS-A1GT opening: a slab spawned 256 lines above
; the ring's rows was recorded as drawn though its job had nothing to copy (sb_job's cut), and a scroll that later draws
; those rows or columns from the tiles would have left it out until it moved (one at rest: until he came within 96 px)
sb_hm:                          ; HL -> an entry (x, y words: not none; its kind): D = its box's columns the page holds now
        push hl                 ; (bit i: x / 16 + i), E = its rows (bit j: y / 16 + j) (B, C, HL spent, IX, IY kept)
        inc hl
        inc hl
        inc hl
        inc hl
        ld a,(hl)
        call sb_wh
        dec b
        dec c
        ld (SBT),bc             ; (its lines - 1, its width - 1)
        call sb_hc              ; B-C: the columns held
        pop hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        push hl                 ; (SP) -> its y
        push de
        ex de,hl
        call sb_d16
        ld d,a                  ; D = its first column
        pop hl
        push de
        ld a,(SBT+1)
        ld e,a
        ld d,0
        add hl,de
        call sb_d16
        pop de
        ld e,a                  ; E = its last
        ld hl,1                 ; H: the bits, L: the cell's
        call shm_run
        ld a,h
        pop hl
        push af                 ; (SP): the columns' bits
        ld e,(hl)
        inc hl
        ld d,(hl)               ; DE = its top's map line
        ld bc,000FFh            ; (the maps of one page: every row)
        ld a,(st_flags)
        rrca
        jr nc,shm1
        ld a,(dr0)              ; (the vertical maps: the ring's rows)
        ld b,a
        ld a,(dr1)
        ld c,a
shm1:
        ex de,hl
        push hl
        call sb_d16
        ld d,a                  ; D = its first row
        pop hl
        push de
        ld a,(SBT)
        ld e,a
        ld d,0
        add hl,de
        call sb_d16
        pop de
        ld e,a                  ; E = its last
        ld hl,1
        call shm_run
        pop af
        ld d,a
        ld e,h
        ret
shm_run:                        ; D-E: the cells, B-C: those held, L: the first one's bit: H |= the held ones' bits
        ld a,d
        cp b
        jr c,shr1
        ld a,c
        cp d
        jr c,shr1
        ld a,h
        or l
        ld h,a
shr1:
        sla l
        ld a,d
        inc d
        cp e
        jr nz,shm_run
        ret
sb_eptr:                        ; (F8b5) A = an entry: HL -> its SB_E bytes (DE kept)
        add a,a
        ld l,a
        ld h,0
        push de
        ld de,SB_E
        add hl,de
        pop de
        ret
sb_eset:                        ; the job's entries (SBJ_M): SB_E their cells the page holds at their wanted places, none
        xor a                   ; for those it takes off (SBJ_O); the others' kept
sbes1:
        push af                 ; (SP) = k
        call sb_bit
        ld b,a
        ld de,0
        ld a,(SBJ_M)
        and b
        jr nz,sbes2
        ld a,(SBJ_O)
        and b
        jr z,sbes4              ; (not in the job)
        jr sbes3
sbes2:
        pop af
        push af
        call sb_ents            ; IY -> its wanted entry
        ld de,0
        ld a,(iy+0)
        and (iy+1)
        inc a
        jr z,sbes3              ; (none wanted: none)
        push iy
        pop hl
        call sb_hm
sbes3:
        pop af
        push af
        call sb_eptr
        ld (hl),d
        inc hl
        ld (hl),e
sbes4:
        pop af
        inc a
        cp SB_N
        jr c,sbes1
        ret
sb_shrink:                      ; each tick: SB_E less the cells the page no longer holds (a column or row it gives up
        xor a                   ; may come back from the tiles), at the place drawn, or at the wanted one for the entries
sbk1:                           ; the job under way moves; none for those it takes off
        push af                 ; (SP) = k
        call sb_ents
        pop af
        push af
        call sb_bit
        ld b,a
        ld a,(ed_job)
        cp RB_JOBX
        jr nz,sbk2
        ld a,(SBJ_M)
        and b
        jr nz,sbk_w
        ld a,(SBJ_O)
        and b
        jr nz,sbk_nx
sbk2:
        push ix
        pop hl
        jr sbk3
sbk_w:
        push iy
        pop hl
sbk3:
        ld a,(hl)
        inc hl
        and (hl)
        dec hl
        inc a
        jr z,sbk_nx             ; (none)
        call sb_hm
        pop af
        push af
        call sb_eptr
        ld a,(hl)
        and d
        ld (hl),a
        inc hl
        ld a,(hl)
        and e
        ld (hl),a
sbk_nx:
        pop af
        inc a
        cp SB_N
        jr c,sbk1
        ret
sb_stale:                       ; (sb_same's Z) IX -> a drawn entry, C = its entry: NZ when the page now holds cells of
        ld a,(ix+0)             ; it that SB_E lacks (C, IX, IY kept)
        and (ix+1)
        inc a
        ret z                   ; (none drawn)
        push bc
        push ix
        pop hl
        call sb_hm
        pop bc
        ld a,d
        or a
        ret z                   ; (no column of it held)
        ld a,e
        or a
        ret z                   ; (no row)
        ld a,c
        call sb_eptr
        ld a,(hl)
        cpl
        and d
        ld b,a
        inc hl
        ld a,(hl)
        cpl
        and e
        or b
        ret
sb_bit:                         ; A = a slab: A = 1 << it (B spent)
        ld b,a
        inc b
        ld a,80h
sbt_b:
        rlca
        djnz sbt_b
        ret
sb_x16:                         ; HL = A x 16
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ret
sb_d16:                         ; A = HL / 16 (HL < 4096)
        ld a,l
        srl h
        rra
        srl h
        rra
        srl h
        rra
        srl h
        rra
        ret
sb_max:                         ; HL = max(HL, DE), signed (DE kept)
        push hl
        or a
        sbc hl,de
        pop hl
        ret p
        ld h,d
        ld l,e
        ret
sb_min:                         ; HL = min(HL, DE), signed (DE kept)
        push hl
        or a
        sbc hl,de
        pop hl
        ret m
        ld h,d
        ld l,e
        ret

; --- the job (lv_step, ed_job RB_JOBX; the VDP idle): a command a call; a step that issues none goes on at once
x_rb_step:                      ; (F10f4: msx/liftvdp.asm lv_step, ed_job RB_JOB) the job's next command
        push ix
        push iy
        xor a                   ; (F10f4c3) RJ_WT: this step's decline only (msx/bikevdp.asm x_bk_feed)
        ld (RJ_WT),a
        call sbs_one
        pop iy
        pop ix
        ret
rj_inpmp:                       ; (F10f4c2) NZ when the pump called: its return (pmp_fed) among the stack's top
        ld hl,2                 ; 48 words above its return (a false find only waits for feed_step's call)
        add hl,sp
        ld b,48
rjip1:
        ld a,(hl)
        inc hl
        cp pmp_fed & 255
        jr nz,rjip2
        ld a,(hl)
        cp pmp_fed / 256
        jr nz,rjip2
        or a                    ; (pmp_fed / 256 is not 0: NZ)
        ret
rjip2:
        inc hl
        djnz rjip1
        xor a
        ret
sbs_one:
        ld a,(SBJ_ST)
        or a
        jr z,sbs_tile
        dec a
        jp z,sbs_pic
        cp 5
        jp c,sbs_cp             ; (2-5: the copies)
        call sb_done            ; 6: the end (its last copy done): (F8b2) the pictures' state first, then the job's end, so
        xor a                   ; that no VBL between them sees the new pictures with no job and the old state (the
        ld (ed_job),a           ; HB-F1XDJ's walk, tick 224: the slab 3 px off its drawn place in RAM)
        ld a,FAR5_BANK
        ld hl,bp_out5
        call fx_far
        call sb_job             ; (F8b7) the next job at once (the entries still to draw: the other clamp's picture)
        jp sb_region
sbs_next:
        ld hl,SBJ_ST
        inc (hl)
        xor a
        ld (SBJ_I),a
        ld (SBJ_J),a
        ld (SBJ_PH),a
        ld (SBJ_HF),a
        jr sbs_one

sbs_tile:                       ; 0: the band's cells from the tile cache, a cell's lines in the band a command
        ld a,(SBJ_I)
        ld hl,SBJ_NL
        cp (hl)
        jr nc,sbs_next
        ld e,a
        ld d,0
        ld hl,(SBJ_Y0)
        add hl,de               ; HL = the line's map line
        ld a,l
        and 15
        ld (SBJ+21),a           ; (its first line in the tile)
        ld b,a
        ld a,16
        sub b
        ld b,a
        ld a,(SBJ_NL)
        sub e
        cp b
        jr c,sbt_n
        ld a,b
sbt_n:
        ld b,a                  ; (F8b5) nor past the fold: 64 - (its line mod 64)
        ld a,(SBJ_I)
        and SB_SL-1
        neg
        add a,SB_SL
        cp b
        jr c,sbt_n2
        ld a,b
sbt_n2:
        ld (SBJ+22),a           ; (its lines)
        call sb_d16             ; A = the map row
        push af
        ld a,(SBJ_J)
        ld hl,SBJ_C0
        add a,(hl)
        add a,a
        ld c,a
        ld b,0
        pop af
        call map_word           ; DE = the cell's word
        ld a,d
        and 1
        ld d,a
        ld hl,tc_slot           ; (F10f4c2) a tile no slot holds is loaded (tc_load: R#14 and the VRAM address
        add hl,de               ; changed) by feed_step's call only, never by the pump's: the pump runs inside the
        ld a,(hl)               ; tick's streams of VRAM writes (msx/isr.asm pump), and such a load sent the rest of
        inc a                   ; a stream into the next slots' last line (the band's line 223: f10f4c2.md 1)
        jr nz,sbt_tc
        call rj_inpmp
        jr z,sbt_tc
        ld a,1                  ; (the cell again at the next call: SBJ_I and SBJ_J unchanged; F10f4c3: RJ_WT ends
        ld (RJ_WT),a            ; x_bk_feed's loop, which called a step that issued nothing again at once, here for
        ret                     ; ever: the HB-F1XDJ's m5j stopped at 72.6 s, f10f4c3.md 1)
sbt_tc:
        call tc_get             ; A = its slot
        ld c,a
        and 15                  ; SX = 16 (slot mod 16)
        rlca
        rlca
        rlca
        rlca
        ld (cmd_p),a
        ld a,c                  ; SY = 512 + 16 (slot / 16) + the first line
        and 0F0h
        ld hl,SBJ+21
        add a,(hl)
        ld (cmd_p+2),a
        ld a,2
        ld (cmd_p+3),a
        ld a,(SBJ_I)            ; DX = the scratch's x for the column (folded: lines 64 on at x + 80), DY its line
        cp SB_SL
        ld a,0
        jr c,sbt_dx
        ld a,SB_FX
sbt_dx:
        ld b,a
        ld a,(SBJ_J)
        rlca
        rlca
        rlca
        rlca
        add a,SB_SX
        add a,b
        ld (cmd_p+4),a
        ld a,(SBJ_I)
        and SB_SL-1
        add a,SB_SY&255
        ld (cmd_p+6),a
        ld a,SB_SY/256
        ld (cmd_p+7),a
        ld a,16
        ld (cmd_p+8),a
        ld a,(SBJ+22)
        ld (cmd_p+10),a
        ld a,(SBJ_J)            ; (the next column; past the last, the next lines)
        inc a
        ld hl,SBJ_NC
        cp (hl)
        jr c,sbt_j
        ld a,(SBJ_I)
        ld hl,SBJ+22
        add a,(hl)
        ld (SBJ_I),a
        xor a
sbt_j:
        ld (SBJ_J),a
        ld a,0D0h               ; (HMMM)
        jp sb_go

sbs_pic:                        ; 1: each entry's pieces meeting the band over the tiles (LMMM TIMP): those the job moves at
        ld a,(SBJ_I)            ; their wanted places, the others where they are drawn; (F8b5) folded, a second pass for
        cp SB_N                 ; the band's lines 64 on
        jr c,sbp1
        ld a,(SBJ_FD)
        or a
        jp z,sbs_next
        ld a,(SBJ_HF)
        or a
        jp nz,sbs_next
        inc a
        ld (SBJ_HF),a
        xor a
        ld (SBJ_I),a
        ld (SBJ_J),a
sbp1:
        ld c,a
        call sb_ents
        ld a,c
        call sb_bit
        ld b,a
        ld hl,SBJ_O
        and (hl)
        jr nz,sbp_nx            ; (its picture taken off: not drawn)
        ld a,(SBJ_M)
        and b
        jr z,sbp2
        push iy
        pop ix
sbp2:
        ld a,(ix+0)
        and (ix+1)
        inc a
        jr z,sbp_nx
        ld a,(SBJ_J)            ; (F10f4) the robots: the body's pieces, then the flame's (rj_pc: RJP the piece)
        call rj_pc
        jr nc,sbp_nx
        ld a,(ix+4)             ; the hit flash: each piece twice, LMMM TNOT then TOR (every opaque pixel 15)
        rlca
        jr nc,sbp_t
        ld hl,RJ_FP
        ld a,(hl)
        xor 1
        ld (hl),a
        jr z,sbp_t              ; (its second pass: then the next piece)
        call sbp_pc
        jr nc,sbp_sk
        ld a,09Ch               ; (LMMM, TNOT)
        jp sb_go
sbp_sk:                         ; (not in the band: neither pass)
        xor a
        ld (RJ_FP),a
        ld hl,SBJ_J
        inc (hl)
        jp sbs_pic
sbp_t:
        ld hl,SBJ_J
        inc (hl)
        call sbp_pc
        jp nc,sbs_pic
        ld a,(ix+4)
        rlca
        ld a,098h               ; (LMMM, TIMP)
        jp nc,sb_go
        ld a,09Ah               ; (LMMM, TOR: the flash's second pass)
        jp sb_go
sbp_pc:
        ld hl,RJP
        jp sb_piece
sbp_nx:
        ld hl,SBJ_I
        inc (hl)
        xor a
        ld (SBJ_J),a
        jp sbs_pic
rj_pc:                          ; (F10f4) IX -> an entry, A = a piece's index: RJP = that piece (the body's first, then the
        ld c,a                  ; flame's; the body 16 lines lower under a flame), C (the flag); NC when none
        ld a,(ix+4)
        and 15
        call rj_pl
        ld a,c
        cp (hl)
        jr nc,rjp_f
        ld b,0
        ld a,(ix+4)
        and 070h
        jr z,rjp_c
        ld b,16
        jr rjp_c
rjp_f:
        sub (hl)
        ld c,a
        ld a,(ix+4)
        and 070h
        ret z
        rrca
        rrca
        rrca
        rrca
        add a,8
        call rj_pl
        ld a,c
        cp (hl)
        ret nc
        ld b,0
rjp_c:
        inc hl
        ld a,c
        add a,a
        add a,c
        add a,a
        ld e,a
        ld d,0
        add hl,de
        ld de,RJP
        ld a,(hl)
        ld (de),a
        inc hl
        inc de
        ld a,(hl)
        add a,b
        ld (de),a
        inc hl
        inc de
        ld bc,4
        ldir
        scf
        ret
rj_pl:                          ; A = a picture 0-12: HL -> its pieces (their count first; DE spent)
        add a,a
        ld e,a
        ld d,0
        ld hl,rb_pcs
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ret
sb_piece:                       ; IX -> an entry, HL -> one of its pieces (dx, dy, width, height, VRAM x, line - 512): C
        ld e,(hl)               ; and cmd_p's LMMM for its part in the band's pass (x: [max(px, bx0), min(px + w, bx1)),
        inc hl                  ; y: [max(py, wy0), min(py + h, wy1))), NC when none
        ld d,0
        push hl
        ld l,(ix+0)
        ld h,(ix+1)
        add hl,de
        ld (SBT),hl             ; (px)
        pop hl
        ld e,(hl)
        inc hl
        push hl
        ld l,(ix+2)
        ld h,(ix+3)
        add hl,de
        ld (SBT+2),hl           ; (py)
        pop hl
        ld a,(hl)
        ld (SBT+4),a            ; (w)
        inc hl
        ld a,(hl)
        ld (SBT+5),a            ; (h)
        inc hl
        ld a,(hl)
        ld (SBT+6),a            ; (its VRAM x)
        inc hl
        ld a,(hl)
        push af                 ; (its line - 512)
        ld a,(SBJ_C0)
        call sb_x16
        ld (SBU),hl             ; (bx0)
        ld de,(SBT)
        call sb_max
        ld (SBU+2),hl           ; (cx0)
        ld a,(SBT+4)
        ld l,a
        ld h,0
        add hl,de
        ex de,hl
        ld a,(SBJ_C0)
        ld hl,SBJ_NC
        add a,(hl)
        call sb_x16
        call sb_min
        ld de,(SBU+2)
        or a
        sbc hl,de
        jp c,sbp_none
        jp z,sbp_none
        ld a,l
        ld (cmd_p+8),a          ; NX
        ld hl,(SBU+2)
        ld de,(SBT)
        or a
        sbc hl,de
        ld a,(SBT+6)
        add a,l
        ld (cmd_p),a            ; SX = its VRAM x + cx0 - px
        ld hl,(SBU+2)
        ld de,(SBU)
        or a
        sbc hl,de
        ld a,(SBJ_HF)
        or a
        ld a,l
        jr z,sbpx
        add a,SB_FX
sbpx:
        add a,SB_SX
        ld (cmd_p+4),a          ; DX = the scratch's x + cx0 - bx0 (+ 80 in the fold's pass)
        ld hl,(SBJ_Y0)
        ld a,(SBJ_HF)
        or a
        jr z,sbpy
        ld de,SB_SL
        add hl,de
sbpy:
        ld (SBU+6),hl           ; (wy0)
        ld de,(SBT+2)
        call sb_max
        ld (SBU+4),hl           ; (cy0)
        ld a,(SBT+5)
        ld l,a
        ld h,0
        add hl,de
        push hl                 ; (py + h)
        ld a,(SBJ_NL)
        ld l,a
        ld h,0
        ld de,(SBJ_Y0)
        add hl,de
        push hl                 ; (y0 + the band's lines)
        ld hl,(SBU+6)
        ld de,SB_SL
        add hl,de
        pop de
        call sb_min             ; (wy1)
        pop de
        call sb_min
        ld de,(SBU+4)
        or a
        sbc hl,de
        jr c,sbp_none
        jr z,sbp_none
        ld a,l
        ld (cmd_p+10),a         ; NY
        ld hl,(SBU+4)
        ld de,(SBT+2)
        or a
        sbc hl,de               ; (cy0 - py)
        pop af                  ; (F10f4) its line: 0-31 page 0's, 128 + l page 1's 256 + l
        ld e,a
        ld d,0
        bit 7,a
        jr z,sbpsy
        res 7,e
        inc d
sbpsy:
        add hl,de
        ld (cmd_p+2),hl         ; SY
        ld hl,(SBU+4)
        ld de,(SBU+6)
        or a
        sbc hl,de
        ld a,l
        add a,SB_SY&255
        ld (cmd_p+6),a          ; DY = the scratch's line
        ld a,SB_SY/256
        ld (cmd_p+7),a
        scf
        ret
sbp_none:
        pop af
        or a
        ret

sbs_cp:                         ; 2-5 (A = 1-4): the band's halves onto the V9938's page being built (2, 3), then onto
        dec a                   ; the page shown (4, 5); a second half only when folded
        ld c,a
        and 1
        ld (SBJ_HF),a
        jr z,sbcp1
        ld a,(SBJ_FD)
        or a
        jp z,sbs_next
sbcp1:
        ld a,c
        cp 2
        jr nc,sbs_cp0
sbs_cp1:                        ; the page being built (none while its build is parked before the half's lines: bp_skip's
        ld a,(SBJ_PH)           ; test; its bands to come copy them from the page shown)
        or a
        jr nz,sbc1x
        inc a
        ld (SBJ_PH),a
        ld a,(bp_pk)
        or a
        jr z,sbc1g
        call sb_half
        ld a,e
        add a,d
        jr nc,sbc1k
        jr nz,sbc1g
sbc1k:
        ld a,(bp_sv+6)
        ld hl,bp_sv+10
        add a,(hl)
        ld b,a
        ld a,e
        cp b
        jp nc,sbs_next
sbc1g:
        ld c,1
        call sb_gc
sbc1x:
        call sb_vmcp            ; (NC: a part issued, more to come; C: its last part issued: the next step at the
        ret nc                  ; next call, the VDP idle again)
        jr sbs_adv
sbs_cp0:                        ; the page shown
        ld a,(SBJ_PH)
        or a
        jr nz,sbc0x
        inc a
        ld (SBJ_PH),a
        ld c,0
        call sb_gc
sbc0x:
        call sb_vmcp
        ret nc
sbs_adv:
        ld hl,SBJ_ST
        inc (hl)
        xor a
        ld (SBJ_PH),a
        ret
sb_half:                        ; (F8b5) E = the half SBJ_HF's first page line (low byte), D = its lines
        ld a,(SBJ_NL)
        ld d,a
        ld a,(SBJ_Y0)
        ld e,a
        ld a,(SBJ_HF)
        or a
        jr nz,sbh1
        ld a,d
        cp SB_SL+1
        ret c
        ld d,SB_SL
        ret
sbh1:
        ld a,e
        add a,SB_SL
        ld e,a
        ld a,d
        sub SB_SL
        ld d,a
        ret
sb_vmcp:
        ld a,FAR5_BANK
        ld hl,vm_copy5
        jp fx_far
sb_gc:                          ; C = the page (0 shown, 1 being built): gc_* for the band's copy
        xor a
        ld (gc_dir),a
        ld (gn_part),a
        ld (vm_vp),a
        ld a,c
        ld (gc_pg),a
        ld hl,(SBJ_X0)
        ld (gc_x),hl
        call sb_half
        ld a,e
        ld (gc_y),a
        ld a,d
        ld (gc_h),a
        ld a,(SBJ_W)
        ld (gc_w),a
        ld a,(SBJ_C0)
        call sb_x16
        ex de,hl
        ld hl,(SBJ_X0)
        or a
        sbc hl,de
        ld a,(SBJ_HF)
        or a
        ld a,l
        jr z,sbgc1
        add a,SB_FX
sbgc1:
        add a,SB_SX
        ld (gc_ox),a
        ld hl,SB_SY
        ld (gc_oy),hl
        ret
sb_go:                          ; A = the command: cmd_p's other bytes, then issued
        ld (cmd_p+14),a
        xor a
        ld (cmd_p+1),a
        ld (cmd_p+5),a
        ld (cmd_p+9),a
        ld (cmd_p+11),a
        ld (cmd_p+12),a
        ld (cmd_p+13),a
        ld hl,cmd_p
        jp vdp_cmd_go
        include "rbf23.inc"     ; (F10f4c) the fight's hand-over and uploads
