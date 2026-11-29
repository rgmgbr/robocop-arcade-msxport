; msx/pieces.asm (included by msx/far7.asm, run from FAR7_BANK at A000h; F5's b5, b5b): map 2's scenery pieces
; in front of the sprites, SC-01 and SC-02 (MAP2_TRUTH.md 4.2 and 2.9: the rubble $0B and the railings $0A are in
; the arcade's draw list 4, in front of every sprite: the rubble covers RoboCop's boots, the thugs' and the
; hostage's feet).
; - The pieces are drawn into the map's tiles (tools/levelprops.py). Where a piece is opaque, the patterns of
;   RoboCop's sprites and of both draw blocks' (the enemies, the hostage: the street slot's block) are masked in
;   the set being written, so the tiles' piece shows through them: no sprite taken on any line, no flicker. The
;   projectiles' and the ITEM marker's patterns are shared by several rows and stay whole; the VDP's pictures
;   (the movers, the drum, D's projectiles, the explosion) are drawn over the pieces as before.
; - The blob (tools/mkrom.py pieces_blob, from tools/levelprops.py's .pieces; pc_tab: its bank and address at
;   8000h, 0 none): its count, a record a piece (PB_*), its shapes' tables (F8a: pieces of one shape share their
;   strips; a bank and an offset for each shift), then the strips: for each shift s 0-7 and byte column
;   j -1 .. wb - 1 their rows' keep bytes (b5b: masks shifted in ROM, none at run time). F8a: a shift's strips lie
;   in one bank, the blob's or one after it (map 3's flights: 65 KB); each such bank starts as the blob's (16 FFh
;   bytes, the strips at the count's address), and the strips' bank is mapped at 8000h while they are read.
; - Each picture (x_pc_mask, from msx/frame.asm picture after robo_sprites): the pieces in the view (again only
;   when the camera moved), then for RoboCop and each draw block (an owner) a key a set (PCK_*: the composition
;   or picture its slots hold, the block's cuts, the first row's world-relative x and page line):
;   - the same key: its slots hold what this picture needs, nothing to do;
;   - else each row in the pieces' band that meets a piece is written from its source (b5b: the pool's bytes
;     through the fixed code's pc_get, no VRAM read, no set uploaded again), only the lines a piece meets and
;     the lines its slot held masked before (two short runs), the pieces' keep bytes ANDed; each slot masked
;     before and met no more gets its old lines back from its source (PC_MS: an owner's slots masked in each
;     set and their lines); a slot masked before with no row now drops the set's picture (set_comp, DR_SETPIC:
;     uploaded again whole when the set is next written).

PB_X0:     equ 0               ; a piece's record: world x of its first column, of the column after its last,
PB_X1:     equ 2               ;   world y of its first row, of the row after its last (words),
PB_Y0:     equ 4
PB_Y1:     equ 6
PB_H:      equ 8               ;   its rows, its bytes a row,
PB_WB:     equ 9
PB_OFF:    equ 10              ;   its shape's table's offset in the blob (F8a), the last column + 1 of the pieces up to it
PB_MX1:    equ 12              ;   (the scan's start, pq_view), a shift's strips' bytes ((wb + 1) x rows)
PB_SS:     equ 14
PB_LEN:    equ 16              ; (tools/mkrom.py PB_LEN)
PV_SX:     equ 0               ; a piece in the view (PC_VIEW): its first column on the sprite plane (a word),
PV_PL:     equ 2               ;   its first row within the view's lines (as a distance from PC_VREF), those
PV_H:      equ 3               ;   rows, its bytes a row, its rows cut off above them, its index (its record)
PV_WB:     equ 4
PV_CUT:    equ 5
PV_IDX:    equ 6
PV_LEN:    equ 7
PCR:       equ PAL_RAM+SDR_PC  ; (maps 2-7: msx/ram.inc PC_*; F12c31: PCK_*, PC_MS and PC_SET at PCQ, PC_NV on at PCR)
        if PC_1B                ; (TRX1) the keys, PC_MS and PC_SET: FAR24's copy (the R800's map 3, msx/pieces_r8.asm) keeps
PCQX:      equ PCR             ;   them at PCR + 0-56 (CB44h-CB7Ch: map 3 has no dome robots' list there), FAR7's at PCQ
        else                    ;   (C040h-C078h: map 3's row table and SB_SAV lie there)
PCQX:      equ PCQ
        endif
PF_BASE:   equ 32              ; the frame (x_pc_mask, PC_BUFP): after the row's buffer, the one near piece's strip
PF_H:      equ 56              ;   bases for s 0-7 (F8a: 3 bytes each, the blob + its shape's offset for s + CUT, a
PF_WB:     equ 57              ;   word, and the bank they lie in), its rows, its bytes a row; the row before's result
PF_CF:     equ 58              ;   for its pair's other layer (the same place: 1 written by pc_fuse with the keep bytes
PF_CL:     equ 59              ;   PF_CL, PF_CR, lines PF_CW0 on, PF_CRN of them, in the bank still mapped; 2 met
PF_CR:     equ 61              ;   none; 0 neither); the blob's bank (F8a: its records and tables; the strips of a
PF_CW0:    equ 63              ;   map's pieces may go on in banks of their own, tools/mkrom.py pieces_blob)
PF_CRN:    equ 64
PF_MB:     equ 65
PF_SP:     equ 66              ;   (F8a2) the one near piece's spans (tools/mkrom.py: each 8-line group's first opaque
PF_PI:     equ 114             ;   column and last + 1, 24 groups at most), the piece whose bases and spans the frame
PF_LEN:    equ 115             ;   holds (its PV_IDX; FFh none: pq_bases once a piece a picture)

        if (1-PC_1B)*PC_R8MAPS
pqi_r8:                         ; (TRX1, FAR7's) no pieces in this map's pc_tab entry: the R800 on map 3 goes to
        ld a,c                  ; FAR24's copy (x_pc_init), map 3's stair flights masking the sprites on the
        dec a                   ; turbo R only (the user's decision, 2026-11-28; PC_R8MAPS, tools/mkrom.py --pcr8;
        ret nz                  ; msx/pieces_r8.asm); the MSX2 and the MSX2+ leave them behind RoboCop (C: the
        ld a,(cpu_r8)           ; map - 2)
        or a
        ret z
        ld a,FAR24_BANK
        ld hl,pc_init24
        jp fx_far
        endif
x_pc_init:                      ; (x_game_init, maps 2-7) no set holds masks (the keys none, PC_MS none), no view
        ld a,(st_map)           ; yet, the scan from the first piece. (F12a4; FIX33: every build) Not on maps 6-7: they
        cp 6                    ; have no pieces (pc_tab 0, x_pc_mask returns at once), and their dome robots' region,
        ret nc                  ; queue and list (RG6, RB_PQ, DL from CB44h) and map 7's fixed fighters' block (FF_RAM
                                ; CB7Dh) lie on PCR, set up before this by x_ff_init. Filled, RB_PQ's count FFh spawned
                                ; a stray robot block from record FFh at the first tick of maps 6 and 7 (test133-135's
                                ; map 6: type 0Eh, the one live slot of RB_CAP 1, its tick a jump through ty_rp-2)
        sub 2                   ; (F12c31) only on a map with pieces (pc_tab's bank: maps 2 and 5). The keys, masks and
        ret c                   ;   set (PCQ, MAPRAM+64) are another block's on maps 3-4 (map 3's SB_SAV C060h); on map 5
        ld c,a                  ;   they had lain on the robots' list (DL CB56h-CB7Ch), which dl_build clears every tick
        add a,a
        add a,c
        ld e,a
        ld d,0
        ld hl,pc_tab
        add hl,de
        ld a,(hl)
        or a
        if (1-PC_1B)*PC_R8MAPS
        jr z,pqi_r8
        else
        ret z
        endif
        if PC_1B
        call p1_init            ; (TRX1) P1_RAM's code and zero bytes
        endif
        ld hl,PCQX+PCK_R
        ld b,PCK_LEN
        ld a,0FFh
pqi1:
        ld (hl),a
        inc hl
        djnz pqi1
        if PC_MS-PCK_LEN
        error "msx/pieces.asm x_pc_init: PC_MS does not follow the keys"
        endif
        ld b,24
        xor a
pqi2:
        ld (hl),a
        inc hl
        djnz pqi2
        ld (PCR+PC_FIRST),a
        ld (PCR+PC_NV),a
        dec a
        ld (PCR+PC_C0),a
        ld (PCR+PC_C0+1),a
        ret

        if (1-PC_1B)*PC_R8MAPS
pqm_r8:                         ; (TRX1, FAR7's) no pieces in this map's pc_tab entry: the R800 on map 3 goes to
        ld a,c                  ; FAR24's copy (x_pc_mask), map 3's stair flights masking the sprites on the
        dec a                   ; turbo R only (the user's decision, 2026-11-28; PC_R8MAPS, tools/mkrom.py --pcr8;
        ret nz                  ; msx/pieces_r8.asm); the MSX2 and the MSX2+ leave them behind RoboCop (C: the
        ld a,(cpu_r8)           ; map - 2)
        or a
        ret z
        ld a,FAR24_BANK
        ld hl,pc_mask24
        jp fx_far
        endif
        if MAGNETS
x_pc_hold:                      ; (TM1) msx/frame.asm picture's call (here for the fixed code's room): on the R800 the
        ld a,(cpu_r8)           ; picture waits for map 4's magnets first, each drawn on its tick (msx/magvdp.asm
        or a                    ; x_mv_hold), then the pieces
        jr z,x_pc_mask
        ld a,FAR14_BANK
        ld hl,mv_hold14
        call fx_far
        endif
x_pc_mask:                      ; (msx/frame.asm picture, after robo_sprites) the set being written: its patterns
        ld a,(st_map)           ; masked where they meet a piece
        sub 2
        ret c
        ld c,a
        add a,a
        add a,c
        ld e,a
        ld d,0
        ld hl,pc_tab
        add hl,de
        ld a,(hl)               ; the blob's bank (0: none in this map)
        or a
        if (1-PC_1B)*PC_R8MAPS
        jr z,pqm_r8
        else
        ret z
        endif
        call map8
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        call pq_view
tpa_view:
        ld a,(spr_set)
        xor 1
        ld (PCQX+PC_SET),a
        ld a,(PCR+PC_NV)        ; no piece in the view and no slot masked in the set: nothing to do
        or a
        jr nz,pqm_go
        call pq_anym
        ret z
pqm_go:
        ld hl,PC_FRM            ; (the frame, PC_BUFP: a row's buffer, 32 bytes, then one piece's strip bases,
        ld (PCR+PC_BUFP),hl     ; PF_*; HF1: in KBUF's end, msx/ram.inc PC_FRM, no longer on the stack)
        ld de,PF_MB             ; (F8a: the blob's bank, mapped since pc_tab's)
        add hl,de
        ld a,(sh_8)
        ld (hl),a
        ld de,PF_PI-PF_MB       ; (F8a2: no piece's bases yet)
        add hl,de
        ld (hl),0FFh
        call pq_robo
tpa_robo:
        ld a,(n_robo)           ; the enemies' rows follow his in sat_buf (msx/robosprites.asm en_emit): the
        ld iy,db_blk+DB_LEN     ; slot up high's first, then the street slot's
        ld hl,PCQX+PCK_E+12
        ld de,PCQX+PC_MS+16
tpb_blk1:
        call pq_blk
tpa_blk1:
        ld a,(n_robo)
        ld hl,db_blk+DB_LEN+DR_NROWS
        add a,(hl)
        ld iy,db_blk
        ld hl,PCQX+PCK_E
        ld de,PCQX+PC_MS+8
tpb_blk2:
        call pq_blk
tpa_blk2:
        ld a,(st_map)           ; (b6j) map 2's van over a passenger on its way out. F10c4: on map 2 alone. Map 5
        cp 2                    ; has a boss bank too (st_bbank), and from its boss's spawn (ED_PH 2) pq_van read
        ret nz                  ; the tile cache's FFh bytes at VN_MK as slots noted: it dropped the street block's
        jp pq_van               ; set picture (DR_SETPIC FFFFh) but not the pieces' key, so the $2B left in the arena
                                ; was uploaded again whole and never masked again by the piece at 1440 (its boots
                                ; over the piece at x 3-14: b5x 1/161, m5j from the arena on)
        if PC_FRM+PF_LEN > 0F55Dh
        error "msx/pieces.asm: the frame (PC_FRM, PF_LEN) past KBUF's end"
        endif

pq_van:                         ; (b6j, VN-20; MAP2_TRUTH.md 7.7, 7.8) a passenger on its way out of the van (the street
        ld a,(st_bbank)         ; slot, its ticks 1-16: VN_WO 25-9 at the picture, msx/van.asm x_vb_run) is drawn under
        or a                    ; the van's body (list 3) and over its door (list 1): only its pixels right of the
        ret z                   ; body's last opaque column (the van's x + 64 on the passenger's lines 658-711: rows
        ld a,(ED_PH)            ; 5-58 of tools/msxvan.py's body, opaque from x + 29, its first tick's leftmost pixel, to x + 64) show. Each of
        cp 2                    ; the street block's rows is written from its source with the pieces' keep bytes and
        ret c                   ; the body's (pq_wrow's way) in the set being written, its slot noted in VN_MK; a slot
        ld a,(PCQX+PC_SET)       ; noted whose row is whole again, or every one once the passenger is out, written
        add a,a                 ; back from its source with the pieces' keep bytes only (a slot noted with no row:
        ld e,a                  ; the set's picture dropped, uploaded again whole when the set is next written).
        ld d,0                  ; After pq_blk (its PC_ROW, PC_SRC, PC_N, PC_POOL, PC_BASE: the street block's); the
        ld hl,VN_MK             ; view always holds a piece at the van's place (the rubble at 1456, 728), so
        add hl,de               ; x_pc_mask gets here
        push hl                 ; (the set's two bytes)
        xor a
        ld (VN_MON),a
        ld a,(VN_WO)
        sub 9
        cp 17
        jr nc,pvn_off
        ld a,(db_blk+DR_ON)
        or a
        jr z,pvn_off
        ld hl,(VN_XW)           ; the cut on the plane (x 0: spr_base + 256): the van's x + 65
        ld de,65-256
        add hl,de
        ld de,(spr_base)
        or a
        sbc hl,de
        ld (VN_ME),hl
        ld a,1
        ld (VN_MON),a
        jr pvn_go
pvn_off:
        pop hl
        push hl
        ld a,(hl)
        inc hl
        or (hl)
        jr z,pvn_ret            ; (nothing noted, nothing on)
pvn_go:
        ld a,(PCR+PC_N)
        or a
        jr z,pvn_end
        ld b,a
        ld hl,(PCR+PC_ROW)
pvn1:
        push bc
        push hl
        ld (PCR+PC_RP),hl
        call pvn_row
        pop hl
        pop bc
        ld a,l                  ; (sat_buf: a page)
        add a,4
        ld l,a
        djnz pvn1
pvn_end:
        ld a,(VN_MON)           ; out: a slot still noted has no row now
        or a
        jr nz,pvn_ret
        pop hl
        push hl
        ld a,(hl)
        inc hl
        or (hl)
        jr z,pvn_ret
        xor a
        ld (hl),a
        dec hl
        ld (hl),a
        ld a,(PCQX+PC_SET)       ; (DR_SETPIC + 2 set: none)
        add a,a
        ld e,a
        ld d,0
        ld hl,db_blk+DR_SETPIC
        add hl,de
        ld (hl),0FFh
        inc hl
        ld (hl),0FFh
pvn_ret:
        pop hl
        ret

pvn_row:                        ; PC_RP -> a row of the street block (the set's bits on the stack, under the
        call pq_src             ; return addresses): its x on the plane and its first line (pq_row's), its keep
        inc hl                  ; bytes against the cut (a pixel left of it hidden), written when they hide a pixel
        inc hl                  ; or when its slot was noted
        inc hl
        ld a,(hl)               ; (its EC byte: x - 32)
        ld hl,(PCR+PC_RP)
        inc hl
        ld e,(hl)
        ld d,0
        rla
        jr nc,pvr1
        ld hl,-32
        add hl,de
        ex de,hl
pvr1:
        ld (PCR+PC_RX),de
        ld hl,(PCR+PC_RP)
        ld a,(PCR+PC_VREF)
        ld c,a
        ld a,(hl)
        inc a
        sub c
        ld (PCR+PC_RT),a
        ld bc,0FFFFh            ; C, B: the left and right bytes' keep bits (all: none hidden)
        ld a,(VN_MON)
        or a
        jr z,pvr_k
        ld hl,(VN_ME)
        or a
        sbc hl,de               ; n = the cut - x: the row's first n pixels hidden
        bit 7,h
        jr nz,pvr_k             ; (n < 0: none)
        ld a,h
        or a
        jr nz,pvr_0
        ld a,l
        cp 16
        jr nc,pvr_0
        cp 8
        jr c,pvr_l
        sub 8                   ; (8-15: the left byte hidden, the right's first n - 8)
        call pvr_sh
        ld b,a
        ld c,0
        jr pvr_k
pvr_l:
        call pvr_sh             ; (0-7: the left byte's first n)
        ld c,a
        ld b,0FFh
        jr pvr_k
pvr_0:
        ld bc,0                 ; (16 or more: all)
pvr_k:
        ld (VN_MKL),bc          ; (VN_MKL the left, VN_MKR the right)
        call pq_rel             ; its slot's bit in the set's bytes (HL -> its byte, A: its bit)
        call pq_bit
        ld hl,6                 ; (the set's bytes: under this routine's and pq_van's returns, pq_van's B, HL)
        add hl,sp
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        add hl,de
        ld a,(VN_MKL)
        ld b,a
        ld a,(VN_MKR)
        and b
        inc a
        jr nz,pvr_mask          ; (a pixel hidden)
        ld a,c                  ; whole: written back only when noted
        and (hl)
        ret z
        ld a,c
        cpl
        and (hl)
        ld (hl),a
        jr pvn_w
pvr_mask:
        ld a,c
        or (hl)
        ld (hl),a
pvn_w:                          ; its 16 lines from its source (pq_wrow's way: turned with DR_MIR), the pieces' keep
        xor a                   ; bytes it meets and the body's (VN_MKL, VN_MKR) ANDed, to the set being written
        ld (PCR+PC_W0),a
        ld a,16
        ld (PCR+PC_W1),a
        call pq_src
        ld bc,16*256
        ld de,(PCR+PC_BUFP)
        ld a,(PCR+PC_POOL)
        and 1
        call PCGETX
        ld a,(PCR+PC_POOL)
        rla
        call c,pq_mir
        ld a,(PCR+PC_NV)
        or a
        jr z,pvw2
        ld b,a
        ld ix,PCR+PC_VIEW
pvw1:
        push bc
        call pq_meet
        call c,pq_and
        ld de,PV_LEN
        add ix,de
        pop bc
        djnz pvw1
pvw2:
        ld hl,(PCR+PC_BUFP)
        ld a,(VN_MKL)
        call pvw_col
        ld a,(VN_MKR)
        call pvw_col
        jp pwr_out
pvw_col:                        ; A = keep bits, HL -> a column's 16 lines: ANDed in (HL past them)
        ld c,a
        ld b,16
pvc1:
        ld a,(hl)
        and c
        ld (hl),a
        inc hl
        djnz pvc1
        ret
pvr_sh:                         ; A = n (0-7): FFh >> n, the keep bits with the left n pixels hidden (B spent)
        ld b,a
        inc b
        ld a,0FFh
        jr pvs2
pvs1:
        srl a
pvs2:
        djnz pvs1
        ret

pq_anym:                        ; Z: no owner holds a slot masked in the set being written
        ld a,(PCQX+PC_SET)
        add a,a
        add a,a
        ld e,a
        ld d,0
        ld hl,PCQX+PC_MS+1
        add hl,de
        ld de,6
        ld a,(hl)
        inc hl
        or (hl)
        inc hl
        or (hl)
        add hl,de               ; (the street block's)
        or (hl)
        inc hl
        or (hl)
        inc hl
        or (hl)
        add hl,de               ; (the block up high's)
        or (hl)
        inc hl
        or (hl)
        inc hl
        or (hl)
        ret

pq_view:                        ; DE -> the blob: the pieces whose box meets the sprite plane's x -32..255 and the
        ld a,(de)               ; view's lines (16 more each side) into PC_VIEW (PC_VMAX at most), and their band
        or a                    ; of lines; again only when the camera moved (PC_C0, PC_C3). The records are
        jr nz,pqv0              ; sorted by x (tools/mkrom.py): the scan starts at PC_FIRST (every piece before
        ld (PCR+PC_NV),a        ; it left of the plane) and ends at the first right of it
        ret
pqv0:
        ld (PCR+PC_BLOB),de
        ld hl,(cam_y)           ; the view's first line in world y - 16: cam_y + st_viewy - 16
        ld a,(st_viewy)
        ld e,a
        ld d,0
        add hl,de
        ld de,-16
        add hl,de
        ld de,(spr_base)
        ld a,(PCR+PC_C0)
        cp e
        jr nz,pqv_new
        ld a,(PCR+PC_C0+1)
        cp d
        jr nz,pqv_new
        ld a,(PCR+PC_C3)
        cp l
        jr nz,pqv_new
        ld a,(PCR+PC_C3+1)
        cp h
        ret z
pqv_new:
        ld (PCR+PC_C0),de
        ld (PCR+PC_C3),hl
        ld (PCR+PC_T3),hl
        ld a,l
        sub 16
        ld (PCR+PC_VREF),a      ; (a page line's place in the band: its distance from the view's first - 32)
        ld de,PLAY_H+32
        add hl,de
        ld (PCR+PC_T4),hl
        ld hl,(spr_base)        ; the sprite plane's x 0 in world x: spr_base + 256
        inc h
        ld (PCR+PC_T0),hl
        ld de,-32
        add hl,de
        ld (PCR+PC_T1),hl       ; (its -32)
        ld de,256+32
        add hl,de
        ld (PCR+PC_T2),hl       ; (its 256)
        xor a
        ld (PCR+PC_NV),a
        ld hl,(PCR+PC_BLOB)
        ld a,(PCR+PC_FIRST)
        cp (hl)
        jr c,pqv_bk
        xor a
pqv_bk:                         ; back while a piece before the first reaches the plane
        ld (PCR+PC_FIRST),a
        or a
        jr z,pqv_fw
        dec a
        call pq_rec
        call pq_mx1
        ld a,(PCR+PC_FIRST)
        jr nc,pqv_fw
        dec a
        jr pqv_bk
pqv_fw:                         ; on while the pieces up to the first all lie left of it
        ld hl,(PCR+PC_BLOB)
        cp (hl)
        jp nc,pqv_band
        call pq_rec
        call pq_mx1
        ld a,(PCR+PC_FIRST)
        jr c,pqv_scan
        inc a
        ld (PCR+PC_FIRST),a
        jr pqv_fw
pqv_scan:
        ld hl,04000h            ; (the band of x empty. b5c: its ends start at +/-4000h, not 7FFFh/8000h: the
        ld (PCR+PC_XB0),hl      ; min/max below and pq_far read the sign of a 16-bit difference, and against
        ld hl,0C000h            ; 7FFFh a column left of the plane's 64 (sx - 64 < 0) overflowed and never
        ld (PCR+PC_XB1),hl      ; lowered PC_XB0: every owner near it was skipped, SC-02's left walk)
        ld hl,(PCR+PC_BLOB)
        ld b,a
        ld a,(hl)
        sub b
        ld b,a                  ; the pieces from the first on
        ld hl,PCR+PC_VIEW
pqv1:
        push bc
        push hl
        ld l,(ix+PB_X0)         ; its first column right of the plane: the scan's end
        ld h,(ix+PB_X0+1)
        ld de,(PCR+PC_T2)
        or a
        sbc hl,de
        jp p,pqv_stop
        ld l,(ix+PB_X1)         ; its column after the last right of -32
        ld h,(ix+PB_X1+1)
        ld de,(PCR+PC_T1)
        or a
        sbc hl,de
        jp z,pqv_no
        jp m,pqv_no
        ld l,(ix+PB_Y1)         ; its rows within the view's
        ld h,(ix+PB_Y1+1)
        ld de,(PCR+PC_T3)
        or a
        sbc hl,de
        jp z,pqv_no
        jp m,pqv_no
        ld l,(ix+PB_Y0)
        ld h,(ix+PB_Y0+1)
        ld de,(PCR+PC_T4)
        or a
        sbc hl,de
        jp p,pqv_no
        pop hl
        ld a,(PCR+PC_NV)
        cp PC_VMAX
        jp nc,pqv_full
        inc a
        ld (PCR+PC_NV),a
        push hl
        ld l,(ix+PB_X0)
        ld h,(ix+PB_X0+1)
        ld de,(PCR+PC_T0)
        or a
        sbc hl,de
        ex de,hl                ; DE = its first column on the sprite plane
        pop hl
        ld (hl),e
        inc hl
        ld (hl),d
        inc hl
        push hl                 ; its rows within the view's (T3 .. T4): the first one's distance from PC_VREF
        ld l,(ix+PB_Y0)         ; (T3 - 16: 16 .. 248), their count, those cut off above
        ld h,(ix+PB_Y0+1)
        ld de,(PCR+PC_T3)
        or a
        sbc hl,de
        ld c,0                  ; C: its rows above T3 (cut off)
        jr nc,pqv2
        ld a,l
        neg
        ld c,a
        ld hl,0
pqv2:
        ld a,l
        add a,16
        ld b,a                  ; B: the first row's distance
        ld l,(ix+PB_Y1)
        ld h,(ix+PB_Y1+1)
        ld de,(PCR+PC_T4)
        or a
        sbc hl,de
        ld a,(ix+PB_H)
        jr c,pqv3
        sub l                   ; (its rows past T4 cut off)
pqv3:
        sub c
        ld e,a                  ; E: its rows within
        pop hl
        ld (hl),b
        inc hl
        ld (hl),e
        inc hl
        ld a,(ix+PB_WB)
        ld (hl),a
        inc hl
        ld (hl),c
        inc hl
        push hl
        push de
        push ix                 ; its index: (its record - the blob - 1) / 16
        pop hl
        ld de,(PCR+PC_BLOB)
        scf
        sbc hl,de
        ld a,l
        srl h
        rra
        srl h
        rra
        srl h
        rra
        srl h
        rra
        pop de
        pop hl
        ld (hl),a
        inc hl                  ; (the next entry: PV_LEN 7)
        push hl                 ; the band of x near the pieces: their first column - 64 .. their last + 65
        ld de,-PV_LEN
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld hl,-64
        add hl,de
        push hl
        ld de,(PCR+PC_XB0)
        or a
        sbc hl,de
        pop hl
        jp p,pqv4
        ld (PCR+PC_XB0),hl
pqv4:
        ld a,(ix+PB_WB)
        add a,a
        add a,a
        add a,a
        ld e,a
        ld d,0
        add hl,de
        ld de,128
        add hl,de
        push hl
        ld de,(PCR+PC_XB1)
        or a
        sbc hl,de
        pop hl
        jp m,pqv5
        ld (PCR+PC_XB1),hl
pqv5:
        pop hl
        push hl
pqv_no:
        pop hl
        ld de,PB_LEN
        add ix,de
        pop bc
        dec b
        jp nz,pqv1
        jr pqv_band
pqv_stop:
        pop hl
pqv_full:
        pop bc
pqv_band:
        ret

pq_rec:                         ; A = a piece's index: IX -> its record (PB_LEN 16 bytes)
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,(PCR+PC_BLOB)
        add hl,de
        inc hl
        push hl
        pop ix
        ret

pq_mx1:                         ; IX -> a record: C when the pieces up to it reach the plane (their last column
        ld e,(ix+PB_MX1)        ; past its -32)
        ld d,(ix+PB_MX1+1)
        ld hl,(PCR+PC_T1)
        or a
        sbc hl,de
        ret

; --- the owners: RoboCop (pq_robo), a draw block (pq_blk); their rows in sat_buf (y, x, pattern, -), their
; sources (PC_SRC: bank, offset (word), EC bit 7; 4 bytes a row, as the rows)
pq_robo:                        ; RoboCop: his rows (sat_buf on, n_robo), their sources in row_src
        ld hl,sat_buf
        ld (PCR+PC_ROW),hl
        ld hl,row_src
        ld (PCR+PC_SRC),hl
        ld a,(n_robo)
        ld (PCR+PC_N),a
        xor a
        ld (PCR+PC_POOL),a
        ld (PCR+PC_BASE),a
        ld a,(PCQX+PC_SET)
        add a,a
        add a,a
        ld e,a
        ld d,0
        ld hl,PCQX+PC_MS
        add hl,de
        ld (PCR+PC_MSP),hl
        ld ix,PCQX+PCK_R
        add ix,de               ; IX -> the set's key: the composition, x (word), y
        ld hl,(anchor16)
        call pq_far
        ret z
        ld a,(PCQX+PC_SET)
        ld e,a
        ld d,0                  ; (b6c: D was pq_far's, PC_XB1's high byte: a byte 256 on was read for the
        ld hl,set_comp          ; composition, the same at each picture, so a new composition at the same place
        add hl,de               ; kept the set's slots unmasked: the strip at his boots by the rubble, map 2's boss)
        ld a,(hl)               ; the composition the set holds
        cp (ix+0)
        jr z,pqr1
        ld (ix+0),a             ; uploaded since (rs_upload): its slots whole
        call pq_clr
        call pq_place
        ld b,a
        jr pqr2
pqr1:
        call pq_place
        ld b,a
        cp (ix+3)
        jr nz,pqr2
        ld a,l
        cp (ix+1)
        jr nz,pqr2
        ld a,h
        cp (ix+2)
        ret z                   ; the same place: its slots hold what he needs
pqr2:
        ld (ix+1),l
        ld (ix+2),h
        ld (ix+3),b
        push ix
        ld hl,(anchor16)
        call pq_own
        pop ix
        ret nc
        ld (ix+0),0FFh          ; (the set's composition dropped: none)
        ret

pq_blk:                         ; IY -> a draw block, A = its first row in sat_buf, HL -> its keys (a set 6 bytes:
        push hl                 ; picture (word, FFFFh none), cuts, x (word), y), DE -> its masked slots (PC_MS)
        push de
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        ld de,sat_buf
        add hl,de
        ld (PCR+PC_ROW),hl
        push iy
        pop hl
        ld de,DR_RSRC
        add hl,de
        ld (PCR+PC_SRC),hl
        ld a,(iy+DR_NROWS)
        ld (PCR+PC_N),a
        ld a,(iy+DR_PIC+1)      ; (DR_MIR: its patterns turned the other way)
        and 080h
        or 1
        ld (PCR+PC_POOL),a
        ld a,(iy+DR_SLOT)
        ld (PCR+PC_BASE),a
        ld a,(PCQX+PC_SET)
        add a,a
        add a,a
        ld e,a
        ld d,0
        pop hl
        add hl,de
        ld (PCR+PC_MSP),hl
        ld a,(PCQX+PC_SET)
        ld e,a
        add a,a
        add a,e
        add a,a
        ld e,a
        pop ix
        add ix,de               ; IX -> the set's key
        ld l,(iy+DR_AX)
        ld h,(iy+DR_AX+1)
        call pq_far
        ret z
        push iy                 ; HL -> the picture the set's slots hold (DR_SETPIC + 2 set)
        pop hl
        ld de,DR_SETPIC
        add hl,de
        ld a,(PCQX+PC_SET)
        ld e,a
        ld d,0
        add hl,de
        add hl,de
        ld a,(hl)
        cp (ix+0)
        jr nz,pqb_new
        inc hl
        ld a,(hl)
        dec hl
        cp (ix+1)
        jr z,pqb_old
pqb_new:                        ; another picture uploaded since (en_upload): its slots whole
        ld a,(hl)
        ld (ix+0),a
        inc hl
        ld a,(hl)
        ld (ix+1),a
        call pq_clr
        jr pqb_redo
pqb_old:
        call pq_cuts
        cp (ix+2)
        jr nz,pqb_redo          ; (other cuts: some slots uploaded again)
        call pq_place
        ld b,a
        cp (ix+5)
        jr nz,pqb_put
        ld a,l
        cp (ix+3)
        jr nz,pqb_put
        ld a,h
        cp (ix+4)
        ret z                   ; the same place: its slots hold what it needs
        jr pqb_put
pqb_redo:
        call pq_place
        ld b,a
pqb_put:
        ld (ix+3),l
        ld (ix+4),h
        ld (ix+5),b
        call pq_cuts
        ld (ix+2),a
        push ix
        ld l,(iy+DR_AX)
        ld h,(iy+DR_AX+1)
        call pq_own
        pop ix
        ret nc
        ld (ix+0),0FFh          ; (the set's picture dropped: none)
        ld (ix+1),0FFh
        ret

pq_far:                         ; HL = the owner's anchor's x on the plane: Z when it lies far from every piece in
        ld a,(PCR+PC_NV)        ; the view (outside PC_XB0 .. PC_XB1) and its set holds no slot masked: nothing
        or a                    ; to do (its key names a place where it needed none)
        jr z,pqf1
        push hl
        ld de,(PCR+PC_XB0)
        or a
        sbc hl,de
        pop hl
        jp m,pqf1
        ld de,(PCR+PC_XB1)
        or a
        sbc hl,de
        jp m,pqf_no
pqf1:
        ld hl,(PCR+PC_MSP)
        inc hl
        ld a,(hl)
        inc hl
        or (hl)
        inc hl
        or (hl)
        ret
pqf_no:
        or 1
        ret

pq_cuts:                        ; IY -> a draw block: A = the cuts its slots hold in the set (DR_SETCUT + set)
        push iy
        pop hl
        ld de,DR_SETCUT
        add hl,de
        ld a,(PCQX+PC_SET)
        ld e,a
        ld d,0
        add hl,de
        ld a,(hl)
        ret

pq_clr:                         ; the owner's set: no slot masked
        ld hl,(PCR+PC_MSP)
        xor a
        ld (hl),a
        inc hl
        ld (hl),a
        inc hl
        ld (hl),a
        inc hl
        ld (hl),a
        ret

pq_place:                       ; the owner's first row: HL = its x on the plane + spr_base, A = its page line (no
        ld a,(PCR+PC_N)         ; row: FFFFh, FFh)
        or a
        ld hl,0FFFFh
        ld a,0FFh
        ret z
        ld hl,(PCR+PC_SRC)
        inc hl
        inc hl
        inc hl
        ld a,(hl)               ; (its EC byte)
        ld hl,(PCR+PC_ROW)
        inc hl
        ld e,(hl)
        ld d,0
        rla
        jr nc,ppl1
        ld hl,-32
        add hl,de
        ex de,hl
ppl1:
        ld hl,(PCR+PC_ROW)
        ld a,(hl)
        ld hl,(spr_base)
        add hl,de
        ret

pq_own:                         ; HL = the owner's anchor's x on the plane: its rows that meet a piece written
        xor a                   ; masked, its slots masked before and met no more written back (PC_MS: the new
        ld (PCR+PC_NB),a        ; state). C: the set's picture dropped (a slot masked before with no row now)
        ld (PCR+PC_DROP),a
        ld (PCR+PC_NB+1),a
        ld (PCR+PC_NB+2),a
        ld (PCR+PC_NL1),a
        ld a,16
        ld (PCR+PC_NL0),a
        ld a,(PCR+PC_N)
        or a
        jp z,pow_rest
        ld a,(PCR+PC_NV)
        or a
        jp z,pow_rest
tpb_near:
        call pq_near            ; (the pieces within 64 px across of its anchor, and their band)
tpa_near:
        jp nc,pow_rest
tpb_obox:
        call pq_obox            ; (F8a3) the owner's box against the near pieces' opaque spans: none met, no row
tpa_obox:                       ; tested (its slots masked before get their lines back)
        jp nc,pow_rest
        ld a,(PCR+PC_NEAR)      ; one piece near (the common case): its strip bases into the frame, PC_NEAR bit 7
        ld c,a                  ; (pq_row1, IX -> it)
        dec a
        and c
        jr nz,pow0
        ld ix,PCR+PC_VIEW
        ld de,PV_LEN
pow_i:
        srl c
        jr c,pow_i2
        add ix,de
        jr pow_i
pow_i2:
        call pq_bases
        ld hl,PCR+PC_NEAR
        set 7,(hl)
pow0:
        ld a,(PCR+PC_VREF)      ; a tight pass over the rows: only a row whose 16 lines meet the near pieces'
        dec a                   ; band is tested whole (pq_row); a hidden row (hide_y) lies past the band's end
        ld c,a
        ld hl,(PCR+PC_NB0)
        ex de,hl                ; (E: the band's first line - 15, D: its end)
        ld hl,(PCR+PC_ROW)
        ld a,(PCR+PC_N)
        ld b,a
pow1:
        ld a,(hl)
        sub c                   ; (y + 1 - PC_VREF: its first line's distance)
        cp e
        jr c,pow2
        cp d
        jr nc,pow2
        push bc
        push de
        push hl
        ld a,(PCR+PC_N)         ; the other layer of the row before (its pair: the same y, x and EC): its result
        cp b                    ; again (pq_mate)
        jr z,pow_r
        ld a,l
        sub 4
        ld e,a
        ld d,h
        ld a,(de)
        cp (hl)
        jr nz,pow_r
        inc e
        inc l
        ld a,(de)
        cp (hl)
        dec hl                  ; (a pair's dec: the flags kept)
        jr nz,pow_r
        ld (PCR+PC_RP),hl
        call pq_src
        inc hl
        inc hl
        inc hl
        ld a,(hl)
        ld de,-4
        add hl,de
        xor (hl)
        rla
        ld hl,(PCR+PC_RP)
        jr c,pow_r
tpb_mate:
        call pq_mate
tpa_mate:
        jr pow_x
pow_r:
tpb_row:
        ld a,(PCR+PC_NEAR)
        rla
        call c,pq_row1
        call nc,pq_row
tpa_row:
pow_x:
        pop hl
        pop de
        pop bc
pow2:
        ld a,l                  ; (sat_buf: a page)
        add a,4
        ld l,a
        djnz pow1
pow_rest:                       ; the slots masked before and met no more: their old lines from their source
tpb_rest:
        ld hl,(PCR+PC_MSP)      ; (none before, none now: nothing)
        inc hl
        ld a,(hl)
        inc hl
        or (hl)
        inc hl
        or (hl)
        ld hl,PCR+PC_NB
        or (hl)
        inc hl
        or (hl)
        inc hl
        or (hl)
        ret z
        ld hl,(PCR+PC_MSP)
        inc hl
        ld de,PCR+PC_NB
        ld c,0                  ; (the byte's first slot)
pow4:
        ld a,(de)
        cpl
        and (hl)
        jr z,pow7
        push bc
        push de
        push hl
        ld b,a
pow5:
        srl b
        jr nc,pow6
        push bc
        ld a,c
        call pq_back
        pop bc
        jr nc,pow6
pow_dr:
        ld a,c                  ; (F8a6, t236: a slot with no row drops the set's picture, and the loop goes on: the
        inc a                   ; later slots masked before still get their lines back in this picture. It left
        ld (PCR+PC_DROP),a      ; at the first drop, and their masks stayed in the set shown: m3t's tick 236)
pow6:
        inc c
        ld a,b
        or a
        jr nz,pow5
        pop hl
        pop de
        pop bc
pow7:
        inc hl
        inc de
        ld a,c
        add a,8
        ld c,a
        cp 24
        jr c,pow4
        call pq_keep
        ld a,(PCR+PC_DROP)      ; (C: one dropped at least; PC_DROP holds its slot + 1, 0 none)
        neg
        ret

pq_keep:                        ; the new state: the slots masked now (PC_NB) and their lines (PC_NL0 .. PC_NL1 - 1)
        ld a,(PCR+PC_NL1)
        dec a
        add a,a
        add a,a
        add a,a
        add a,a
        ld c,a
        ld a,(PCR+PC_NL0)
        and 0Fh
        or c
        ld hl,(PCR+PC_MSP)
        ld (hl),a
        inc hl
        ld de,PCR+PC_NB
        ex de,hl
        ldi
        ldi
        ldi
tpa_rest:
        ret

pq_near:                        ; HL = the owner's anchor's x on the plane: the pieces in the view within 64 px
        xor a                   ; across of it (64 px left of its first column .. 64 px right of its last) into
        ld (PCR+PC_NEAR),a      ; PC_NEAR (bit i: PC_VIEW's i), their band of lines into PC_NB0 (its first - 15)
        ld (PCR+PC_NB1),a       ; and PC_NB1 (its end); C: one at least
        dec a
        ld (PCR+PC_NB0),a
        ld a,(PCR+PC_NV)
        ld b,a
        ld c,1
        ld ix,PCR+PC_VIEW
pqn1:
        push hl
        ld e,(ix+PV_SX)
        ld d,(ix+PV_SX+1)
        or a
        sbc hl,de
        ld de,64
        add hl,de               ; (anchor - sx + 64: 0 .. 8 wb + 128)
        bit 7,h
        jr nz,pqn2
        ld de,128
        or a
        sbc hl,de
        jr c,pqn_yes
        ld a,(ix+PV_WB)
        add a,a
        add a,a
        add a,a
        ld e,a
        ld d,0
        or a
        sbc hl,de
        jr nc,pqn2
pqn_yes:
        ld a,(PCR+PC_NEAR)
        or c
        ld (PCR+PC_NEAR),a
        ld a,(ix+PV_PL)
        ld hl,PCR+PC_NB0
        cp (hl)
        jr nc,pqn3
        ld (hl),a
pqn3:
        add a,(ix+PV_H)
        inc hl
        cp (hl)
        jr c,pqn2
        ld (hl),a
pqn2:
        pop hl
        ld de,PV_LEN
        add ix,de
        sla c
        djnz pqn1
        ld a,(PCR+PC_NEAR)
        or a
        ret z
        ld a,(PCR+PC_NB0)
        sub 15
        ld (PCR+PC_NB0),a
        scf
        ret

pq_bases:                       ; IX -> a piece in the view: its strip bases for s 0-7 (the blob + its shape's offset
        ld hl,(PCR+PC_BUFP)     ; for s + CUT) and their banks (the blob's + the table's), its rows and its bytes a
        ld de,PF_PI             ; row into the frame (PF_*; F8a: the blob's bank mapped first; IX kept); F8a2: its
        add hl,de               ; spans too (PF_SP), and nothing again for the piece the frame holds (PF_PI: the
        ld a,(ix+PV_IDX)        ; blob's bank mapped, as after its bases)
        cp (hl)
        jp z,pq_main
        ld (hl),a
        push iy
        call pq_main
        ld l,(ix+PV_IDX)
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,(PCR+PC_BLOB)
        add hl,de
        inc hl
        push hl
        pop iy                  ; IY -> its record
        push ix
        ld l,(ix+PV_CUT)
        ld h,0
        add hl,de
        push hl                 ; (the blob + CUT)
        ld l,(iy+PB_OFF)
        ld h,(iy+PB_OFF+1)
        add hl,de
        push hl
        pop ix                  ; IX -> its shape's table (PC_TAB: a bank and an offset for each s)
        ld a,(sh_8)
        ld c,a                  ; C: the blob's bank
        ld hl,(PCR+PC_BUFP)
        ld de,PF_BASE
        add hl,de
        ld b,8
pbs1:
        pop de
        push de
        ld a,(ix+1)
        add a,e
        ld (hl),a
        inc hl
        ld a,(ix+2)
        adc a,d
        ld (hl),a
        inc hl
        ld a,(ix+0)
        add a,c
        ld (hl),a
        inc hl
        inc ix
        inc ix
        inc ix
        djnz pbs1
        push hl                 ; (F8a2) its spans into the frame: ((h + 7) / 8) x 2 bytes from the blob + the
        ld e,(ix+0)             ; offset after the table's bases
        ld d,(ix+1)
        ld hl,(PCR+PC_BLOB)
        add hl,de
        push hl
        ld hl,(PCR+PC_BUFP)
        ld de,PF_SP
        add hl,de
        ex de,hl
        pop hl
        ld a,(iy+PB_H)
        add a,7
        rrca
        rrca
        and 03Eh
        ld c,a
        ld b,0
        ldir
        pop hl
        pop de
        pop ix
        ld a,(iy+PB_H)          ; (PF_H, PF_WB follow the bases)
        ld (hl),a
        inc hl
        ld a,(iy+PB_WB)
        ld (hl),a
        pop iy
        ret

pq_main:                        ; (F8a) the blob's bank at 8000h again, for its records and tables (A, DE, HL spent)
        ld hl,(PCR+PC_BUFP)
        ld de,PF_MB
        add hl,de
        ld a,(hl)
        jp map8

pq_row1:                        ; (one piece near: IX -> it, its strip bases in the frame) HL -> a row in its band:
        ld (PCR+PC_RP),hl       ; as pq_row; C (the caller's pq_row skipped; IX kept)
        call pq_src
        push hl                 ; (its source entry, for pc_fuse)
        inc hl
        inc hl
        inc hl
        ld a,(hl)               ; (its EC byte: x - 32)
        ld hl,(PCR+PC_RP)
        inc hl
        ld c,(hl)
        ld b,0
        rla
        jr nc,pr1a
        ld hl,-32
        add hl,bc
        ld b,h
        ld c,l
pr1a:
        ld (PCR+PC_RX),bc
        ld hl,(PCR+PC_RP)
        ld a,(PCR+PC_VREF)
        ld c,a
        ld a,(hl)
        inc a
        sub c
        ld (PCR+PC_RT),a
        call pq_meet
        jp nc,pr1_no
tpb_opq:
        call pq_opq             ; (F8a2) its columns against the piece's opaque span on its lines: none, not met
tpa_opq:
        jp nc,pr1_no
        ld a,(PCR+PC_R0)        ; the owner's lines masked now
        ld (PCR+PC_W0),a
        ld hl,PCR+PC_NL0
        cp (hl)
        jr nc,pr1b
        ld (hl),a
pr1b:
        ld hl,PCR+PC_RN
        add a,(hl)
        ld (PCR+PC_W1),a
        ld hl,PCR+PC_NL1
        cp (hl)
        jr c,pr1c
        ld (hl),a
pr1c:
        call pq_rel             ; its slot: noted masked now; masked before, its old lines written too
        call pq_bit
        ld hl,PCR+PC_NB
        add hl,de
        ld a,(hl)
        or c
        ld (hl),a
        ld hl,(PCR+PC_MSP)
        inc hl
        add hl,de
        ld a,(hl)
        and c
        jr z,pr1d
        call pq_old
        ld a,(PCR+PC_W0)        ; (widened: the general way)
        ld hl,PCR+PC_R0
        cp (hl)
        jp nz,pr1_slow
        ld a,(PCR+PC_W1)
        sub (hl)
        ld hl,PCR+PC_RN
        cp (hl)
        jp nz,pr1_slow
pr1d:
        if PC_1B
        call p1_keys            ; (TRX1) its keep bytes made from the 1-bit strips
        jp pr1_go
        else
        ld hl,(PCR+PC_DX)       ; (F8a5: turned rows too, pq_fw's own way)       ; dx = 8 k + s: strip (s, k) = base s + M0 + (k + 1) x h
        ld a,l
        and 7
        ld e,a
        add a,a
        add a,e
        add a,PF_BASE
        ld e,a
        ld d,0
        sra h
        rr l
        sra h
        rr l
        sra h
        rr l
        inc l
        ld b,l                  ; B: k + 1 (-1 .. wb)
        ld hl,(PCR+PC_BUFP)
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,(hl)
        call map8               ; (F8a: the bank s's strips lie in)
        ld a,(PCR+PC_M0)
        ld l,a
        ld h,0
        add hl,de               ; HL -> strip (s, -1) at the line
        push hl
        ld hl,(PCR+PC_BUFP)
        ld de,PF_H
        add hl,de
        ld e,(hl)               ; DE: h
        inc hl
        ld c,(hl)               ; C: wb
        ld d,0
        pop hl
        ld a,b
        or a
        jp m,pr1_m2             ; (k -2: the left the FFh bytes, the right strip -1)
        jr z,pr1_k2
pr1_k1:
        add hl,de
        djnz pr1_k1
pr1_k2:
        push hl                 ; (left: strip (s, k))
        add hl,de               ; right: strip (s, k + 1) while k + 1 < wb
        cp c
        jr c,pr1_r
        ld hl,(PCR+PC_BLOB)
        ld de,-16
        add hl,de
pr1_r:
        ex (sp),hl
        ex de,hl                ; DE: left
        pop hl                  ; HL: right
        jr pr1_go
pr1_m2:
        ex de,hl                ; DE: the strip -1 (the right)
        ld hl,(PCR+PC_BLOB)
        ld bc,-16
        add hl,bc
        ex de,hl                ; DE: the FFh bytes (the left), HL: the right
        endif
pr1_go:
        push ix
        push hl
        pop ix
        ld a,1
        call pq_cset
        push de
        call pq_va
        pop de
        ld a,(PCR+PC_W0)
        ld c,a
        ld a,(PCR+PC_RN)
        ld b,a
        ld a,(PCR+PC_POOL)
        pop hl                  ; (IX the piece: pushed above the source entry)
        ex (sp),hl              ; HL: the source entry, the piece on the stack
tpw_fuse1:
        call pq_fw
tpw_fend1:
        pop ix
        scf
        ret
pr1_slow:
        pop hl
        push ix
        xor a
        call pq_cf
        ld a,1
        call pq_wrow
        pop ix
        scf
        ret
pr1_no:
        pop hl
        ld a,2
        call pq_cf
        scf
        ret

pq_opq:                         ; (F8a2; one piece near, pq_row1: IX -> it, its spans in the frame) after pq_meet: C
        ld a,(PCR+PC_M0)        ; when the row's 16 columns (dx .. dx + 15 from the piece's first) meet the opaque
        add a,(ix+PV_CUT)       ; columns' span of the piece's 8-line groups its lines meet (tools/mkrom.py spans);
        ld c,a                  ; NC: they miss it (the box met where the piece is clear: the slot is not masked for
        ld a,(PCR+PC_RN)        ; it, pq_own's rest gives a slot masked before its lines back). Map 3's flights are
        dec a                   ; boxes 176 x 160 opaque on a diagonal band, 27 % of their pixels: most rows in a
        add a,c                 ; box miss it, and the test costs less than pq_meet (F8a2's profile: the masks'
        rrca                    ; time went to the rows tested, not to the bytes written)
        rrca
        rrca
        and 01Fh
        ld b,a                  ; B: the last group
        ld a,c
        rrca
        rrca
        rrca
        and 01Fh
        ld c,a                  ; C: the first
        ld a,b
        sub c
        inc a
        ld b,a
        ld a,c
        add a,a
        add a,PF_SP
        ld e,a
        ld d,0
        ld hl,(PCR+PC_BUFP)
        add hl,de
        ld de,000FFh            ; D: the last column + 1 (0), E: the first (FFh)
poq1:
        ld a,(hl)
        cp e
        jr nc,poq2
        ld e,a
poq2:
        inc hl
        ld a,(hl)
        cp d
        jr c,poq3
        ld d,a
poq3:
        inc hl
        djnz poq1
pq_dxin:                        ; (F8a3) E = an opaque span's first column, D its last + 1: C when the row's 16
        ld hl,(PCR+PC_DX)       ; columns from dx (-15 .. 8 wb - 1) meet it
        ld a,h
        or a
        ld a,l
        jr nz,poq4              ; (dx < 0: left of every column)
        cp d
        ret nc                  ; dx at or past the last + 1: NC
poq4:
        add a,16
        cp e
        jr c,poq_no             ; dx + 16 at or left of the first
        jr z,poq_no
        scf
        ret
poq_no:
        or a
        ret

pq_mspn:                        ; (F8a3; several pieces near, pq_row: IX -> one met, after pq_meet) C when the
        ld a,(PCR+PC_M0)        ; row's 16 columns meet the piece's opaque span on the lines met, NC when they
        ld c,a                  ; miss it (pq_opq's test, the spans read from the blob: IX kept)
        ld hl,PCR+PC_RN
        add a,(hl)
        dec a
        ld b,a
        call pq_gsp
        jr pq_dxin

pq_gsp:                         ; (F8a3) IX -> a piece in the view, C = its first line met, B = its last (from its
        ld a,b                  ; first row in the view): E = the first opaque column of the 8-line groups those
        add a,(ix+PV_CUT)       ; lines meet, D = their last + 1 (E FFh, D 0: none); the blob's bank mapped (IX
        rrca                    ; kept, IY untouched)
        rrca
        rrca
        and 01Fh
        ld b,a                  ; B: the last group
        ld a,c
        add a,(ix+PV_CUT)
        rrca
        rrca
        rrca
        and 01Fh
        ld c,a                  ; C: the first
        ld a,b
        sub c
        inc a
        ld b,a                  ; B: the groups
        call pq_main
        ld l,(ix+PV_IDX)
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,(PCR+PC_BLOB)
        add hl,de
        ld de,1+PB_OFF          ; (its record's PB_OFF: its shape's table's offset)
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld hl,24                ; (the table's spans offset, after its 8 bases)
        add hl,de
        ld de,(PCR+PC_BLOB)
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        add hl,de               ; HL -> its spans
        ld e,c
        ld d,0
        add hl,de
        add hl,de
        ld de,000FFh
pgs1:
        ld a,(hl)
        cp e
        jr nc,pgs2
        ld e,a
pgs2:
        inc hl
        ld a,(hl)
        cp d
        jr c,pgs3
        ld d,a
pgs3:
        inc hl
        djnz pgs1
        ret

pq_obox:                        ; (F8a3; pq_own, after pq_near) the owner's rows in the near pieces' band: their
        push iy                 ; box (the first lines' least and most distance T0, T1; the x bytes' least and
        ld iy,(PCR+PC_BUFP)     ; most X0, X1, in the row's buffer) against each near piece's opaque spans on
        ld (iy+0),0FFh          ; the lines it covers. NC: it misses them all, so no row of it is masked (map 3's
        ld (iy+1),0             ; flights: boxes 176 x 160 opaque on a diagonal band; F8a2's profile: the time
        ld (iy+2),0FFh          ; went to the rows tested, most of them met where the piece is clear). (Not the
        ld (iy+3),0             ; second register set: the V9938's picture keeps it, map 2 parted on the Expert)
        ld a,(PCR+PC_VREF)
        dec a
        ld c,a
        ld hl,(PCR+PC_NB0)
        ex de,hl                ; (E: the band's first line - 15, D: its end)
        ld hl,(PCR+PC_ROW)
        ld a,(PCR+PC_N)
        ld b,a
pob1:
        ld a,(hl)
        sub c
        cp e
        jr c,pob4
        cp d
        jr nc,pob4
        cp (iy+0)
        jr nc,pob2
        ld (iy+0),a
pob2:
        cp (iy+1)
        jr c,pob3
        ld (iy+1),a
pob3:
        inc l
        ld a,(hl)
        dec l
        cp (iy+2)
        jr nc,pob3a
        ld (iy+2),a
pob3a:
        cp (iy+3)
        jr c,pob4
        ld (iy+3),a
pob4:
        ld a,l                  ; (sat_buf: a page)
        add a,4
        ld l,a
        djnz pob1
        ld a,(iy+1)
        cp (iy+0)
        jp c,pob_out            ; (no row in the band)
        ld a,(PCR+PC_NEAR)
        ld ix,PCR+PC_VIEW
pob_l:
        srl a
        jp nc,pob_n2
        push af
        ld a,(ix+PV_PL)         ; its lines PL .. PL + H - 1 against the owner's T0 .. T1 + 15
        sub (iy+1)
        jr c,pob_q1
        cp 16
        jr nc,pob_next          ; (PL - T1 16 on: the owner above it)
pob_q1:
        ld a,(iy+0)
        sub (ix+PV_PL)
        jr nc,pob_q2
        xor a
pob_q2:
        cp (ix+PV_H)
        jr nc,pob_next          ; (below it)
        ld c,a                  ; C: the first line met
        ld a,(iy+1)
        sub (ix+PV_PL)
        jr c,pob_q3             ; (T1 - PL -15 .. -1: + 15 fits)
        cp 240
        jr nc,pob_q4
pob_q3:
        add a,15
        cp (ix+PV_H)
        jr c,pob_q5
pob_q4:
        ld a,(ix+PV_H)
        dec a
pob_q5:
        ld b,a                  ; B: the last
        call pq_gsp
        ld a,e
        cp d
        jr nc,pob_next          ; (no opaque column on those lines)
        ld l,(iy+2)             ; X0 - SX against D (X0 < 32: maybe an EC row, x - 32 then)
        ld h,0
        ld a,l
        cp 32
        jr nc,pob_x0
        ld bc,-32
        add hl,bc
pob_x0:
        ld c,(ix+PV_SX)
        ld b,(ix+PV_SX+1)
        or a
        sbc hl,bc
        bit 7,h
        jr nz,pob_x1
        ld a,h
        or a
        jr nz,pob_next          ; (right of its last opaque column)
        ld a,l
        cp d
        jr nc,pob_next
pob_x1:
        ld l,(iy+3)             ; X1 + 16 - SX against E
        ld h,0
        ld bc,16
        add hl,bc
        ld c,(ix+PV_SX)
        ld b,(ix+PV_SX+1)
        or a
        sbc hl,bc
        bit 7,h
        jr nz,pob_next          ; (left of its first column)
        ld a,h
        or a
        jr nz,pob_hit
        ld a,l
        cp e
        jr z,pob_next
        jr c,pob_next           ; (at or left of its first opaque column)
pob_hit:
        pop af
        pop iy
        scf
        ret
pob_next:
        pop af
pob_n2:
        jr z,pob_out
        ld de,PV_LEN
        add ix,de
        jp pob_l
pob_out:
        pop iy
        or a
        ret

pq_cset:                        ; A = the row's result for its pair's other layer (PF_CF), DE -> its left column's
        push de                 ; keep bytes, IX -> its right's, its lines PC_W0 on, PC_RN of them (DE, IX kept)
        ld hl,(PCR+PC_BUFP)
        ld de,PF_CF
        add hl,de
        pop de
        ld (hl),a
        inc hl
        ld (hl),e
        inc hl
        ld (hl),d
        inc hl
        push de
        push ix
        pop de
        ld (hl),e
        inc hl
        ld (hl),d
        inc hl
        pop de
        ld a,(PCR+PC_W0)
        ld (hl),a
        inc hl
        ld a,(PCR+PC_RN)
        ld (hl),a
        ret

pq_cf:                          ; A = PF_CF (DE kept)
        push de
        ld hl,(PCR+PC_BUFP)
        ld de,PF_CF
        add hl,de
        ld (hl),a
        pop de
        ret

pq_mate:                        ; HL -> the other layer of the row before (the same y, x, EC): its result again
        ld (PCR+PC_RP),hl       ; (PF_C*); its slot noted as the row before's (IX kept: pq_row1's piece)
        ld hl,(PCR+PC_BUFP)
        ld de,PF_CF
        add hl,de
        ld a,(hl)
        cp 2
        ret z                   ; (met none, as the row before)
        cp 1
        jr z,pmt0
        ld hl,(PCR+PC_RP)       ; (0: the row before went the general way: this one too)
        ld a,(PCR+PC_NEAR)
        rla
        jp c,pq_row1
        jp pq_row
pmt0:
        push ix
        call pmt_go
        pop ix
        ret
pmt_go:
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)               ; DE: the left keep bytes
        inc hl
        ld c,(hl)
        inc hl
        ld b,(hl)               ; BC: the right's
        inc hl
        ld a,(hl)
        ld (PCR+PC_W0),a
        inc hl
        ld (PCR+PC_RN),a        ; (overwritten below)
        add a,(hl)
        ld (PCR+PC_W1),a
        ld a,(hl)
        ld (PCR+PC_RN),a
        push bc
        pop ix
        push de
        call pq_rel             ; its slot: noted masked now; masked before, its old lines written too
        call pq_bit
        ld hl,PCR+PC_NB
        add hl,de
        ld a,(hl)
        or c
        ld (hl),a
        ld hl,(PCR+PC_MSP)
        inc hl
        add hl,de
        ld a,(hl)
        and c
        pop de
        jr z,pmt1
        push de
        call pq_old             ; (widened: the general way)
        pop de
        ld a,(PCR+PC_W0)
        ld hl,(PCR+PC_BUFP)
        ld bc,PF_CW0
        add hl,bc
        cp (hl)
        jr nz,pmt_slow
        ld a,(PCR+PC_W1)
        ld hl,PCR+PC_W0
        sub (hl)
        ld hl,PCR+PC_RN
        cp (hl)
        jr nz,pmt_slow
pmt1:
        push de
        call pq_va
        call pq_src
        pop de
        ld a,(PCR+PC_W0)
        ld c,a
        ld a,(PCR+PC_RN)
        ld b,a
        ld a,(PCR+PC_POOL)
tpw_fuse2:
        call pq_fw
tpw_fend2:
        ret
pmt_slow:
        ld a,1
        jp pq_wrow

pq_fw:                          ; (F8a5) pc_fuse's call (HL -> the row's pool entry, A = PC_POOL, DE -> the left
        bit 7,a                 ; column's keep bytes, IX -> the right's, C = the first line, B = the lines, PC_VA):
        jp z,PCFUSEX            ; a turned row (DR_MIR) as fast: its lines into the buffer (pc_get, 8000h kept),
        push de                 ; then each output column's byte from the other column's, its bits reversed
        push bc                 ; (BITREV), ANDed with its keep byte, straight to the VDP (pq_wrow's pq_mir, pq_and
        ld de,(PCR+PC_BUFP)     ; and OTIRs in one pass); IX, IY kept
        and 1
        call PCGETX
        ld hl,(PCR+PC_VA)
        ld a,7
        call vram_ati
        pop bc
        pop de
        push bc
        ld a,c
        add a,16                ; (the left column: the right's bytes)
        call pfw_col
        ld hl,(PCR+PC_VA)
        ld de,16
        add hl,de
        ld a,7
        call vram_ati
        pop bc
        push ix
        pop de
        ld a,c                  ; (the right column: the left's)
pfw_col:                        ; A = the buffer's line, DE -> the keep bytes, B lines (IX kept)
        push iy
        push de
        pop iy
        ld hl,(PCR+PC_BUFP)
        add a,l
        ld e,a
        adc a,h
        sub e
        ld d,a                  ; DE -> the buffer's line
        ld h,BITREV/256
pfw1:
        ld a,(de)               ; (87 T-states a byte)
        ld l,a
        ld a,(hl)
        and (iy+0)
        out (VDP_DATA),a
        inc de
        inc iy
        djnz pfw1
        pop iy
        ret

pq_src:                         ; HL = the row PC_RP's source entry (PC_SRC + its offset from PC_ROW; DE kept)
        push de
        ld hl,(PCR+PC_RP)
        ld de,(PCR+PC_ROW)
        or a
        sbc hl,de
        ld de,(PCR+PC_SRC)
        add hl,de
        pop de
        ret

pq_row:                         ; HL -> a row in the near pieces' band: when it meets one, its lines met (and those
        ld (PCR+PC_RP),hl       ; its slot held masked) written from its source with the keep bytes ANDed; its slot
        call pq_src             ; noted in PC_NB, its lines in PC_NL0 .. NL1
        inc hl
        inc hl
        inc hl
        ld a,(hl)               ; (its EC byte: x - 32)
        ld hl,(PCR+PC_RP)
        inc hl
        ld c,(hl)
        ld b,0
        rla
        jr nc,pw0
        ld hl,-32
        add hl,bc
        ld b,h
        ld c,l
pw0:
        ld (PCR+PC_RX),bc       ; its x on the plane
        ld hl,(PCR+PC_RP)
        ld a,(PCR+PC_VREF)
        ld c,a
        ld a,(hl)
        inc a
        sub c
        ld (PCR+PC_RT),a        ; its first line's distance from PC_VREF (17-231 for a row in the view)
        ld a,16
        ld (PCR+PC_RA),a
        xor a
        ld (PCR+PC_RB),a
        dec a
        ld (PCR+PC_MC),a        ; (none met yet)
        ld a,(PCR+PC_NEAR)
        ld b,0                  ; (the piece's index in the view)
        ld ix,PCR+PC_VIEW
pw1:                            ; the near pieces: the one met (PC_MC), the lines met (their union)
        srl a
        jr nc,pw2
        push af
        push bc
        call pq_meet
        call c,pq_mspn          ; (F8a3) met where the piece is clear on those lines: not met
        pop bc
        jr nc,pw1b
        ld a,(PCR+PC_MC)
        inc a
        ld a,b
        jr z,pw1a
        ld a,080h
pw1a:
        ld (PCR+PC_MC),a
        ld a,(PCR+PC_R0)
        ld hl,PCR+PC_RA
        cp (hl)
        jr nc,pw1c
        ld (hl),a
pw1c:
        ld hl,PCR+PC_RN
        add a,(hl)
        ld hl,PCR+PC_RB
        cp (hl)
        jr c,pw1b
        ld (hl),a
pw1b:
        pop af
pw2:
        jr z,pw3
        inc b
        ld de,PV_LEN
        add ix,de
        jr pw1
pw3:
        ld a,(PCR+PC_MC)
        inc a
        jr nz,pw3a
        ld a,2                  ; (none met)
        jp pq_cf
pw3a:
        ld a,(PCR+PC_RB)        ; the owner's lines masked now
        ld (PCR+PC_W1),a
        ld hl,PCR+PC_NL1
        cp (hl)
        jr c,pw4
        ld (hl),a
pw4:
        ld a,(PCR+PC_RA)
        ld (PCR+PC_W0),a
        ld hl,PCR+PC_NL0
        cp (hl)
        jr nc,pw5
        ld (hl),a
pw5:
        call pq_rel             ; its slot: noted masked now; masked before, its old lines written too
        call pq_bit
        ld hl,PCR+PC_NB
        add hl,de
        ld a,(hl)
        or c
        ld (hl),a
        ld hl,(PCR+PC_MSP)
        inc hl
        add hl,de
        ld a,(hl)
        and c
        call nz,pq_old
        ld a,(PCR+PC_MC)        ; one piece, its lines the ones met: the fused write (pq_fw; F8a5: turned too)
        cp 080h
        jr nc,pw_slow
        ld b,a
        ld a,(PCR+PC_W0)
        ld hl,PCR+PC_RA
        cp (hl)
        jr nz,pw_slow
        ld a,(PCR+PC_W1)
        inc hl
        cp (hl)
        jr nz,pw_slow
        ld a,b
        add a,a
        add a,a
        add a,a
        sub b                   ; (x PV_LEN 7)
        ld e,a
        ld d,0
        ld ix,PCR+PC_VIEW
        add ix,de
        call pq_meet            ; (F8a3: its PC_DX, PC_M0, PC_RN again: a piece after it may have been met
        call pq_strips          ; where it is clear, pq_mspn) DE -> the left column's keep bytes, IX -> the right's
        ld a,1
        call pq_cset
        push de
        call pq_va
        call pq_src
        pop de
        ld a,(PCR+PC_W0)
        ld c,a
        ld a,(PCR+PC_RN)
        ld b,a
        ld a,(PCR+PC_POOL)
tpw_fuse:
        call pq_fw
tpw_fend:
        ret
pw_slow:
        xor a
        call pq_cf
        ld a,1
        jp pq_wrow

pq_rel:                         ; A = the row PC_RP's slot within the owner's (its pattern / 4 - PC_BASE)
        ld hl,(PCR+PC_RP)
        inc hl
        inc hl
        ld a,(hl)
        rrca
        rrca
        and 03Fh
        ld hl,PCR+PC_BASE
        sub (hl)
        ret

pq_bit:                         ; A = a slot within the owner's: DE = its byte (0-2), C = its bit
        ld c,a
        rrca
        rrca
        rrca
        and 01Fh
        ld e,a
        ld d,0
        ld a,c
        and 7
        push de
        ld e,a
        ld hl,pq_bits
        add hl,de
        ld c,(hl)
        pop de
        ret
pq_bits:
        db 1,2,4,8,16,32,64,128

pq_old:                         ; PC_W0 .. PC_W1 widened to the owner's lines masked before (PC_MSP: bits 0-3 the
        ld hl,(PCR+PC_MSP)      ; first, 4-7 the last)
        ld a,(hl)
        and 0Fh
        ld hl,PCR+PC_W0
        cp (hl)
        jr nc,pqo1
        ld (hl),a
pqo1:
        ld hl,(PCR+PC_MSP)
        ld a,(hl)
        rrca
        rrca
        rrca
        rrca
        and 0Fh
        inc a
        ld hl,PCR+PC_W1
        cp (hl)
        ret c
        ld (hl),a
        ret

pq_back:                        ; A = a slot masked before and met no more (within the owner's): its row's old
        ld hl,PCR+PC_BASE       ; lines written from its source, NC; no row of it now: the set's picture dropped,
        add a,(hl)              ; C (uploaded again whole when the set is next written)
        add a,a
        add a,a
        ld c,a                  ; (its pattern)
        ld a,(PCR+PC_N)
        or a
        jr z,pqk_drop
        ld b,a
        ld hl,(PCR+PC_ROW)
        inc hl
        inc hl
pqk1:
        ld a,(hl)
        cp c
        jr z,pqk2
        inc hl
        inc hl
        inc hl
        inc hl
        djnz pqk1
pqk_drop:
        ld a,(PCR+PC_POOL)
        or a
        jr nz,pqk_e
        ld a,(PCQX+PC_SET)       ; RoboCop: set_comp FFh (rs_upload sends the composition again)
        ld e,a
        ld d,0
        ld hl,set_comp
        add hl,de
        ld (hl),0FFh
        scf
        ret
pqk_e:
        push iy                 ; a block: DR_SETPIC FFFFh (en_upload sends the picture again)
        pop hl
        ld de,DR_SETPIC
        add hl,de
        ld a,(PCQX+PC_SET)
        ld e,a
        ld d,0
        add hl,de
        add hl,de
        ld (hl),0FFh
        inc hl
        ld (hl),0FFh
        scf
        ret
pqk2:
        dec hl
        dec hl
        ld (PCR+PC_RP),hl
        ld hl,(PCR+PC_MSP)
        ld a,(hl)
        and 0Fh
        ld (PCR+PC_W0),a
        ld a,(hl)
        rrca
        rrca
        rrca
        rrca
        and 0Fh
        inc a
        ld (PCR+PC_W1),a
        ld a,(PCR+PC_POOL)      ; (turned: through the buffer)
        rla
        jr c,pqk_slow
        call pq_va
        call pq_n
        ld a,(PCR+PC_W0)
        ld c,a
        ld hl,(PCR+PC_BLOB)     ; (keep bytes FFh both: the 16 before the blob)
        ld de,-16
        add hl,de
        push hl
        pop ix
        ex de,hl
        call pq_src
        ld a,(PCR+PC_POOL)
        call PCFUSEX
        or a
        ret
pqk_slow:
        xor a
        call pq_wrow
        or a
        ret

pq_meet:                        ; IX -> a piece in the view, the row's PC_RX, PC_RT: C when they meet (then PC_DX:
        ld hl,(PCR+PC_RX)       ; dx = the row's x - the piece's, -15 .. 8 wb - 1; PC_R0 the row's first line met,
        ld e,(ix+PV_SX)         ; PC_M0 the piece's, PC_RN the lines); across first (the rows tested lie in the
        ld d,(ix+PV_SX+1)       ; pieces' band)
        or a
        sbc hl,de
        push hl
        ld de,15
        add hl,de
        bit 7,h
        jr nz,pqm_no            ; left of it
        ld a,(ix+PV_WB)         ; (HL = dx + 15, 0 on)
        add a,a
        add a,a
        add a,a
        add a,15
        ld e,a
        ld d,0
        or a
        sbc hl,de
        jr nc,pqm_no            ; right of it
        ld a,(PCR+PC_RT)        ; down (the lines as distances from PC_VREF, 16-248: no wrap)
        sub (ix+PV_PL)
        jr c,pqm1               ; (the row's first line above the piece's)
        cp (ix+PV_H)
        jr nc,pqm_no
        ld (PCR+PC_M0),a        ; the row's top within the piece: rows 0.. of the sprite, the piece's A..
        ld c,a
        xor a
        ld (PCR+PC_R0),a
        ld a,(ix+PV_H)
        sub c                   ; rows left in the piece
        cp 16
        jr c,pqm3
        ld a,16
        jr pqm3
pqm1:
        neg                     ; the piece's top within the sprite's 16 lines: sprite rows A.., the piece's 0..
        cp 16
        jr nc,pqm_no
        ld (PCR+PC_R0),a
        ld c,a
        xor a
        ld (PCR+PC_M0),a
        ld a,16
        sub c                   ; the sprite's rows left
        cp (ix+PV_H)
        jr c,pqm3
        ld a,(ix+PV_H)
pqm3:
        ld (PCR+PC_RN),a
        pop hl
        ld (PCR+PC_DX),hl
        scf
        ret
pqm_no:
        pop hl
        or a
        ret

pq_wrow:                        ; the row PC_RP (its source: pq_src): its lines PC_W0 .. PC_W1 - 1 of both columns
        ld c,a                  ; written to its pattern in the set being written, from its source (turned with
        call pq_n               ; DR_MIR); A = 1: with the keep bytes of the pieces it meets ANDed (no line: none)
        ret z
        ret c
        ld a,c
        push af
        call pq_src
        ld a,(PCR+PC_W0)
        ld c,a
        ld de,(PCR+PC_BUFP)
        ld a,(PCR+PC_POOL)
        and 1
tpw_get:
        call PCGETX             ; (the fixed code: the pool at A000h, then FAR7 back; 8000h kept)
tpw_mir:
        ld a,(PCR+PC_POOL)
        rla
        call c,pq_mir
        pop af
        or a
        jr z,pwr_out
tpw_and:
        ld a,(PCR+PC_NV)
        ld b,a
        ld ix,PCR+PC_VIEW
pwr1:
        push bc
        call pq_meet
        call c,pq_and
        ld de,PV_LEN
        add ix,de
        pop bc
        djnz pwr1
pwr_out:                        ; to VRAM: the pattern (set 0 1F000h, set 1 1E000h: A16-A14 7) + W0, then + 16 + W0
        ld hl,(PCR+PC_RP)
        inc hl
        inc hl
        ld l,(hl)
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        ld a,(PCQX+PC_SET)
        or a
        ld a,030h
        jr z,pwo1
        ld a,020h
pwo1:
        add a,h
        ld h,a
        ld a,(PCR+PC_W0)
        ld e,a
        ld d,0
        add hl,de
        push hl
        ld a,7
        call vram_ati
        ld hl,(PCR+PC_BUFP)
        add hl,de
        call pq_n
        ld c,VDP_DATA
        otir
        pop hl
        ld de,16
        add hl,de
        ld a,7
        call vram_ati
        ld hl,(PCR+PC_BUFP)
        ld a,(PCR+PC_W0)
        add a,16
        ld e,a
        ld d,0
        add hl,de
        call pq_n
        ld c,VDP_DATA
        otir
tpw_end:
        ret

pq_n:                           ; B = the lines written (PC_W1 - PC_W0; Z none, C: W1 before W0)
        ld a,(PCR+PC_W0)
        ld b,a
        ld a,(PCR+PC_W1)
        sub b
        ld b,a
        ret

pq_mir:                         ; the buffer's lines W0 .. W1 - 1 turned the other way (DR_MIR: the columns swapped,
        ld hl,(PCR+PC_BUFP)     ; each byte's bits reversed through BITREV)
        ld a,(PCR+PC_W0)
        ld e,a
        ld d,0
        add hl,de
        call pq_n
pmi1:
        push bc
        ld e,(hl)
        ld d,BITREV/256
        ld a,(de)
        ld c,a                  ; (the left byte reversed)
        push hl
        ld de,16
        add hl,de
        ld e,(hl)
        ld d,BITREV/256
        ld a,(de)               ; (the right one)
        ld (hl),c
        pop hl
        ld (hl),a
        inc hl
        pop bc
        djnz pmi1
        ret

pq_and:                         ; IX -> a piece met (pq_meet): its keep bytes ANDed into the row's buffer, the left
        push ix                 ; column's lines R0.. and the right's 16 + R0..
        call pq_strips
        ld hl,(PCR+PC_BUFP)
        ld a,(PCR+PC_R0)
        ld c,a
        ld b,0
        add hl,bc
        push hl
        ld a,(PCR+PC_RN)
        ld b,a
        call pqa_col
        pop hl
        ld bc,16
        add hl,bc
        push ix
        pop de
        ld a,(PCR+PC_RN)
        ld b,a
        call pqa_col
        pop ix
        ret

pq_strips:                      ; IX -> a piece met (PC_M0, PC_DX: dx = 8 k + s): DE -> the left column's keep bytes
        if PC_1B
        call p1_keys            ; (TRX1) its keep bytes made from the 1-bit strips
        push hl
        pop ix
        ret
        else
        push iy                 ; (strip (s, k) from the piece's line CUT + M0; k -2: the 16 FFh bytes before the
        call pq_main            ; blob), IX -> the right's (strip (s, k + 1); k + 1 = wb: the FFh bytes); F8a: the
        ld l,(ix+PV_IDX)        ; record and the table read in the blob's bank, then the bank s's strips lie in
        ld h,0                  ; mapped (each starts with the 16 FFh bytes)
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,(PCR+PC_BLOB)
        add hl,de
        inc hl
        push hl
        pop iy                  ; IY -> its record
        ld hl,(PCR+PC_DX)
        ld a,l
        and 7
        ld b,a                  ; B: s
        sra h
        rr l
        sra h
        rr l
        sra h
        rr l
        inc l
        ld c,l                  ; C: k + 1 (-1 .. wb)
        ld l,(iy+PB_OFF)
        ld h,(iy+PB_OFF+1)
        add hl,de               ; HL -> its shape's table (DE: the blob)
        ld e,b
        ld d,0
        add hl,de
        add hl,de
        add hl,de               ; HL -> s's entry: its bank (from the blob's), its offset
        ld a,(sh_8)
        add a,(hl)
        push af
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld hl,(PCR+PC_BLOB)     ; strip (s, -1) at the line: the blob + its offset + CUT + M0
        add hl,de
        ld e,(ix+PV_CUT)
        ld d,0
        add hl,de
        ld a,(PCR+PC_M0)
        ld e,a
        add hl,de
        ld e,(iy+PB_H)          ; (DE: a strip's bytes)
        ld b,(iy+PB_WB)         ; (B: wb)
        pop af
        call map8               ; (the record no more read)
        ld a,c
        or a
        jp m,pqs_l2
        jr z,pqs4
pqs3:
        add hl,de
        dec a
        jr nz,pqs3              ; HL -> strip (s, k)
pqs4:
        push hl
        add hl,de               ; strip (s, k + 1): a right byte while k + 1 < wb
        ld a,c
        cp b
        jr c,pqs5
        ld hl,(PCR+PC_BLOB)
        ld de,-16
        add hl,de
pqs5:
        push hl
        pop ix
        pop de
        pop iy
        ret
pqs_l2:                         ; (k -2: the left the FFh bytes, the right strip (s, -1))
        push hl
        pop ix
        ld hl,(PCR+PC_BLOB)
        ld de,-16
        add hl,de
        ex de,hl
        pop iy
        ret
        endif

pq_va:                          ; PC_VA: the VRAM address (A13-A0, A16-A14 7) of the row PC_RP's pattern's line W0
        ld hl,(PCR+PC_RP)       ; in the set being written (set 0 1F000h, set 1 1E000h)
        inc hl
        inc hl
        ld l,(hl)
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        ld a,(PCQX+PC_SET)
        or a
        ld a,030h
        jr z,pva1
        ld a,020h
pva1:
        add a,h
        ld h,a
        ld a,(PCR+PC_W0)
        ld e,a
        ld d,0
        add hl,de
        ld (PCR+PC_VA),hl
        ret

pqa_col:                        ; DE -> a strip, HL -> the buffer's line, B lines: ANDed in
        ld a,(de)
        and (hl)
        ld (hl),a
        inc de
        inc hl
        djnz pqa_col
        ret

        if PC_1B
; (TRX1) the R800's map 3 (msx/pieces_r8.asm): the 1-bit strips (tools/mkrom.py pieces_blob with onebit: a shape's
; column j's h bytes, bit 7 its first pixel, 1 opaque, at its table's offset + j h, j 0 .. wb - 1; every s's entry
; the same). A row's keep bytes are made at run time, for each line met: the left column's
; ~((c(k) << 8 | c(k + 1)) << s) >> 8 and the right's ~((c(k + 1) << 8 | c(k + 2)) << s) >> 8, c(j) none outside
; 0 .. wb - 1 (the same bytes as pieces_blob's pre-shifted strips (s, k) and (s, k + 1)). The loop runs in RAM
; (P1_RAM: the R800 reads the cartridge slowly), beside the stubs that map FAR24 back after the fixed code's pc_get
; and pc_fuse (which map FAR7 back).
p1_tpl:                         ; (copied to P1_RAM by p1_init; relative jumps only)
p1_tget:
        db 0CDh                 ; P1_GET: call pc_get, as bytes (run from RAM only, where p1_trm maps FAR24 back:
        dw pc_get               ;   tools/banklint.py would read a plain call from FAR24 that leaves FAR7 mapped)
        jr p1_trm
p1_tfuse:
        db 0CDh                 ; P1_FUSE: call pc_fuse (the same)
        dw pc_fuse
p1_trm:
        ld a,FAR24_BANK         ; (mapa's two stores, sh_a first; F kept)
        ld (sh_a),a
        ld (BANK_A000),a
        ret
p1_trun:                        ; P1_RUN: BC -> column k, DE -> column k + 1, IX -> column k + 2 (P1_ZERO outside the
        ld a,(bc)               ; piece), each at the row's first line met; HL' -> P1_BUF (32-aligned), B' the lines
        ld h,a
        ld a,(de)
        ld l,a
p1_j1:  jr p1_s1                ; (its offset 7 - s, written by p1_keys: s doublings)
p1_s1:  add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld a,h
        cpl
        ex af,af'
        ld a,(de)
        ld h,a
        ld a,(ix+0)
        ld l,a
p1_j2:  jr p1_s2
p1_s2:  add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld a,h
        cpl
        inc bc
        inc de
        inc ix
        exx
        set 4,l
        ld (hl),a               ; (the right's keep byte at P1_BUF + 16 + i)
        res 4,l
        ex af,af'
        ld (hl),a               ; (the left's at P1_BUF + i)
        inc l
        dec b
        exx
        jr nz,p1_trun
        ret
p1_tend:
        if (p1_tget-p1_tpl) | (p1_tfuse-p1_tpl-5) | (p1_trun-p1_tpl-17) | (P1_RAM+p1_tend-p1_tpl > P1_END) | (P1_BUF & 31)
        error "msx/pieces.asm p1_tpl: its stubs off msx/pieces_r8.asm's P1_GET, P1_FUSE, P1_RUN, past P1_END, or P1_BUF unaligned"
        endif

p1_init:                        ; (x_pc_init on map 3) P1_RAM's code, P1_ZERO's zero bytes
        ld hl,p1_tpl
        ld de,P1_RAM
        ld bc,p1_tend-p1_tpl
        ldir
        ld hl,P1_ZERO
        ld b,16
        xor a
p1i1:
        ld (hl),a
        inc hl
        djnz p1i1
        ret

p1_keys:                        ; (pr1d, pq_strips) IX -> a piece met (PC_DX: dx = 8 k + s, PC_M0, PC_RN): DE -> the
        push iy                 ; left column's keep bytes (P1_BUF), HL -> the right's (P1_BUF + 16), made for the
        push ix                 ; row's PC_RN lines; the strips' bank at 8000h (IX, IY kept; A, BC spent)
        call pq_main            ; (the blob's bank: its records and tables)
        ld l,(ix+PV_IDX)
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,(PCR+PC_BLOB)
        add hl,de
        inc hl
        push hl
        pop iy                  ; IY -> its record
        ld l,(iy+PB_OFF)
        ld h,(iy+PB_OFF+1)
        add hl,de               ; HL -> its shape's table
        ld a,(hl)               ; (its entry's bank byte: k, the shape's place in p1_shp)
        ld l,a
        add a,a
        add a,l
        ld l,a
        ld h,0
        ld de,p1_shp
        add hl,de
        ld a,(hl)
        ld (P1_BK),a            ; (its strips' bank: a far bank's tail, tools/mkrom.py)
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        ex de,hl                ; HL -> its column 0 at 8000h
        ld e,(ix+PV_CUT)
        ld d,0
        add hl,de
        ld a,(PCR+PC_M0)
        ld e,a
        add hl,de               ; HL -> column 0 at the row's first line met
        ld e,(iy+PB_H)          ; DE: h
        ld a,(iy+PB_WB)
        ld (P1_WB),a
        or a
        sbc hl,de
        or a
        sbc hl,de
        push hl                 ; (column -2's place)
        ld hl,(PCR+PC_DX)       ; s = dx and 7; k + 2 = (dx + 16) / 8 (dx -15 .. 8 wb - 1)
        ld a,l
        and 7
        ld c,a
        ld a,7
        sub c                   ; (the doublings left out: 7 - s)
        ld (P1_RUN+p1_j1-p1_trun+1),a
        ld (P1_RUN+p1_j2-p1_trun+1),a
        ld bc,16
        add hl,bc
        srl h
        rr l
        srl h
        rr l
        srl h
        rr l
        ld a,l
        sub 2
        ld (P1_K),a             ; k (-2, -1: FEh, FFh, past every wb)
        ld b,l                  ; B: k + 2
        pop hl
        inc b
        jr p1k2
p1k1:
        add hl,de
p1k2:
        djnz p1k1               ; HL -> column k's place
        ld a,(P1_K)
        ld c,a                  ; C: j, from k
        ld ix,P1_COL
        ld b,3
p1k3:
        ld a,(P1_WB)
        cp c
        jr c,p1k4
        jr z,p1k4
        ld (ix+0),l             ; (0 <= j < wb: the column's place)
        ld (ix+1),h
        jr p1k5
p1k4:
        ld (ix+0),P1_ZERO&255   ; (outside the piece: the zero bytes)
        ld (ix+1),P1_ZERO/256
p1k5:
        add hl,de
        inc ix
        inc ix
        inc c
        djnz p1k3
        ld a,(PCR+PC_RN)
        or a
        jr z,p1k6
        exx
        push bc
        push de
        push hl
        ld hl,P1_BUF
        ld b,a
        exx
        ex af,af'
        push af
        ex af,af'
        ld a,(P1_BK)
        call map8               ; (the strips' bank)
        ld bc,(P1_COL)
        ld de,(P1_COL+2)
        ld ix,(P1_COL+4)
        call P1_RUN
        ex af,af'
        pop af
        ex af,af'
        exx
        pop hl
        pop de
        pop bc
        exx
p1k6:
        call pq_main            ; (the blob's bank at 8000h again: its records, and pq_back's 16 FFh bytes before it,
        pop ix                  ; which the far banks holding the strips lack)
        pop iy
        ld de,P1_BUF
        ld hl,P1_BUF+16
        ret
        endif
