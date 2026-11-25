; msx/sdinit_far.asm (included by msx/far19.asm, run from FAR19_BANK at A000h; F5x3): maps 2-7's solids' set-up at the
; map's start (msx/solids.asm's own until F5x3, moved whole and unchanged for FAR6's room): x_game_init's far_go of
; sd_init19 (msx/gameinit_far.asm), once a map. The objects, the cells and the rows' first cells from the map's blob
; (sd_tab, tools/mkrom.py's solids.inc), each object's state and the rows its ground box meets; msx/solids.asm's
; header gives the blob's format and the states. sd_ix19 and sd_hlc19 are copies of solids.asm's sd_ix and sd_hlc,
; which FAR6's code keeps. Nothing here maps A000h; map8 maps 8000h and puts it back.

SD_BAR_E:  equ 8               ; a bar's energy (map 2's records: +$17 8)

        include "solids.inc"    ; (sd_tab: tools/mkrom.py)

x_sd_init:                      ; (x_game_init, maps 2-7, FAR19 at A000h) the map's solids from its blob
        ld a,(st_map)
        sub 2
        ret c
        push af                 ; (b4h) no drum flies, none drawn, no slot of its held, no picture loaded
        ld hl,PAL_RAM+SDR_DF
        ld b,DFL_LEN
sdi_d:
        ld (hl),0
        inc hl
        djnz sdi_d
        ld a,0FFh
        ld (PAL_RAM+SDR_DF+DFL_PIC),a
        ld (H_BLK+SDO_DF),a
        ld (H_BLK+SDO_DF+1),a
        xor a
        ld (DF_ANY),a
        pop af
        ld e,a
        add a,a
        add a,e
        ld e,a
        ld d,0
        ld hl,sd_tab
        add hl,de
        ld a,(hl)               ; its bank (0: none, sd_n stays 0)
        or a
        ret z
        ld (sd_bank),a
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        push de
        ld hl,PAL_RAM+SDR_OBJ   ; the objects' and the rows' tables cleared
        ld de,PAL_RAM+SDR_OBJ+1
        ld bc,SD_CAP*SO_LEN+192-1
        ld (hl),0
        ldir
        ld hl,H_BLK+SDO_ST      ; their states
        ld de,H_BLK+SDO_ST+1
        ld bc,SDO_PT+2*SD_CAP-SDO_ST-1
        ld (hl),0
        ldir
        pop hl
        ld a,(sh_8)
        push af
        ld a,(sd_bank)
        call map8
        ld b,(hl)               ; B = the objects, C = the cells
        inc hl
        ld c,(hl)
        inc hl
        push bc
        ld de,PAL_RAM+SDR_OBJ
sdi_o:
        push bc
        push de
        ld bc,SO_ROM
        ldir
        ex (sp),hl
        ld bc,SO_LEN
        add hl,bc
        ex de,hl
        pop hl
        pop bc
        djnz sdi_o
        ld de,2*SD_CAP          ; (PACE2, B3) the objects' cells' ranges (msx/solids.asm sdf_rng), then the cells
        add hl,de
        ld (sd_cell),hl
        pop bc
        push bc
        ld a,c
        ld (sd_nc),a
        ld l,c                  ; the rows' first cells, after the cells
        ld h,0
        add hl,hl
        add hl,hl
        ld e,l
        ld d,h
        add hl,hl
        add hl,de
        ld de,(sd_cell)
        add hl,de
        ld de,PAL_RAM+SDR_RIX
        ld a,(st_rows)
        ld c,a
        ld b,0
        ldir
        pop bc
        pop af
        call map8
        ld c,0                  ; each object: its state, the rows its ground box meets
sdi_s:
        call sd_ix19
        ld a,(ix+SO_KIND)
        cp 1
        ld a,0
        jr nz,sdi_s0            ; (a pickup: none until its crate breaks; F7a: one of its own, SO_NEXT FEh,
        ld a,(ix+SO_NEXT)       ; from the start: map 4's energy at x 928; a crate's, FFh: 0)
        add a,2
        ld a,0
        jr nz,sdi_s1
        inc a
        jr sdi_s1
sdi_s0:
        ld (ix+SO_HP),SD_BAR_E
        inc a
sdi_s1:
        ld (ix+SO_MP),a
        ld hl,H_BLK+SDO_ST
        call sd_hlc19
        ld (hl),a
        ld hl,H_BLK+SDO_SH
        call sd_hlc19
        ld (hl),a
        or a
        call nz,sd_rows
        inc c
        ld a,c
        cp b
        jr nz,sdi_s
        ld (cr_jk+1),a
        if M6_ON                ; (M6b3b) the fighters' stream and tables: msx/far28.asm
        ld a,FAR28_BANK
        ld hl,ff_init28
        else
        ld a,FAR23_BANK         ; (F10b) map 5's fixed fighters (msx/far23.asm)
        ld hl,ff_init23
        endif
        jp fx_far

sd_rows:                        ; IX -> an object (C its index): its bit in the rows its ground box meets
        ld l,(ix+SO_Y)          ; (a crate's, a drum's: y - h + 1 to y + h; a bar's in its last frame: y - 55
        ld h,(ix+SO_Y+1)        ; to y - 56 + 16 x its last)
        ld a,(ix+SO_KIND)
        or a
        jr z,sdr_c
        cp 4                    ; (F7t2a2) a press: its travel's rows, half 47 around the blob's y (tools/mkrom.py)
        ld e,47
        jr z,sdr_c1
        ld de,-55
        add hl,de
        push hl
        ld a,(ix+SO_NEXT)
        add a,a
        add a,a
        add a,a
        add a,a
        dec a
        ld e,a
        ld d,0
        add hl,de               ; its bottom
        jr sdr_go
sdr_c:
        ld e,(ix+SO_GH)
sdr_c1:
        ld d,0
        push hl
        or a
        sbc hl,de
        inc hl
        ex (sp),hl              ; (stack: its top)
        add hl,de               ; its bottom
sdr_go:                         ; HL = its bottom, (SP) its top
        call sdr_row
        pop hl
        push af
        call sdr_row            ; A = its first row, D = its last
        pop de
        ld e,a
sdr1:
        push de
        ld l,e                  ; row E's word: bit C
        ld h,0
        add hl,hl
        ld de,PAL_RAM+SDR_MSK
        add hl,de
        call sd_bit
        ld a,(hl)
        or e
        ld (hl),a
        inc hl
        ld a,(hl)
        or d
        ld (hl),a
        pop de
        ld a,e
        cp d
        ret z
        inc e
        jr sdr1
sdr_row:                        ; HL = a y: A = its map row, (y - 256) / 16 (0 above the map)
        ld de,-256
        add hl,de
        ld a,0
        ret nc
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
sd_bit:                         ; C = an object: DE = 1 << C (HL kept)
        ld de,1
        ld a,c
        or a
        ret z
sdb1:
        sla e
        rl d
        dec a
        jr nz,sdb1
        ret

sd_ix19:                        ; (msx/solids.asm sd_ix's) C = an object: IX -> it (BC, DE, HL kept)
        push hl
        push de
        ld l,c
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,PAL_RAM+SDR_OBJ
        add hl,de
        push hl
        pop ix
        pop de
        pop hl
        ret

sd_hlc19:                       ; HL += C (A kept)
        push af
        ld a,l
        add a,c
        ld l,a
        jr nc,sdh19
        inc h
sdh19:
        pop af
        ret
