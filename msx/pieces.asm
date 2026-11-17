; msx/pieces.asm (included by msx/far7.asm, run from FAR7_BANK at A000h; F5's b5): map 2's scenery pieces in
; front of the sprites, SC-01 and SC-02 (MAP2_TRUTH.md 4.2 and 2.9: the rubble $0B and the railings $0A are in
; the arcade's draw list 4, in front of every sprite: the rubble covers RoboCop's boots, the thugs' and the
; hostage's feet).
; - The pieces are drawn into the map's tiles (tools/levelprops.py). Where a piece is opaque, the patterns of
;   RoboCop's sprites and of both draw blocks' (the enemies, the hostage: the street slot's block) are masked in
;   the set being written, so the tiles' piece shows through them: no sprite taken on any line, no flicker. The
;   projectiles' and the ITEM marker's patterns are shared by several rows and stay whole; the VDP's pictures
;   (the movers, the drum, D's projectiles, the explosion) are drawn over the pieces as before.
; - The blob (tools/mkrom.py pieces_blob, from tools/levelprops.py's .pieces; pc_tab: its bank and address at
;   8000h, 0 none): its count, then a record a piece (PB_*), then the masks (rows of bytes, bit 7 the leftmost
;   pixel).
; - Each picture (x_pc_mask, from msx/frame.asm picture after robo_sprites): the pieces in the view, then for
;   RoboCop and each draw block a key a set (PCK_*: the composition or picture the set's patterns hold with
;   masks, FFh / FFFFh none; the block's cuts; the first row's world-relative x and page line):
;   - no row meets a piece and the set holds no masks: nothing;
;   - the set holds masks for this picture at this place: nothing (or, a block's cuts changed, its rows masked
;     again: a mask is idempotent);
;   - the set holds masks of another place or picture: its patterns uploaded again whole (set_comp or DR_SETPIC
;     cleared, rs_upload or en_upload through the fixed code's pc_up), then masked where they meet a piece now;
;   - masking a row: the 32 bytes of its pattern read from VRAM, ANDed with the inverse of each piece's opaque
;     bits at its place, written back.

PB_X0:     equ 0               ; a piece's record: world x of its first column, of the column after its last,
PB_X1:     equ 2               ;   world y of its first row, of the row after its last (words),
PB_Y0:     equ 4
PB_Y1:     equ 6
PB_H:      equ 8               ;   its rows, its bytes a row,
PB_WB:     equ 9
PB_OFF:    equ 10              ;   its mask's offset in the blob (a word), the last column + 1 of the
PB_MX1:    equ 12              ;   pieces up to it (a word: the scan's start, pq_view)
PB_LEN:    equ 14              ; (tools/mkrom.py PB_LEN)
PV_SX:     equ 0               ; a piece in the view (PC_VIEW): its first column on the sprite plane (a word),
PV_PL:     equ 2               ;   its first row within the view's lines (as a distance from PC_VREF), those
                               ;   rows, its bytes a row, the mask's row for its first (8000h on)
PV_H:      equ 3
PV_WB:     equ 4
PV_M:      equ 5
PV_LEN:    equ 7
PCR:       equ PAL_RAM+SDR_PC  ; (maps 2-7: msx/ram.inc PC_*)

x_pc_init:                      ; (x_game_init, maps 2-7) no set holds masks; the scan from the first piece
        ld hl,PCR+PCK_R
        ld b,PCK_LEN
        ld a,0FFh
pqi1:
        ld (hl),a
        inc hl
        djnz pqi1
        xor a
        ld (PCR+PC_FIRST),a
        ret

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
        ret z
        ld (PCR+PC_BANK),a
        call map8
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        call pq_view
        ld a,(spr_set)
        xor 1
        ld (PCR+PC_SET),a
        ld e,a
        ld a,(PCR+PC_NV)        ; no piece in the view and no mask in the set: nothing to do
        or a
        jr nz,pqm_go
        ld d,a
        ld hl,PCR+PCK_R
        add hl,de
        add hl,de
        add hl,de
        add hl,de
        ld a,(hl)               ; (RoboCop's: FFh none)
        ld hl,PCR+PCK_E
        add hl,de
        add hl,de
        add hl,de
        add hl,de
        add hl,de
        add hl,de
        and (hl)                ; (the street block's picture: FFFFh none)
        inc hl
        and (hl)
        ld de,12-1
        add hl,de
        and (hl)                ; (the slot up high's)
        inc hl
        and (hl)
        inc a
        ret z
pqm_go:
        call pq_robo
        ld a,(n_robo)           ; the enemies' rows follow his in sat_buf (msx/robosprites.asm en_emit): the
        ld iy,db_blk+DB_LEN     ; slot up high's first, then the street slot's
        ld hl,PCR+PCK_E+12
        call pq_blk
        ld a,(n_robo)
        ld hl,db_blk+DB_LEN+DR_NROWS
        add a,(hl)
        ld iy,db_blk
        ld hl,PCR+PCK_E
        jp pq_blk

pq_view:                        ; DE -> the blob: the pieces whose box meets the sprite plane's x -32..255 and the
        xor a                   ; view's lines (16 more each side) into PC_VIEW (PC_VMAX at most), and their band
        ld (PCR+PC_NV),a        ; of lines; the records are sorted by x (tools/mkrom.py): the scan starts at
        ld a,(de)               ; PC_FIRST (every piece before it left of the plane) and ends at the first right
        or a                    ; of it
        ret z
        ld (PCR+PC_BLOB),de
        ld hl,(spr_base)        ; the sprite plane's x 0 in world x: spr_base + 256
        inc h
        ld (PCR+PC_T0),hl
        ld de,-32
        add hl,de
        ld (PCR+PC_T1),hl       ; (its -32)
        ld de,256+32
        add hl,de
        ld (PCR+PC_T2),hl       ; (its 256)
        ld hl,(cam_y)           ; the view's first line in world y: cam_y + st_viewy
        ld a,(st_viewy)
        ld e,a
        ld d,0
        add hl,de
        ld de,-16
        add hl,de
        ld (PCR+PC_T3),hl
        ld a,l
        sub 16
        ld (PCR+PC_VREF),a      ; (a page line's place in the band: its distance from the view's first - 32)
        ld de,PLAY_H+32
        add hl,de
        ld (PCR+PC_T4),hl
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
        ld hl,000FFh
        ld (PCR+PC_VB0),hl      ; (the band empty: VB0 FFh, VB1 0)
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
        ld l,(ix+PB_Y0)         ; (T3 - 16: 16 .. 248), their count, and the mask's first row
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
        ld a,(PCR+PC_VB0)       ; the band: the first distance, the end
        cp b
        jr c,pqv4
        ld a,b
        ld (PCR+PC_VB0),a
pqv4:
        ld a,b
        add a,e
        ld d,a
        ld a,(PCR+PC_VB1)
        cp d
        jr nc,pqv5
        ld a,d
        ld (PCR+PC_VB1),a
pqv5:
        push hl
        ld l,(ix+PB_OFF)        ; the mask's first row within: the blob + its offset + C wb
        ld h,(ix+PB_OFF+1)
        ld de,(PCR+PC_BLOB)
        add hl,de
        ld e,(ix+PB_WB)
        ld d,0
        inc c
        jr pqv7
pqv6:
        add hl,de
pqv7:
        dec c
        jr nz,pqv6
        ex de,hl
        pop hl
        ld (hl),e
        inc hl
        ld (hl),d
        inc hl                  ; (the next entry: PV_LEN 7)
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
pqv_band:                       ; the band's first line - 15: a row whose 16 lines miss the band meets no piece
        ld a,(PCR+PC_NV)
        or a
        ret z
        ld a,(PCR+PC_VB0)
        sub 15
        ld (PCR+PC_VB0),a       ; (16 on: 1 on)
        ret

pq_rec:                         ; A = a piece's index: IX -> its record (PB_LEN 14 bytes)
        ld l,a
        ld h,0
        add hl,hl
        ld e,l
        ld d,h
        add hl,hl
        add hl,hl
        add hl,hl
        or a
        sbc hl,de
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

pq_robo:                        ; RoboCop: his rows (sat_buf on, n_robo), their EC bits in row_src
        ld hl,sat_buf
        ld (PCR+PC_ROW),hl
        ld hl,row_src+3
        ld (PCR+PC_EC),hl
        ld hl,(anchor16)
        ld (PCR+PC_AX),hl
        ld a,(n_robo)
        ld (PCR+PC_N),a
        call pq_need            ; C: a row meets a piece; PC_KX, PC_KY: the first row's place
        sbc a,a
        ld (PCR+PC_NEED),a
        ld a,(PCR+PC_SET)
        ld e,a
        ld d,0
        add a,a
        add a,a
        ld c,a
        ld b,d
        ld ix,PCR+PCK_R
        add ix,bc               ; IX -> the set's key: composition, x (word), y
        ld a,(ix+0)
        cp 0FFh
        jr z,pqr_clean          ; the set holds no masks
        ld hl,set_comp
        add hl,de
        ld a,(hl)
        cp (ix+0)
        jr nz,pqr_whole         ; uploaded since: its patterns are whole
        ld a,(PCR+PC_NEED)
        or a
        jr z,pqr_up
        call pq_same            ; Z: the same place
        ret z
pqr_up:                         ; masks of another place: his masked slots (PC_RMS) whole again, from their source
        push ix
        call pq_rms             ; HL -> the set's bits
        ld c,0                  ; C: the slot
pqu1:
        ld a,c
        and 7
        jr nz,pqu2
        ld b,(hl)               ; (a byte of bits each 8 slots)
        ld (hl),0
        inc hl
pqu2:
        srl b
        jr nc,pqu3
        push bc
        push hl
        ld a,c
        call pc_src             ; (FAR7 back)
        ld a,(PCR+PC_BANK)
        call map8
        pop hl
        pop bc
        push bc
        push hl
        ld a,c
        add a,a
        add a,a
        call pq_wr              ; its pattern whole
        pop hl
        pop bc
pqu3:
        inc c
        ld a,c
        cp 24
        jr c,pqu1
        pop ix
pqr_whole:
        ld (ix+0),0FFh
        call pq_rms
        xor a
        ld (hl),a
        inc hl
        ld (hl),a
        inc hl
        ld (hl),a
pqr_clean:
        ld a,(PCR+PC_NEED)
        or a
        ret z
        ld a,(r_comp)
        ld (ix+0),a
        call pq_key
        ld a,2                  ; (his rows' patterns from their source, PC_RMS kept)
        jp pq_apply2

pq_rms:                         ; HL -> RoboCop's masked slots' bits in the set being written (PC_RMS: 3 bytes a set)
        ld a,(PCR+PC_SET)
        ld e,a
        add a,a
        add a,e
        ld e,a
        ld d,0
        ld hl,PCR+PC_RMS
        add hl,de
        ret

pq_blk:                         ; IY -> a draw block, HL -> its keys (a set 6 bytes: picture (word, FFFFh
        push hl                 ; none), cuts, x (word), y), A = its first row in sat_buf
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        ld de,sat_buf
        add hl,de
        ld (PCR+PC_ROW),hl
        pop hl
        ld a,(PCR+PC_SET)
        ld c,a
        add a,a
        add a,c
        add a,a
        add a,2
        ld e,a
        ld d,0
        add hl,de
        push hl                 ; (the set's key + 2: picture at -2, cuts at 0, x at 1, y at 3)
        ld a,(iy+DR_NROWS)
        ld (PCR+PC_N),a
        ld a,(iy+DR_AX)
        ld (PCR+PC_AX),a
        ld a,(iy+DR_AX+1)
        ld (PCR+PC_AX+1),a
        push iy
        pop hl
        ld de,DR_RSRC+3
        add hl,de
        ld (PCR+PC_EC),hl
        call pq_need            ; (IX spent)
        sbc a,a
        ld (PCR+PC_NEED),a
        pop ix
        push iy                 ; HL -> the set's picture (DR_SETPIC + 2 set), DE -> its cuts
        pop hl
        ld de,DR_SETPIC
        add hl,de
        ld a,(PCR+PC_SET)
        ld e,a
        ld d,0
        add hl,de
        add hl,de
        push hl
        push iy
        pop hl
        ld de,DR_SETCUT
        add hl,de
        ld a,(PCR+PC_SET)
        ld e,a
        ld d,0
        add hl,de
        ex de,hl
        pop hl
        ld a,(ix-2)
        and (ix-1)
        inc a
        jr z,pqb_clean          ; the set holds no masks
        ld a,(hl)
        cp (ix-2)
        jr nz,pqb_clean         ; another picture uploaded since: whole
        inc hl
        ld a,(hl)
        dec hl
        cp (ix-1)
        jr nz,pqb_clean
        ld a,(PCR+PC_NEED)
        or a
        jr z,pqb_up
        push hl
        call pq_same
        pop hl
        jr nz,pqb_up
        ld a,(de)               ; the same place: its cuts uploaded some slots again (a mask is
        cp (ix+0)               ; idempotent)
        ret z
        ld (ix+0),a
        jp pq_apply
pqb_up:
        ld (hl),0FFh            ; masks of another place: the patterns again, whole (DR_SETPIC: none)
        inc hl
        ld (hl),0FFh
        push ix
        push iy
        ld a,(PCR+PC_SET)
        ld e,a
        ld hl,en_upload
        call pc_up
        pop iy
        pop ix
        ld (ix-2),0FFh
        ld (ix-1),0FFh
        ld a,(PCR+PC_BANK)
        call map8
        jr pqb_set
pqb_clean:
        ld a,(PCR+PC_NEED)
        or a
        ret z
pqb_set:
        ld a,(PCR+PC_NEED)
        or a
        ret z
        push iy                 ; the key: the set's picture and cuts now, the place
        pop hl
        ld de,DR_SETPIC
        add hl,de
        ld a,(PCR+PC_SET)
        ld e,a
        ld d,0
        add hl,de
        add hl,de
        ld a,(hl)
        ld (ix-2),a
        inc hl
        ld a,(hl)
        ld (ix-1),a
        push iy
        pop hl
        ld de,DR_SETCUT
        add hl,de
        ld a,(PCR+PC_SET)
        ld e,a
        ld d,0
        add hl,de
        ld a,(hl)
        ld (ix+0),a
        call pq_key
        jp pq_apply

pq_same:                        ; IX -> a key (its x at +1): Z when PC_KX, PC_KY are its place
        ld a,(PCR+PC_KX)
        cp (ix+1)
        ret nz
        ld a,(PCR+PC_KX+1)
        cp (ix+2)
        ret nz
        ld a,(PCR+PC_KY)
        cp (ix+3)
        ret

pq_key:                         ; IX -> a key: its place (x at +1, y at +3) from PC_KX, PC_KY
        ld a,(PCR+PC_KX)
        ld (ix+1),a
        ld a,(PCR+PC_KX+1)
        ld (ix+2),a
        ld a,(PCR+PC_KY)
        ld (ix+3),a
        ret

; --- the rows: PC_ROW -> the first (y, x, pattern, -), PC_EC -> its EC byte (bit 7; 4 bytes a row), PC_N rows
pq_need:                        ; C: a row meets a piece; PC_KX, PC_KY: the first row's world-relative x
        xor a                   ; (its x on the plane + spr_base) and its y
        ld (PCR+PC_APPLY),a
        ld a,(PCR+PC_N)
        or a
        ret z
        ld hl,(PCR+PC_ROW)
        ld a,(hl)
        ld (PCR+PC_KY),a
        call pq_x               ; DE = its x on the plane
        ld hl,(spr_base)
        add hl,de
        ld (PCR+PC_KX),hl
        ld a,(PCR+PC_NV)
        or a
        ret z
        ld b,a                  ; its anchor (PC_AX: the sprite plane's x) within 64 px of a piece across?
        ld ix,PCR+PC_VIEW
pqn1:
        ld hl,(PCR+PC_AX)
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
        jr c,pq_rows            ; near this one (64 px left of it .. 64 px into it): the rows
        ld a,(ix+PV_WB)
        add a,a
        add a,a
        add a,a
        ld e,a
        ld d,0
        or a
        sbc hl,de
        jr c,pq_rows            ; (.. 64 px right of it)
pqn2:
        ld de,PV_LEN
        add ix,de
        djnz pqn1
        or a
        ret

pq_apply:                       ; each row meeting a piece: its pattern masked (1: read from VRAM; 2, RoboCop's:
        ld a,1                  ; from its source, its slot's bit set in PC_RMS)
pq_apply2:
        ld (PCR+PC_APPLY),a
pq_rows:                        ; a tight pass over the rows: only a row whose 16 lines meet the pieces' band is
        ld a,(PCR+PC_N)         ; tested whole (pq_one); a hidden row (hide_y) lies past the band's end
        or a
        ret z
        ld b,a
        ld hl,(PCR+PC_ROW)
pqr0:
        ld a,(PCR+PC_VREF)
        dec a
        ld c,a                  ; (y - C: its first line's distance from PC_VREF)
        ld de,(PCR+PC_VB0)      ; E: the band's first line - 15, D: its end
pqr1:
        ld a,(hl)
        sub c
        cp e
        jr c,pqr_skip
        cp d
        jr c,pqr_in
pqr_skip:
        inc hl
        inc hl
        inc hl
        inc hl
        djnz pqr1
        or a
        ret
pqr_in:
        push bc
        push hl
        ld (PCR+PC_RP),hl
        ld de,(PCR+PC_ROW)      ; its EC byte: PC_EC + (the row - the first)
        or a
        sbc hl,de
        ld de,(PCR+PC_EC)
        add hl,de
        ld (PCR+PC_RE),hl
        call pq_one             ; C: met
        pop hl
        pop bc
        jr nc,pqr_next
        ld a,(PCR+PC_APPLY)
        or a
        scf
        ret z                   ; (only tested: it meets one)
pqr_next:
        inc hl
        inc hl
        inc hl
        inc hl
        dec b
        jr nz,pqr0
        or a
        ret

pq_x:                           ; HL -> a row (y, x, ...), PC_EC... the row's EC byte at PC_RE or PC_EC: DE = its
        inc hl                  ; x on the sprite plane (x - 32 with EC)
        ld e,(hl)
        ld d,0
        dec hl
        push hl
        ld hl,(PCR+PC_EC)
        bit 7,(hl)
        pop hl
        ret z
        push hl
        ld hl,-32
        add hl,de
        ex de,hl
        pop hl
        ret

pq_one:                         ; a row (PC_RP, its EC byte at PC_RE): C when it meets a piece; with PC_APPLY,
        ld hl,(PCR+PC_RE)       ; its pattern masked by every piece it meets
        ld a,(hl)
        ld hl,(PCR+PC_RP)
        inc hl
        ld e,(hl)
        ld d,0
        rla
        jr nc,pqo0
        ld hl,-32
        add hl,de
        ex de,hl
pqo0:
        ld (PCR+PC_RX),de       ; its x on the plane
        ld a,(PCR+PC_VREF)
        ld c,a
        ld hl,(PCR+PC_RP)
        ld a,(hl)
        inc a
        sub c
        ld (PCR+PC_RT),a        ; its first line's distance from PC_VREF (17-231 for a row in the view)
        xor a
        ld (PCR+PC_RD),a        ; (its pattern not read yet)
        ld a,(PCR+PC_NV)
        ld b,a
        ld ix,PCR+PC_VIEW
pqo1:
        push bc
        call pq_meet            ; C: met; PC_R0 its first row, PC_M0 the mask's, PC_RN rows, PC_DX
        jr nc,pqo_next
        ld a,(PCR+PC_APPLY)
        or a
        jr z,pqo_met
        ld a,(PCR+PC_RD)
        or a
        call z,pq_src
        call pq_cut
pqo_next:
        pop bc
        ld de,PV_LEN
        add ix,de
        djnz pqo1
        ld a,(PCR+PC_RD)        ; masked: written back
        or a
        ret z
        call pq_write
        scf
        ret
pqo_met:
        pop bc
        scf
        ret

pq_meet:                        ; IX -> a piece in the view, the row's PC_RX, PC_RT: C when they meet; across first
        ld hl,(PCR+PC_RX)       ; (the rows tested lie in the pieces' band): dx = the row's x - the piece's,
        ld e,(ix+PV_SX)         ; -15 .. 8 wb - 1
        ld d,(ix+PV_SX+1)
        or a
        sbc hl,de
        ld (PCR+PC_DX),hl
        ld de,15
        add hl,de
        bit 7,h
        ret nz                  ; (NC) left of it
        ld a,(ix+PV_WB)         ; (HL = dx + 15, 0 on)
        add a,a
        add a,a
        add a,a
        add a,15
        ld e,a
        ld d,0
        or a
        sbc hl,de
        ret nc                  ; right of it
        ld a,(PCR+PC_RT)        ; down (the lines as distances from PC_VREF, 16-248: no wrap)
        sub (ix+PV_PL)
        jr c,pqm1               ; (the row's first line above the piece's)
        cp (ix+PV_H)
        ret nc
        ld (PCR+PC_M0),a        ; the row's top within the piece: rows 0.. of the sprite, mask row A..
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
        neg                     ; the piece's top within the sprite's 16 lines: sprite rows A.., mask row 0..
        cp 16
        ret nc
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
        scf
        ret

pq_cut:                         ; IX -> the piece met, PC_BUF the row's pattern: the piece's opaque bits cleared
        ld hl,(PCR+PC_DX)       ; k = dx >> 3 (-2 .. wb - 1), s = dx & 7
        ld a,l
        and 7
        ld (PCR+PC_S),a
        sra h
        rr l
        sra h
        rr l
        sra h
        rr l
        ld a,l
        ld (PCR+PC_K),a         ; (-2 .. wb - 1: a byte)
        ld c,0                  ; C: bit j set when the byte k + j lies in the row (j = 0, 1, 2)
        ld b,3
pqc0:
        ld a,l
        cp (ix+PV_WB)           ; (0 <= k + j < wb: unsigned)
        jr nc,pqc0b
        ld a,c
        or 8
        ld c,a
pqc0b:
        srl c
        inc l
        djnz pqc0
        ld a,c                  ; (bits 0-2 for j = 0-2)
        ld (PCR+PC_IN),a
        ld a,(PCR+PC_M0)        ; the mask's first row: its address + M0 wb + k
        ld b,a
        ld l,(ix+PV_M)
        ld h,(ix+PV_M+1)
        ld e,(ix+PV_WB)
        ld d,0
        inc b
        jr pqc1b
pqc1:
        add hl,de
pqc1b:
        djnz pqc1
        ld a,(PCR+PC_K)
        ld e,a
        rla
        sbc a,a
        ld d,a
        add hl,de               ; -> byte k of the mask's first row (outside the row when k < 0: not read)
        ld a,(PCR+PC_R0)
        ld e,a
        ld d,0
        push hl
        ld hl,PCR+PC_BUF
        add hl,de
        ex de,hl                ; DE -> the pattern's left byte of the first row met
        pop hl
        ld a,(PCR+PC_RN)
        ld b,a
pqc2:
        push bc
        push hl
        ld a,(PCR+PC_IN)
        ld c,a
        xor a
        ld b,a                  ; B, C', A: the bytes k, k + 1, k + 2 (0 outside the row)
        bit 0,c
        jr z,pqc3
        ld b,(hl)
pqc3:
        inc hl
        bit 1,c
        jr z,pqc4
        ld a,(hl)
pqc4:
        inc hl
        push af
        xor a
        bit 2,c
        jr z,pqc5
        ld a,(hl)
pqc5:
        ld l,a                  ; H:L:C = byte k, k + 1, k + 2
        pop af
        ld h,b
        ld c,l
        ld l,a
        ld a,(PCR+PC_S)
        or a
        jr z,pqc7
        ld b,a
        ld a,c
pqc6:
        add a,a
        adc hl,hl
        djnz pqc6
pqc7:
        ld a,h                  ; H: the left byte's mask, L: the right one's
        cpl
        ex de,hl
        and (hl)
        ld (hl),a
        push hl
        ld bc,16
        add hl,bc
        ld a,e
        cpl
        and (hl)
        ld (hl),a
        pop hl
        inc hl
        ex de,hl
        pop hl
        ld c,(ix+PV_WB)
        ld b,0
        add hl,bc
        pop bc
        djnz pqc2
        ret

pq_src:                         ; the row's pattern, whole, into PC_BUF: RoboCop's from its source (his slot's bit
        ld a,(PCR+PC_APPLY)     ; set in PC_RMS), an enemy's from VRAM
        cp 2
        jr nz,pq_read
        ld a,1
        ld (PCR+PC_RD),a
        ld hl,(PCR+PC_RP)
        inc hl
        inc hl
        ld a,(hl)
        rrca
        rrca
        and 03Fh                ; his slot
        push af
        call pc_src
        ld a,(PCR+PC_BANK)
        call map8
        call pq_rms
        pop af
        ld c,a
        srl a
        srl a
        srl a
        ld e,a
        ld d,0
        add hl,de
        ld a,c
        and 7
        ld b,a
        inc b
        ld a,080h
pqs1:
        rlca
        djnz pqs1
        or (hl)
        ld (hl),a
        ret

pq_addr:                        ; the row's pattern in the set being written: HL = A13-A0 (A16-A14 = 7: 1E000h
        ld hl,(PCR+PC_RP)       ; set 1, 1F000h set 0), its slot x 32
        inc hl
        inc hl
        ld a,(hl)
pq_adra:                        ; (A = a pattern number)
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        ld a,(PCR+PC_SET)
        or a
        ld a,030h
        jr z,pqa1
        ld a,020h
pqa1:
        add a,h
        ld h,a
        ret

pq_read:                        ; the row's 32 bytes into PC_BUF
        call pq_addr
        di
        ld a,7
        out (VDP_CTRL),a
        ld a,08Eh
        out (VDP_CTRL),a
        ei
        ld a,l
        di
        out (VDP_CTRL),a
        ld a,h
        and 03Fh                ; (a read)
        out (VDP_CTRL),a
        ei
        ld hl,PCR+PC_BUF
        ld bc,02000h+VDP_DATA
        inir
        ld a,1
        ld (PCR+PC_RD),a
        ret

pq_wr:                          ; A = a pattern number: PC_BUF into it
        call pq_adra
        jr pqw1
pq_write:                       ; PC_BUF back to the row's pattern
        call pq_addr
pqw1:
        ld a,7
        call vram_ati
        ld hl,PCR+PC_BUF
        ld c,VDP_DATA
        jp outi32
