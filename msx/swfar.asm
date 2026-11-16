; msx/swfar.asm (included by msx/far.asm, run from FAR at A000h): the second sprite attribute table, switched
; at a line (cf4b; docs/CHARACTERS_FIRST.md, the user's decision of 2026-11-16; LAB 6 in docs/PORT_PLAN.md).
;
; A picture whose rows pass the table's 32 (RoboCop's, the enemies', the ITEM marker's, and the shots and
; bullets that have room on their lines) is split at a line S. Table A (the set's own: R#5 DFh / D7h) is shown
; from the frame's top; table B (R#5 = A's ^ 28h: colours at 1F800h / 1FC00h, attributes 200h on: page 3's
; lines 1008-1023, free in maps 1 and 5) from the switch on: a line interrupt at display line S-2 writes R#5
; (msx/isr.asm sw_arm, the RAM routine sw_isr), and B lands on lines S..S+2 (LAB 6: openMSX S-S+1, the
; Hotbit S+1-S+2, the SX-2 S+2), the VBL writes A's back. A row whose lines lie above the band S-2..S+3 is
; in A only, one below it in B only; a row that touches the band is in both, at the same index, with the same
; colour rows, so that wherever B lands in the band the picture is the same. Each table keeps the table's
; order (front to back): a row in both takes the higher of the two tables' next indices, the other table
; padded with hidden entries. The 8 a line is the budget's as before; the line is chosen per picture.
;
; Lines here are the VDP's (the display's + R#23, as a row's y and R#19 count them): S_v = S + 34 in maps
; 1 and 5. A row with y is in A only when y <= S_v - SW_LO, in B only when y >= S_v + SW_HI.
SW_LO:     equ 19               ; (its last line y + 16 above S - 2)
        if LAB == 41
SW_HI:     equ 2                ; (lab 41, never shipped: the band a line short, S-2..S+2: the model must fail)
        else
SW_HI:     equ 3                ; (its first line y + 1 below S + 3)
        endif
SV_MIN:    equ 56               ; the switch's FH on display lines 20-195 (past line 0's refill; 2 above the
                                ; split's at 197: LAB 6)
SV_MAX:    equ 231
PL_CAND:   equ bcnt+192         ; the planner's scratch (after x_en_room: the budget's line counts read for
PL_BS:     equ bcnt+200         ;   the last time): 8 candidate lines, the best line (0 none) and its larger
PL_BM:     equ bcnt+201         ;   table, the projectiles taken (2 both tiers, 1 tier 1, 0 none), a group's
PL_K:      equ bcnt+202         ;   (spare) a group's bottom; the rows' y in the table's order at SW_YL (216 after them)
PL_MX:     equ bcnt+203
PL_T1:     equ bcnt+241         ; (the list's low bytes: tier 1's first row and past its last, tier 2's, the
PL_T1E:    equ bcnt+242         ;   end; a row left out holds 216, its y kept 128 bytes lower)
PL_T2:     equ bcnt+243
PL_T2E:    equ bcnt+244
PL_END:    equ bcnt+245
PL:        equ SW_YL

x_sw_plan:                      ; (robo_sprites after x_en_room, SW_SV 1: bud32 found the rows with the
        xor a                   ; projectiles kept over the 32, maps 1 and 5 on the Z80) SW_SV: the line S_v
        ld (SW_SV),a            ; (0: none, the 32's cuts after all). Every row held when a line holds them;
        call pl_build           ; else the characters' line, and each projectile in the table's order while
        jr c,xsp_g              ; both tables and sat_buf hold it (the others the VDP's, tier 3)
        call pl_best
        ld a,(PL_BS)
        or a
        jr nz,xsp_ok
xsp_g:
        call pl_pjout
        call pl_best
        ld a,(PL_BS)
        or a
        ret z
        call pl_greedy
        call pl_mark
        ld a,(PL_BS)
xsp_ok:
        ld (SW_SV),a
        ret

pl_build:                       ; PL: the rows' y in the table's order (msx/robosprites.asm sat_rows: the
        ld hl,PL_CAND           ; explosions' slots, tier 1, his, the other enemies, tier 2, the marker);
        ld b,8                  ; PL_CAND: each character's top and bottom as lines S_v
        xor a
plb0:
        ld (hl),a
        inc l
        djnz plb0
        ld de,PL
        ld c,00Eh
        call plb_en
        ld a,e
        ld (PL_T1),a
        ld c,0
        call plb_pj
        ld a,e
        ld (PL_T1E),a
        ld hl,sat_buf
        ld a,(n_robo)
        call plb_ch
        ld c,0
        call plb_en
        ld a,e
        ld (PL_T2),a
        ld c,1
        call plb_pj
        ld a,e
        ld (PL_T2E),a
        ld hl,mk_rows
        ld a,(mk_n)
        call plb_ch
        ld a,e
        ld (PL_END),a
        ld a,216
        ld (de),a
        ld a,e                  ; C: sat_buf's rows over SB_ROWS (the list less the marker's)
        sub PL&255
        ld hl,mk_n
        sub (hl)
        cp SB_ROWS+1
        ccf
        ret

plb_en:                         ; C = 0Eh: the slots holding an explosion, else the others (en_pass's order:
        ld a,(n_robo)           ; the slot up high first)
        add a,a
        add a,a
        ld l,a
        ld h,sat_buf>>8
        ld a,(db_blk+DB_LEN+DR_NROWS)
        ld b,a
        ld a,(sl_blk+SL_LEN+1)
        call plb_e1
        ld a,(db_blk+DR_NROWS)
        ld b,a
        ld a,(sl_blk+1)
plb_e1:                         ; A = the slot's type, B = its rows, HL -> them: taken when its kind is C's;
        cp 00Eh                 ; HL -> after them
        jr z,plb_e2
        xor a
plb_e2:
        cp c
        ld a,b
        jr z,plb_ch
        add a,a
        add a,a
        add a,l
        ld l,a
        ret

plb_ch:                         ; HL -> rows (4 bytes, y first), A = their count: their y into the list, its
        or a                    ; top and bottom as candidates; HL -> after them (C kept)
        ret z
        push bc
        ld b,a
        ld c,0FFh
        xor a
        ld (PL_MX),a
plc1:
        ld a,(hl)
        ld (de),a
        inc e
        cp 234                  ; (a row hidden under the display: no line)
        jr nc,plc3
        cp c
        jr nc,plc2
        ld c,a
plc2:
        push hl
        ld hl,PL_MX
        cp (hl)
        jr c,plc2a
        ld (hl),a
plc2a:
        pop hl
plc3:
        inc hl
        inc hl
        inc hl
        inc hl
        djnz plc1
        ld a,c
        inc a
        jr z,plc9
        dec a
        sub SW_HI               ; (the group in B only)
        call plb_cand
        ld a,(PL_MX)
        add a,SW_LO             ; (in A only)
        call plb_cand
plc9:
        pop bc
        ret

plb_cand:                       ; A = a line S_v: snapped (pl_snap) into PL_CAND's first free place
        push de
        push hl
        call pl_snap
        ld hl,PL_CAND
        ld b,8
pcd1:
        cp (hl)
        jr z,pcd9
        inc (hl)
        dec (hl)
        jr z,pcd2
        inc l
        djnz pcd1
        jr pcd9
pcd2:
        ld (hl),a
pcd9:
        pop hl
        pop de
        ret

plb_pj:                         ; C = 0: tier 1's shots, then its bullets; 1: tier 2's (x_pjr's order)
        push hl
        ld hl,sh_tab
        ld b,1
plp1:
        ld a,(hl)
        call cp_hide
        jr z,plp3
        ld a,(shot_hid)
        and b
        jr nz,plp3
        ld a,(sh_t2)
        and b
        jr z,plp2
        ld a,1
plp2:
        cp c
        jr nz,plp3
        ld a,(hl)
        ld (de),a
        inc e
plp3:
        inc hl
        inc hl
        inc hl
        inc hl
        sla b
        ld a,b
        cp 1<<NSHOTS
        jr c,plp1
        ld a,c                  ; (the bullets' +13 bits 0-2: 1 tier 1, 5 tier 2)
        add a,a
        add a,a
        inc a
        ld c,a
        ld hl,eb_tab+13
        ld b,EB_N
plp5:
        ld a,(hl)
        and 7
        cp c
        jr nz,plp6
        inc hl
        ld a,(hl)               ; (+14: its sprite y)
        dec hl
        ld (de),a
        inc e
plp6:
        push de
        ld de,EB_LEN
        add hl,de
        pop de
        djnz plp5
        ld a,c
        rrca
        rrca
        and 1
        ld c,a
        pop hl
        ret

pl_snap:                        ; A = a line S_v: the line the switch takes (SV_MIN-SV_MAX). An effects' line
        cp SV_MIN               ; interrupt (msx/sound.asm pcm_sch: lines 0, 50, 100, 150; 50 Hz 0, 66, 132)
        jr nc,psn1              ; refills for 6-17 lines (measured, cf4b): a switch from a line before it
        ld a,SV_MIN             ; to 19 after it is made in its interrupt, first (msx/isr.asm sw_pcm): S_v
psn1:                           ; its R#19 + 2 (DE kept)
        cp SV_MAX+1
        jr c,psn2
        ld a,SV_MAX
psn2:
        ld c,a
        ld a,(pcm_pal)
        or a
        ld hl,pl_w60
        jr z,psn3
        ld hl,pl_w50
psn3:
        ld a,(hl)
        or a
        jr z,psn9
        ld b,a
        inc hl
        ld a,c
        cp b
        jr c,psn4
        ld a,(hl)
        cp c
        jr c,psn4
        ld c,b                  ; (inside: the effects' line's own, its R#19 + 2)
        inc c
psn4:
        inc hl
        jr psn3
psn9:
        ld a,c
        ret
pl_w60: db 85,105, 135,155, 185,205, 0  ; (S_v of a switch on the R#19s 84-1 to 84+19, ...: lines 50, 100, 150)
pl_w50: db 101,121, 167,187, 0          ; (lines 66, 132)

pl_best:                        ; PL_BS: the candidate whose larger table is the smallest within the 32 (0:
        xor a                   ; none); if none, a few fixed lines
        ld (PL_BS),a
        dec a
        ld (PL_BM),a
        ld hl,PL_CAND
        ld b,8
        call plb_try
        ld a,(PL_BS)
        or a
        ret nz
        ld hl,pl_xtra
        ld b,8
plb_try:                        ; HL -> B lines (0: none): each walked, the best kept
        ld a,(hl)
        or a
        jr z,plt9
        push bc
        push hl
        call pl_snap
        ld c,a
        call pl_walk
        ld a,d
        cp e
        jr nc,plt1
        ld a,e
plt1:
        cp 32+1
        jr nc,plt8
        ld hl,PL_BM
        cp (hl)
        jr nc,plt8
        ld (hl),a
        ld a,c
        ld (PL_BS),a
plt8:
        pop hl
        pop bc
plt9:
        inc hl
        djnz plb_try
        ret
pl_xtra: db 60,76,102,122,150,170,200,220

pl_walk:                        ; C = S_v: D, E = table A's and B's entries (from SPR0) for PL's rows (C kept;
        ld a,c                  ; 216 before PL_END: a row left out)
        sub SW_LO-1
        ld b,a                  ; (A only: y < B)
        ld a,c
        add a,SW_HI
        ld c,a                  ; (B only: y >= C)
        ld de,SPR0*257
        ld hl,PL
plw1:
        ld a,(hl)
        inc l
        cp 216
        jr z,plw_t
        cp b
        jr c,plw_a
        cp c
        jr nc,plw_b
        ld a,d
        cp e
        jr nc,plw2
        ld a,e
plw2:
        inc a
        ld d,a
        ld e,a
        jr plw1
plw_a:
        inc d
        jr plw1
plw_b:
        inc e
        jr plw1
plw_t:
        ld a,l
        dec a
        push hl
        ld hl,PL_END
        cp (hl)
        pop hl
        jr c,plw1
        ld a,c
        sub SW_HI
        ld c,a
        ret

pl_pjout:                       ; every projectile row out of the list (216), its y kept 128 bytes lower
        ld a,(PL_T1)
        ld hl,PL_T1E
        call plo_r
        ld a,(PL_T2)
        ld hl,PL_T2E
plo_r:
        ld b,(hl)
        ld l,a
        ld h,bcnt>>8
plo1:
        ld a,l
        cp b
        ret nc
        ld a,(hl)
        res 7,l
        ld (hl),a
        set 7,l
        ld (hl),216
        inc l
        jr plo1

pl_greedy:                      ; each projectile row back in turn (tier 1's, then tier 2's) while both tables
        ld a,(n_robo)           ; hold their rows at PL_BS and sat_buf its rows (SB_ROWS)
        ld hl,n_en
        add a,(hl)
        ld (PL_MX),a
        ld a,(PL_T1)
        ld hl,PL_T1E
        call plg_r
        ld a,(PL_T2)
        ld hl,PL_T2E
plg_r:
        ld b,(hl)
        ld c,a
plg1:
        ld a,c
        cp b
        ret nc
        push bc
        ld a,(PL_MX)
        cp SB_ROWS
        jr nc,plg8
        ld l,c
        ld h,bcnt>>8
        res 7,l
        ld a,(hl)
        set 7,l
        ld (hl),a
        push hl
        ld a,(PL_BS)
        ld c,a
        call pl_walk
        pop hl
        ld a,d
        cp 32+1
        jr nc,plg7
        ld a,e
        cp 32+1
        jr nc,plg7
        ld hl,PL_MX
        inc (hl)
        jr plg8
plg7:
        ld (hl),216
plg8:
        pop bc
        inc c
        jr plg1

pl_mark:                        ; the projectiles whose rows are out (216): tier 3, the VDP's (as x_pjr leaves
        ld a,(PL_T1)            ; one out; n_pj less them), in plb_pj's order
        ld c,0
        call plm_t
        ld a,(PL_T2)
        ld c,1
plm_t:                          ; A = the tier's first row, C = 0 tier 1, 1 tier 2
        ld e,a
        ld d,bcnt>>8
        ld hl,sh_tab
        ld b,1
plm1:
        ld a,(hl)
        call cp_hide
        jr z,plm3
        ld a,(shot_hid)
        and b
        jr nz,plm3
        ld a,(sh_t2)
        and b
        jr z,plm2
        ld a,1
plm2:
        cp c
        jr nz,plm3
        ld a,(de)
        inc e
        cp 216
        jr nz,plm3
        ld a,(shot_hid)
        or b
        ld (shot_hid),a
        ld a,b
        cpl
        push hl
        ld hl,sh_t2
        and (hl)
        ld (hl),a
        ld hl,n_pj
        dec (hl)
        pop hl
plm3:
        inc hl
        inc hl
        inc hl
        inc hl
        sla b
        ld a,b
        cp 1<<NSHOTS
        jr c,plm1
        ld a,c
        add a,a
        add a,a
        inc a
        ld c,a
        ld ix,eb_tab
        ld b,EB_N
plm5:
        ld a,(ix+13)
        and 7
        cp c
        jr nz,plm6
        ld a,(de)
        inc e
        cp 216
        jr nz,plm6
        set 1,(ix+13)
        res 2,(ix+13)
        ld hl,eb_cnt
        dec (hl)
        ld hl,n_pj
        dec (hl)
plm6:
        push de
        ld de,EB_LEN
        add ix,de
        pop de
        djnz plm5
        ret

x_sw_prep:                      ; (robo_sprites' sw_prep, before the uploads) a split planned: the rows' y in
                                ; the table's order (sat_rows, mode 1), each row's index in A and B (x_sw_map),
                                ; mode 2 with table A's pass first
        ld a,1
        ld (SW_MODE),a
        ld a,SPR0
        ld (SW_V),a
        call sat_rows
        ld a,(SW_V)
        add a,SW_YL&255
        ld l,a
        ld h,SW_YL>>8
        ld (hl),216
        call x_sw_map
        jr z,swp1
        xor a                   ; (a table over 32: never, its rows the plan's or fewer; one table then)
        ld (SW_SV),a
        ld (SW_MODE),a
        ret
swp1:
        ld a,2
        ld (SW_MODE),a
        ld hl,PAD4              ; a hidden entry: y under the display (hide_y), x, pattern, colour 0
        ld a,(hide_y)
        ld (hl),a
        inc l
        xor a
        ld (hl),a
        inc l
        ld (hl),a
        inc l
        ld (hl),a
        ld (SW_PASS),a
sw_inval:                       ; the set's colour copies void (every writer writes, each row placed by
        ld a,(spr_set)          ; sw_row), this pass's colour base
        xor 1
        and 1
        ld e,a
        ld hl,set_rows
        ld bc,db_blk+DR_ROWS
        jr z,swi1
        ld hl,set_rows+SET_ROWS
        ld bc,db_blk+DR_ROWS+E_SET_ROWS
swi1:
        ld a,0FFh
        ld (hl),a
        ld (bc),a
        ld hl,DB_LEN
        add hl,bc
        ld (hl),a
        ld a,(SW_PASS)
        or a
        ld a,e
        jr nz,swi_b
        or a
        ld hl,02C00h            ; 1EC00h, 1E800h
        jr z,swi9
        ld hl,02800h
        jr swi9
swi_b:
        or a
        ld hl,03800h            ; 1F800h, 1FC00h
        jr z,swi9
        ld hl,03C00h
swi9:
        ld (SW_CB),hl
        ret

x_sw_next:                      ; (robo_sprites' sw_next, a split's pass done) Z: table B's pass next; NZ: the
                                ; picture done, NX_SW its switch's R#19 (S_v - 2: maps 1 and 5's r19_adj 0)
        ld a,(SW_PASS)
        or a
        jr nz,swn1
        ld a,64
        ld (SW_PASS),a
        call sw_inval
        xor a
        ret
swn1:
        xor a
        ld (SW_PASS),a
        ld (SW_MODE),a
        call sw_inval           ; (the copies void again: table A's next picture of this set rewritten)
        ld a,(SW_SV)
        sub 2
        ld (NX_SW),a
        ret
x_sw_map:                       ; (x_sw_prep) SW_YL: the table's rows' y from v = SPR0 (216 after them): each
        ld hl,SW_IA             ; row's index in A (SW_IA) and in B (SW_IB) at the line SW_SV (FFh: not
        ld b,128                ; there); Z when both hold 32 entries at most
        ld a,0FFh
xsm0:
        ld (hl),a
        inc l
        djnz xsm0
        ld a,(SW_SV)
        ld c,a
        sub SW_LO-1
        ld b,a
        ld a,c
        add a,SW_HI
        ld c,a
        ld de,SPR0*257
        ld hl,SW_YL+SPR0
xsm1:
        ld a,(hl)
        cp 216
        jr z,xsm9
        cp b
        jr c,xsm_a
        cp c
        jr nc,xsm_b
        ld a,d
        cp e
        jr nc,xsm2
        ld a,e
xsm2:
        res 7,l
        ld (hl),a
        set 6,l
        ld (hl),a
        res 6,l
        set 7,l
        inc a
        ld d,a
        ld e,a
        jr xsm3
xsm_a:
        res 7,l
        ld (hl),d
        set 7,l
        inc d
        jr xsm3
xsm_b:
        res 7,l
        set 6,l
        ld (hl),e
        res 6,l
        set 7,l
        inc e
xsm3:
        inc l
        jr xsm1
xsm9:
        ld a,d
        cp 32+1
        jr nc,xsm_no
        ld a,e
        cp 32+1
        jr nc,xsm_no
        xor a
        ret
xsm_no:
        or 1
        ret
