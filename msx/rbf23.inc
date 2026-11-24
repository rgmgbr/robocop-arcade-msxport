; msx/rbf23.inc (F10f4c; included by msx/rbjob.inc in FAR23 under RBV): the parts of msx/b5rob.inc that FAR26 has no
; room for, called through fx_far (msx/equ.inc rf_hand23, rf_load23): the slab job's hand-over at the fight's set-up's last step,
; and the robots' pictures uploaded into their homes at a job's start; (RD5c) item D's boxes repaired in every union
; --- (22, the set-up's last step; the slab job idle: ed_job 0) the slab job stopped, its pictures both pages' records
x_rf_hand:
        ld a,1
        ld (RF_OFF),a
        ld de,rf_r0
        call rf_hcv
        ld de,rf_r1
        call rf_hcv
        ld a,0FFh
        ld (rf_hk),a
        ld (rf_hk+1),a
        ld hl,RF_AH
        ld b,16
rfh1:
        ld (hl),0
        inc hl
        djnz rfh1
        xor a
        ld (RF_AMX),a
        ld (rf_nf),a
        ld (rf_nf+1),a
        ret
rf_hcv:                         ; DE -> a page's records: SB_D's, the map x less 1280 (none: 8000h)
        ld hl,RF_SBD
        ld b,RF_N
rfc1:
        push bc
        ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
        ld a,b
        and c
        inc a
        jr nz,rfc2
        ld bc,08000h+RF_CAMX-256
rfc2:
        push hl
        ld hl,256-RF_CAMX
        add hl,bc
        ex de,hl
        ld (hl),e
        inc hl
        ld (hl),d
        inc hl
        ex de,hl
        pop hl
        ld bc,3
        ldir
        pop bc
        djnz rfc1
        ret

; --- each robot's picture into its home (no job under way): the blob RBF's rows by the CPU
x_rf_load:
        xor a
rfl1:
        push af
        ld hl,rf_rj
        call rf_e23
        ld a,(ix+1)
        cp 080h
        jr z,rfl9
        ld a,(ix+4)             ; the picture: a flame's 8 + f, else the pose
        and 070h
        jr z,rfl2
        rrca
        rrca
        rrca
        rrca
        add a,8
        jr rfl3
rfl2:
        ld a,(ix+4)
        and 15
rfl3:
        ld c,a
        pop af
        push af
        ld e,a
        ld d,0
        ld hl,rf_hk
        add hl,de
        ld a,(hl)
        cp c
        jr z,rfl9
        ld (hl),c
        pop af
        push af
        call rf_up1
rfl9:
        pop af
        inc a
        cp RF_N
        jr c,rfl1
        ret
rf_off:    dw 0,512,1024,1536,2048,2560,3072,3584,4096,4608,5376,6144,6912
rf_up1:                         ; A = a robot, C = a picture: its rows into the robot's home (row r: strip r / 8)
        ld b,a
        push bc
        ld l,c
        ld h,0
        add hl,hl
        ld de,rf_off
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld hl,08000h
        add hl,de               ; HL -> its row 0 in RBF
        pop bc
        ld a,c
        cp 9
        ld c,32
        jr c,k5ru1
        ld c,48
k5ru1:
        ld a,(sh_8)
        push af
        push hl
        push bc
        ld a,RBF_BANK
        call map8
        pop bc
        pop hl
        ld e,0
k5ru2:
        push bc
        push hl
        push de
        ld a,e                  ; the VRAM address: (home line + r mod 8) x 128 + (home x + 32 (r / 8)) / 2
        and 7
        ld h,a
        ld l,0
        srl h
        rr l
        ld a,e
        and 0F8h
        add a,a
        or l
        ld l,a
        ld de,(256+RF_H0L)*128+RF_H0X/2
        ld a,b
        or a
        jr z,ru3
        ld de,(256+RF_H1L)*128+RF_H1X/2
ru3:
        add hl,de
        ld a,h
        rlca
        rlca
        and 3
        ld d,a
        ld a,h
        and 03Fh
        ld h,a
        ld a,d
        call vram_ati
        pop de
        pop hl
        ld b,16
        ld c,VDP_DATA
        call outi_b
        pop bc
        inc e
        ld a,e
        cp c
        jr c,k5ru2
        pop af
        jp map8

rf_e23:                         ; HL -> records, A = a robot: IX -> its record (DE spent; b5rob.inc rf_ent's)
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

; --- (RD5c; msx/boss5.asm b5_dfix, the job's step 3 after vf_sync) item D's boxes repaired in each union of the job,
; rf_x ($2D's, then each robot's; x0 FFh none; x0, x1, y0, y1 inclusive, view lines): x_pv_fix with last_cmd an HMMM
; of that union, the hidden page onto itself, never issued (the box's cache takes the new picture under the projectile,
; and the projectile is drawn over it). b5_dfix repaired $2D's union only: a projectile's copy left out of the hidden
; page (x_vf_hcopy) or restored over (step 4) in a robot's union stayed missing after the flip (the turbo R's three
; glitches in m5j at 58.2, 59.9 and 60.2 s: build/archive/m2/f10/rd5c.md)
x_rf_dfix:
        ld hl,rf_xb             ; (BM3d) the bursts' unions, then rf_x's
        ld b,DBM_N
        call rdx1
        ld hl,rf_x
        ld b,RF_XN
rdx1:
        ld a,(hl)
        cp 0FFh
        jr z,rdx2
        push bc
        push hl
        ld (last_cmd),a
        ld (last_cmd+4),a
        ld c,a
        inc hl
        ld a,(hl)
        sub c
        inc a
        ld (last_cmd+8),a       ; its width (0: 256)
        inc hl
        ld c,(hl)
        inc hl
        ld a,(hl)
        sub c
        inc a
        ld (last_cmd+10),a      ; its lines
        ld a,c
        add a,VIEW_Y            ; its first page line (B5_R23)
        ld (last_cmd+2),a
        ld (last_cmd+6),a
        call rdx_go
        pop hl
        pop bc
rdx2:
        inc hl
        inc hl
        inc hl
        inc hl
        djnz rdx1
        ret
rdx_go:
        ld a,(pv_due)           ; (none of D's boxes on the pages)
        rla
        ret nc
        ld a,(d_page)           ; the hidden page (vf_hp)
        xor 1
        ld (last_cmd+3),a
        ld (last_cmd+7),a
        xor a
        ld (last_cmd+1),a
        ld (last_cmd+5),a
        ld (last_cmd+9),a
        ld (last_cmd+11),a
        ld (last_cmd+12),a
        ld (last_cmd+13),a
        ld a,0D0h
        ld (last_cmd+14),a
        ld hl,(last_cmd+6)
        ld (pv_dy0),hl
        ld hl,pv_due
        set 5,(hl)
        ld a,(sh_8)
        push af
        ld hl,pv_fix4
        call f4_keep
        pop af
        call map8
        ld hl,pv_due
        res 5,(hl)
        jp vdp_wait
