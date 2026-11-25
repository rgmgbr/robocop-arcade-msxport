; msx/b5rob.inc (F10f4c; included by msx/boss5.asm under RBV): map 5's dome robots drawn by $2D's page-flip job
; through the fight (build/archive/m2/f10/f10f4b.md 2, f10f4c.md). Until the set-up's last step (22: the page shown
; copied onto the other one) the slab job (msx/rbjob.inc) draws them; that step stops it (RJ_OFF) with its last
; pictures (SB_D) as both pages' records, so the job's first two flips take them off. From then on:
; - b5_want takes each robot's picture from its block (rf_wk: sb_kind's rules) as the job's record; a job runs when
;   $2D's or a robot's differs from the page shown's;
; - each robot's picture is uploaded by the CPU, when it changes and no job runs, into its home (rf_load: the blob
;   RBF, tools/msxrobotf.py): robot 0 page 1's lines 24-31 x 32-223, robot 1 lines 246-253 x 0-191, 6 strips of
;   32 x 8 (the fight's free shelves: f10f4b.md 2, checked against boss5_tab.inc's strips);
; - the job, on the hidden page: $2D's union from the band (1), each robot's union (its boxes on both pages and the
;   job's, sides even) from the tiles (4: a cell a call, tc_get; a tile not cached waits for feed_step), the robots'
;   strips (5: LMMM TIMP, the hit flash TNOT then TOR), $2D's strips (2), then the sync and the flip (3). The robots
;   go under $2D, robot 0 under robot 1, as checkframe's model draws them (I: the arcade's order not traced);
; - vf_sync copies the other objects' rectangles from the page shown outside every union (rf_vsr);
; - $2D is left out of a job when its picture is the job's on both pages and no robot's union meets its union;
; - the counters: RJ_AH (the flips that showed a robot, by the ticks from the job's start to the flip: 0-7 and over),
;   RJ_AMX the largest, rf_nf the flips.
        include "rbfight.inc"
        if (RF_A_END > B5J) | (RF_B != B5J_END) | (RF_B_END > B5O) | (RF_CAMX != B5_CAMX) | (RF_B5S != b5_set)
        error "msx/b5rob.inc: the robots' fight RAM meets B5J or B5O"
        endif
RF_OX:     equ en_x-en_type     ; a block's fields
RF_OY:     equ en_y-en_type
RF_OFR:    equ en_frame-en_type
RF_ODE:    equ en_dead-en_type
RF_OHI:    equ en_hid-en_type
RF_OFL:    equ en_flash-en_type
RF_OF1:    equ en_f1e-en_type
RF_VY1:    equ B5_R23+PLAY_H-1  ; the view's last page line

; --- (22, the set-up's last step; the slab job idle) and (a job's start): msx/rbf23.inc's, in FAR23
rf_hand:
        ld a,FAR23_BANK
        ld hl,rf_hand23
        call fx_far
        ld a,FAR27_BANK         ; (BM3d) the walk's bursts drawn: both pages' records (msx/far27.asm bf_hand)
        ld hl,bf_hand27
        jp fx_far
rf_bfl:                         ; (BM3d) C = a page: its bursts' poses the job's (msx/far27.asm bf_flip)
        ld a,FAR27_BANK
        ld hl,bf_flip27
        jp fx_far
rf_bdr:                         ; (6, BM3d) the bursts' poses after the robots' strips, one a call (msx/far27.asm bf_draw)
        ld a,FAR27_BANK
        ld hl,bf_draw27
        call fx_far
        ld a,098h               ; LMMM TIMP
        jp nz,b5_go
        ld a,2
        ld (ex_job),a
        jp bf2
rf_load:
        ld a,FAR23_BANK
        ld hl,rf_load23
        jp fx_far

rf_ent:                         ; HL -> records, A = a robot: IX -> its record (DE spent)
        ld e,a
        add a,a
        add a,a
        add a,e
        ld e,a
        ld d,0
        add hl,de
        push hl
        pop ix
        ret
rf_set1:                        ; A = a page: its robots' records the job's
        ld de,rf_r0
        or a
        jr z,rfs1
        ld de,rf_r1
rfs1:
        ld hl,rf_rj
        ld bc,5*RF_N
        ldir
        ret

; --- (b5_want) the robots' job records from their blocks (sb_kind's: live, not dying, not hidden, a pose 1-9)
rf_wk:
        xor a
rfw1:
        push af
        ld hl,rf_rj
        call rf_ent
        ld (ix+0),0
        ld (ix+1),080h
        pop af
        push af
        ld e,a
        ld d,0
        ld hl,RF_ON
        add hl,de
        ld b,(hl)
        ld iy,RF_BLK
        or a
        jr z,rfw2
        ld de,RF_SL
        add iy,de
rfw2:
        inc b
        dec b
        jr z,rfw9
        ld a,(iy+RF_ODE)
        or (iy+RF_OHI)
        jr nz,rfw9
        ld a,(iy+RF_OFR)
        dec a
        cp 9
        jr nc,rfw9
        ld c,a
        ld de,-32-256
        ld a,(iy+RF_OF1)
        or a
        jr z,rfw3
        sub 9
        cp 4
        jr nc,rfw9
        inc a
        add a,a
        add a,a
        add a,a
        add a,a
        or c
        ld c,a
        ld de,-48-256
rfw3:
        ld a,(iy+RF_OFL)
        or a
        jr z,rfw4
        set 7,c
rfw4:
        ld (ix+4),c
        ld l,(iy+RF_OY)
        ld h,(iy+RF_OY+1)
        add hl,de
        ld (ix+2),l
        ld (ix+3),h
        ld l,(iy+RF_OX)
        ld h,(iy+RF_OX+1)
        ld de,-16-B5_CAMX
        add hl,de
        ld (ix+0),l
        ld (ix+1),h
rfw9:
        pop af
        inc a
        cp RF_N
        jp c,rfw1
        ret
rf_cmp:                         ; NZ when a robot's job record differs from the page shown's
        ld a,(d_page)
        ld hl,rf_r0
        or a
        jr z,rcm1
        ld hl,rf_r1
rcm1:
        ld de,rf_rj
        ld b,5*RF_N
rcm2:
        ld a,(de)
        cp (hl)
        ret nz
        inc hl
        inc de
        djnz rcm2
        ret

; --- (bw_go, $2D's union taken: b5_ux its first x or FFh, b5_uw its last) the robots' unions, the job or none
rf_go:
        push ix
        push iy
        call rg0
        pop iy
        pop ix
        ret
rg0:
        ld a,(b5_ux)
        cp 0FFh
        jr z,rg1
        ld c,a
        ld a,(b5_uw)
        sub c
        inc a
        ld (b5_uw),a
rg1:
        call rf_uni
        call rf_d2q
        call rf_x0
        jr nz,rg2
        ld c,0                  ; (BM3d) the bursts' records too
        call rf_bfl
        ld c,1
        call rf_bfl
        xor a                   ; (none in view on either page: both pages' records the job's)
        call b5_set1
        xor a
        call rf_set1
        ld a,1
        call b5_set1
        ld a,1
        jp rf_set1
rg2:
        call rf_load
        ld a,(RF_TK)
        ld (rf_t0),a
        ld b,0                  ; $2D's strips (none when it is left out)
        ld a,(b5_ux)
        cp 0FFh
        jr z,rg3
        ld hl,(b5_rj)
        ld a,h
        or l
        jr z,rg3
        ld a,(b5_rj+2)
        dec a
        add a,a
        ld e,a
        ld d,0
        ld hl,b5_sb
        add hl,de
        ld a,(hl)
        inc hl
        ld b,(hl)
rg3:
        ld (b5_jk),a
        add a,b
        ld (b5_jn),a
        xor a
        ld (b5_jf),a
        inc a
        ld (vf_job),a
        ld (ex_job),a
        ret

rf_box:                         ; IX -> a record: B, C = its first and last page x, D, E its first and last page line
        ld a,(ix+1)             ; within the view; C (the flag): none, or none of it in view
        cp 080h
        scf
        ret z
        ld l,(ix+0)
        ld h,a
        ld de,31
        add hl,de
        bit 7,h
        scf
        ret nz
        ld c,255
        ld a,h
        or a
        jr nz,rfb1
        ld c,l
rfb1:
        ld b,0
        ld a,(ix+1)
        bit 7,a
        jr nz,rfb2
        or a
        scf
        ret nz
        ld b,(ix+0)
rfb2:
        ld a,(ix+4)
        and 070h
        ld de,31
        jr z,rfb3
        ld de,47
rfb3:
        ld l,(ix+2)
        ld h,(ix+3)
        push hl
        add hl,de               ; its last line
        ld a,h
        or a
        jr nz,rfb4
        ld a,l
        cp B5_R23
        jr c,rfb_n
        cp RF_VY1+1
        jr c,rfb5
rfb4c:
        ld a,RF_VY1
        jr rfb5
rfb4:
        bit 7,h
        jr z,rfb4c
rfb_n:
        pop hl
        scf
        ret
rfb5:
        ld e,a
        pop hl                  ; its first line
        ld a,h
        or a
        jr nz,rfb6
        ld a,l
        cp B5_R23
        jr nc,rfb7
rfb6a:
        ld a,B5_R23
        jr rfb7
rfb6:
        bit 7,h
        jr nz,rfb6a
        scf
        ret
rfb7:
        ld d,a
        ld a,e
        cp d
        ret

rf_uni:                         ; each robot's union: its boxes on both pages and the job's, sides even (view lines)
        xor a
rfu1:
        push af
        add a,a
        add a,a
        ld e,a
        ld d,0
        ld iy,rf_x+4
        add iy,de
        ld (iy+0),0FFh
        ld (iy+1),0
        ld (iy+2),0FFh
        ld (iy+3),0
        pop af
        push af
        ld hl,rf_r0
        call rf_ubx
        pop af
        push af
        ld hl,rf_r1
        call rf_ubx
        pop af
        push af
        ld hl,rf_rj
        call rf_ubx
        ld a,(iy+0)
        cp 0FFh
        jr z,rfu2
        and 0FEh
        ld (iy+0),a
        ld a,(iy+1)
        or 1
        ld (iy+1),a
        ld a,(iy+2)
        sub B5_R23
        ld (iy+2),a
        ld a,(iy+3)
        sub B5_R23
        ld (iy+3),a
rfu2:
        pop af
        inc a
        cp RF_N
        jr c,rfu1
        ld a,FAR27_BANK         ; (BM3d) the bursts' unions (rf_xb)
        ld hl,bf_uni27
        jp fx_far
rf_ubx:                         ; HL -> records, A = a robot, IY -> its union (page lines): its box into it
        call rf_ent
        call rf_box
        ret c
        ld a,b
        cp (iy+0)
        jr nc,rfx1
        ld (iy+0),a
rfx1:
        ld a,c
        cp (iy+1)
        jr c,rfx2
        ld (iy+1),a
rfx2:
        ld a,d
        cp (iy+2)
        jr nc,rfx3
        ld (iy+2),a
rfx3:
        ld a,e
        cp (iy+3)
        ret c
        ld (iy+3),a
        ret

rf_d2q:                         ; $2D left out (b5_ux FFh) when its picture is the job's on both pages and no robot's
        ld a,(b5_ux)            ; union meets its union
        cp 0FFh
        ret z
        ld hl,b5_r0
        ld de,b5_rj
        call rf_c5
        ret nz
        ld hl,b5_r1
        ld de,b5_rj
        call rf_c5
        ret nz
        ld iy,rf_x+4
        ld b,RF_N
        call rfdq1
        ret nc
        ld iy,rf_xb             ; (BM3d) the bursts' unions too
        ld b,DBM_N
        call rfdq1
        ret nc
        ld a,0FFh
        ld (b5_ux),a
        ret
rfdq1:
        ld a,(iy+0)
        cp 0FFh
        jr z,rfdq2
        ld a,(iy+1)
        ld hl,b5_ux
        cp (hl)
        jr c,rfdq2
        ld a,(b5_ux)
        ld c,a
        ld a,(b5_uw)
        add a,c
        dec a
        cp (iy+0)
        jr c,rfdq2
        ld a,(iy+3)
        cp B5_TOP-B5_R23
        jr c,rfdq2
        ld a,B5_TOP-B5_R23+B5_LINES-1
        cp (iy+2)
        ret nc
rfdq2:
        ld de,4
        add iy,de
        djnz rfdq1
        scf
        ret
rf_c5:                          ; Z when the 5 bytes at HL and DE are alike
        ld b,5
rc51:
        ld a,(de)
        cp (hl)
        ret nz
        inc hl
        inc de
        djnz rc51
        ret

rf_x0:                          ; rf_x's first ($2D's union), then the bounding box of every union into vf_u*: NZ when any
        ld hl,rf_x
        ld a,(b5_ux)
        ld (hl),a
        cp 0FFh
        jr z,rx1
        inc hl
        ld c,a
        ld a,(b5_uw)
        add a,c
        dec a
        ld (hl),a
        inc hl
        ld (hl),B5_TOP-B5_R23
        inc hl
        ld (hl),B5_TOP-B5_R23+B5_LINES-1
rx1:
        ld bc,0FF00h
        ld de,0FF00h
        ld hl,rf_xb             ; (BM3d) the bursts' unions, then rf_x's
        ld a,DBM_N
        call rx2
        ld hl,rf_x
        ld a,RF_XN
        call rx2
        ld a,b
        cp 0FFh
        ret z
        ld (vf_ux),a
        ld a,c
        sub b
        inc a
        jr nz,rx9
        dec a
rx9:
        ld (vf_uw),a
        ld a,d
        add a,B5_R23
        ld (vf_uy),a
        ld a,e
        sub d
        inc a
        ld (vf_uh),a
        or 1
        ret
rx2:
        push af
        ld a,(hl)
        cp 0FFh
        jr z,rx7
        cp b
        jr nc,rx3
        ld b,a
rx3:
        inc hl
        ld a,(hl)
        cp c
        jr c,rx4
        ld c,a
rx4:
        inc hl
        ld a,(hl)
        cp d
        jr nc,rx5
        ld d,a
rx5:
        inc hl
        ld a,(hl)
        cp e
        jr c,rx6
        ld e,a
rx6:
        inc hl
        jr rx8
rx7:
        inc hl
        inc hl
        inc hl
        inc hl
rx8:
        pop af
        dec a
        jr nz,rx2
        ret

; --- (4) each robot's union on the hidden page from the tiles, a cell a call (a tile no slot holds: from feed_step only)
rf_rest:
        ld a,(rf_jr)
        cp RF_N+DBM_N
        jp nc,rfq_end
        ld iy,rf_x+4
        sub RF_N                ; (BM3d) then the bursts' unions (rf_xb)
        jr c,rfq0
        ld iy,rf_xb
        jr rfq0b
rfq0:
        add a,RF_N
rfq0b:
        add a,a
        add a,a
        ld e,a
        ld d,0
        add iy,de
        ld a,(iy+0)
        cp 0FFh
        jp z,rfq_nx
        ld a,(rf_cr)
        cp 0FFh
        jr nz,rfq1
        ld a,(iy+2)
        add a,B5_R23
        and 0F0h
        ld (rf_cr),a
        ld a,(iy+0)
        and 0F0h
        ld (rf_cc),a
rfq1:
        ld a,(rf_cc)            ; its tile: map row R, column 80 + C
        rrca
        rrca
        rrca
        add a,2*(B5_CAMX-256)/16
        ld c,a
        ld b,0
        ld a,(rf_cr)
        rrca
        rrca
        rrca
        rrca
        call map_word
        ld a,d
        and 1
        ld d,a
        ld hl,tc_slot
        add hl,de
        ld a,(hl)
        inc a
        jr nz,rfq1a
        ld a,(rf_pmp)           ; (not cached: loaded by feed_step's call)
        or a
        ret nz
rfq1a:
        call tc_get
        ld e,a                  ; E = its slot
        ld a,(rf_cc)            ; the part: x max(x0, 16 C) to min(x1, 16 C + 15)
        ld b,a
        ld a,(iy+0)
        cp b
        jr nc,rfq2
        ld a,b
rfq2:
        ld (cmd_p+4),a
        ld d,a
        and 15
        ld b,a
        ld a,e
        rlca
        rlca
        rlca
        rlca
        and 0F0h
        or b
        ld (cmd_p),a
        ld a,(rf_cc)
        or 15
        ld b,a
        ld a,(iy+1)
        cp b
        jr c,rfq3
        ld a,b
rfq3:
        sub d
        inc a
        ld (cmd_p+8),a
        ld a,(rf_cr)            ; lines max(y0, 16 R) to min(y1, 16 R + 15)
        ld b,a
        ld a,(iy+2)
        add a,B5_R23
        cp b
        jr nc,rfq4
        ld a,b
rfq4:
        ld (cmd_p+6),a
        ld d,a
        and 15
        ld b,a
        ld a,e
        and 0F0h
        or b
        ld (cmd_p+2),a
        ld a,2
        ld (cmd_p+3),a
        ld a,(rf_cr)
        or 15
        ld b,a
        ld a,(iy+3)
        add a,B5_R23
        cp b
        jr c,rfq5
        ld a,b
rfq5:
        sub d
        inc a
        ld (cmd_p+10),a
        call vf_hp
        ld (cmd_p+7),a
        ld a,(rf_cc)            ; the next cell: the next column, else the next row's first, else the next robot
        add a,16
        jr c,rfq6
        ld b,a
        ld a,(iy+1)
        cp b
        jr c,rfq6
        ld a,b
        ld (rf_cc),a
        jr rfq_go
rfq6:
        ld a,(iy+0)
        and 0F0h
        ld (rf_cc),a
        ld a,(rf_cr)
        add a,16
        jr c,rfq7
        ld b,a
        ld a,(iy+3)
        add a,B5_R23
        cp b
        jr c,rfq7
        ld a,b
        ld (rf_cr),a
        jr rfq_go
rfq7:
        ld hl,rf_jr
        inc (hl)
        ld a,0FFh
        ld (rf_cr),a
rfq_go:
        ld a,0D0h
        jp b5_go
rfq_nx:
        ld hl,rf_jr
        inc (hl)
        jp rf_rest
rfq_end:
        ld a,5
        ld (ex_job),a
        xor a
        ld (rf_jr),a
        ld (rf_js),a
        ld (rf_jf),a
; --- (5) each robot's strips from its home onto the hidden page, cut to the page and the view
rf_draw:
        ld a,(rf_jr)
        cp RF_N
        jp nc,rfd_end
        ld hl,rf_rj
        call rf_ent
        ld a,(ix+1)
        cp 080h
        jp z,rfd_nx
        ld a,(ix+4)
        and 070h
        ld b,4
        jr z,rfd1
        ld b,6
rfd1:
        ld a,(rf_js)
        cp b
        jp nc,rfd_nx
        ld l,(ix+0)             ; x: [max(px, 0), min(px + 31, 255)], SX's offset max(-px, 0)
        ld h,(ix+1)
        ld de,31
        add hl,de
        bit 7,h
        jp nz,rfd_nx
        ld c,255
        ld a,h
        or a
        jr nz,rfd2
        ld c,l
rfd2:
        ld b,0
        ld e,0
        ld a,(ix+1)
        bit 7,a
        jr z,rfd3
        ld a,(ix+0)
        neg
        ld e,a
        jr rfd4
rfd3:
        or a
        jp nz,rfd_nx
        ld b,(ix+0)
rfd4:
        ld a,b
        ld (cmd_p+4),a
        ld a,c
        sub b
        inc a
        ld (cmd_p+8),a
        ld a,(rf_js)
        rrca
        rrca
        rrca
        add a,e
        ld e,a
        ld a,(rf_jr)
        or a
        ld a,RF_H0X
        jr z,rfd5
        ld a,RF_H1X
rfd5:
        add a,e
        ld (cmd_p),a
        ld a,(rf_js)            ; lines: the strip's top py + 8 s, [max(top, 34), min(top + 7, 233)]
        add a,a
        add a,a
        add a,a
        ld e,a
        ld d,0
        ld l,(ix+2)
        ld h,(ix+3)
        add hl,de
        push hl
        ld de,7
        add hl,de
        ld a,h
        or a
        jr nz,rfd6
        ld a,l
        cp B5_R23
        jr c,rfd_skp
        cp RF_VY1+1
        jr c,rfd7
rfd6c:
        ld a,RF_VY1
        jr rfd7
rfd6:
        bit 7,h
        jr z,rfd6c
rfd_skp:
        pop hl
        jr rfd_ns
rfd7:
        ld c,a
        pop hl
        ld e,0
        ld a,h
        or a
        jr z,rfd9
        bit 7,h
        jr z,rfd_ns              ; (its top past line 255: below the view)
        jr rfd8
rfd9:
        ld a,l
        cp B5_R23
        jr nc,rfd10
rfd8:
        ld a,B5_R23
        sub l
        ld e,a
        ld a,B5_R23
rfd10:
        ld b,a
        ld a,c
        cp b
        jr c,rfd_ns
        sub b
        inc a
        ld (cmd_p+10),a
        ld a,b
        ld (cmd_p+6),a
        ld a,(rf_jr)
        or a
        ld a,RF_H0L
        jr z,rfd11
        ld a,RF_H1L
rfd11:
        add a,e
        ld (cmd_p+2),a
        ld a,1
        ld (cmd_p+3),a
        call vf_hp
        ld (cmd_p+7),a
        ld a,(ix+4)
        rla
        ld a,098h               ; LMMM TIMP
        jr nc,rfd_s1
        ld hl,rf_jf             ; (the flash: TNOT, then TOR)
        ld a,(hl)
        xor 1
        ld (hl),a
        ld a,09Ch
        jp nz,b5_go
        ld a,09Ah
rfd_s1:
        ld hl,rf_js
        inc (hl)
        jp b5_go
rfd_ns:
        ld hl,rf_js
        inc (hl)
        xor a
        ld (rf_jf),a
        jp rf_draw
rfd_nx:
        ld hl,rf_jr
        inc (hl)
        xor a
        ld (rf_js),a
        ld (rf_jf),a
        jp rf_draw
rfd_end:
        xor a                   ; (BM3d) then the bursts' poses (6)
        ld (rf_jr),a
        ld a,6
        ld (ex_job),a
        jp rf_bdr

; --- (bf3) A = the page just drawn: its robots' records the job's; the counters
rf_flip:
        push af
        ld c,a                  ; (BM3d) the bursts' poses of that page the job's
        call rf_bfl
        pop af
        call rf_set1
        ld hl,rf_rj
        ld b,RF_N
rff1:
        inc hl
        ld a,(hl)
        cp 080h
        jr nz,rff2
        inc hl
        inc hl
        inc hl
        inc hl
        djnz rff1
        ret                     ; (no robot shown)
rff2:
        ld hl,(rf_nf)
        inc hl
        ld (rf_nf),hl
        ld a,(RF_TK)
        ld hl,rf_t0
        sub (hl)
        ld hl,RF_AMX
        cp (hl)
        jr c,rff3
        ld (hl),a
rff3:
        cp 7
        jr c,rff4
        ld a,7
rff4:
        add a,a
        ld e,a
        ld d,0
        ld hl,RF_AH
        add hl,de
        inc (hl)
        ret nz
        inc hl
        inc (hl)
        ret

; --- (vf_sync's vs_rect) B, C, D, E (view lines): its parts outside every exclusion (rf_x), each copied (vs_part)
rf_vsr:
        ld iy,rf_xb             ; (BM3d) the bursts' unions, then rf_x's
vsx0:
        push iy
        pop hl
        push de
        ld de,rf_xb+4*DBM_N
        or a
        sbc hl,de
        jr nz,vsx0a
        ld iy,rf_x
vsx0a:
        push iy
        pop hl
        ld de,rf_x+4*RF_XN
        or a
        sbc hl,de
        pop de
        jp nc,vs_part
        ld a,(iy+0)
        cp 0FFh
        jr z,vsx_n
        ld a,c
        cp (iy+0)
        jr c,vsx_n
        ld a,(iy+1)
        cp b
        jr c,vsx_n
        ld a,e
        cp (iy+2)
        jr c,vsx_n
        ld a,(iy+3)
        cp d
        jr c,vsx_n
        push bc
        push de
        ld a,(iy+2)             ; above it
        cp d
        jr z,vsx1
        jr c,vsx1
        dec a
        ld e,a
        call vsx_c
        pop de
        push de
vsx1:
        ld a,(iy+3)             ; below it
        cp e
        jr nc,vsx2
        inc a
        ld d,a
        call vsx_c
        pop de
        push de
vsx2:
        ld a,(iy+2)             ; its lines: left of it, right of it
        cp d
        jr c,vsx3
        ld d,a
vsx3:
        ld a,(iy+3)
        cp e
        jr nc,vsx4
        ld e,a
vsx4:
        ld a,(iy+0)
        cp b
        jr z,vsx5
        jr c,vsx5
        push bc
        dec a
        ld c,a
        call vsx_c
        pop bc
vsx5:
        ld a,(iy+1)
        cp c
        jr nc,vsx6
        inc a
        ld b,a
        call vsx_c
vsx6:
        pop de
        pop bc
        ret
vsx_n:
        inc iy
        inc iy
        inc iy
        inc iy
        jp vsx0
vsx_c:                          ; the part B-E, cut by the next exclusions (IY, BC, DE kept)
        push iy
        push bc
        push de
        inc iy
        inc iy
        inc iy
        inc iy
        call vsx0
        pop de
        pop bc
        pop iy
        ret
