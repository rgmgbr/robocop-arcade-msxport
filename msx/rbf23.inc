; msx/rbf23.inc (F10f4c; included by msx/rbjob.inc in FAR23 under RBV): the parts of msx/b5rob.inc that FAR26 has no
; room for, called through fx_far (msx/equ.inc rf_hand23, rf_load23): the slab job's hand-over at the fight's set-up's last step,
; and the robots' pictures uploaded into their homes at a job's start
; --- (22, the set-up's last step; the slab job idle: ed_job 0) the slab job stopped, its pictures both pages' records
x_rf_hand:
        call rf_flu             ; (RD5a) the tiles of the sync's list out of the cache, RF_PS held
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
rf_flu:                         ; (RD5a) slots 0 to RF_PS holding a tile whose tc_slot entry is the sync's list (vf_dn,
        ld c,0                  ; VF_DL: msx/b5rob.inc rf_rest): emptied, tc_tile only (the entry is the list's); RF_PS
rfu9a:                           ; held empty (its tile's entry cleared when not the list's)
        ld b,0
        ld hl,tc_tile
        add hl,bc
        add hl,bc
        ld e,(hl)
        inc hl
        ld d,(hl)
        push hl
        ld hl,tc_slot-vf_dn
        add hl,de
        ld a,h
        or a
        jr nz,rfu9b
        ld a,l
        cp 4*VF_DN+1
        jr nc,rfu9b
        pop hl
        ld (hl),0FFh
        dec hl
        ld (hl),0FFh
        jr rfu9c
rfu9b:
        pop hl
        ld a,c
        cp RF_PS
        jr nz,rfu9c
        ld a,d
        and e
        inc a
        jr z,rfu9d
        ld hl,tc_slot
        add hl,de
        ld (hl),0FFh
rfu9d:
        ld hl,tc_tile+2*RF_PS
        ld (hl),0FFh
        inc hl
        ld (hl),0FFh
rfu9c:
        inc c
        ld a,c
        cp RF_PS+1
        jr c,rfu9a
        ld a,2
        ld (tc_ref+RF_PS),a
        ret
