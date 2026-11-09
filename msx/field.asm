; msx/field.asm (included by msx/game.asm): the play-field objects (engine 2, docs/ENGINE2_PLAN.md
; 2.1; robocop2's decision 13): the gunmen up high drawn into the play field by the VDP, in all 16
; colours, as many at once as the arcade shows (FO_N field slots).

; Each field object (FO) has a still rectangle, FO_W x FO_H from its anchor less (FO_DX, FO_DY), set
; when it comes (fo_arrive). Its strips are the parts of the rectangle in each 16-px map column (3 or
; 4). A strip's background is captured once into the object's cache (FO_W k, FC_Y) from a page where
; its column has been drawn and the object never was (fo_cap); then the object is composed in the
; scratch (FS_X, FC_Y): its background, its frame over it (LMMM, TIMP: tools/msxfield.py's atlas),
; and the scratch's strips are copied onto every page that shows them: the V9958's ring, or the
; V9938's shown page and the page being built once its copy has been made. The tick only marks the
; objects whose picture changed (fo_tick: fo_dirty); a column the scroll has drawn marks those it
; holds (fo_col_done); the feeder runs a dirty object's job, one VDP command each time it finds the
; VDP idle (fo_feed: the CPU never waits on the VDP; the job's copies go onto the page being built
; before the shown one, so that a flip in between shows the new picture), and no new scroll work
; starts while a job runs.
FO_N:      equ 5               ; the field slots, the logic's slots 2 to 2 + FO_N - 1
FC_Y:      equ FIELD_Y0+FIELD_LINES ; the caches' line (VRAM page 3)
FS_X:      equ FO_W*FO_N       ; the scratch's x
FV_HI:     equ FIELD_Y0*128/16384  ; the atlas's VRAM address, A16-A14 and A13-A0
FV_LO:     equ FIELD_Y0*128-FV_HI*16384

fo_init:                        ; the atlas into VRAM (from the blob FLD, 128 bytes a line), no object
        ld a,FLD_BANK
        ld (BANK_8000),a
        inc a
        ld (BANK_A000),a
        di
        ld a,FV_HI
        ld hl,FV_LO
        call vram_at
        ei
        ld hl,08000h
        ld de,FIELD_LINES       ; 128 bytes a line
foi1:
        ld c,VDP_DATA
        call outi32
        call outi32
        call outi32
        call outi32
        dec de
        ld a,d
        or e
        jr nz,foi1
        ld hl,fo_blk            ; the slots free, nothing drawn
        ld de,fo_blk+1
        ld bc,FO_N*SL_LEN-1
        ld (hl),0
        ldir
        ld hl,fo_pic
        ld b,5*FO_N
foi2:
        ld (hl),0
        inc hl
        djnz foi2
        xor a
        ld (fo_dirty),a
        ld (fo_busy),a
        ld (fo_st),a
        ld a,FO_N               ; (all the arcade shows; a test build's keys 6-8 change it)
        ld (fo_lim),a
        ret

fo_arrive:                      ; a gunman has come in field slot cur_slot (the working block): its
        call fo_k               ; rectangle from its anchor, nothing captured or drawn
        ld hl,(en_x)
        ld de,-FO_DX-256
        add hl,de
        ex de,hl
        ld hl,fo_mx
        add hl,bc
        add hl,bc
        ld (hl),e
        inc hl
        ld (hl),d
        ld hl,(en_y)
        ld de,-FO_DY-256
        add hl,de
        ld a,l
        ld hl,fo_py
        add hl,bc
        ld (hl),a
        ld hl,fo_cap
        add hl,bc
        ld (hl),0
        ld hl,fo_pic
        add hl,bc
        ld (hl),0
        ret

fo_free:                        ; Z when field slot cur_slot's object is off the screen: nothing drawn,
        call fo_k               ; no job on it (a gunman waiting may take the slot)
        ld hl,fo_pic
        add hl,bc
        ld a,(hl)
        or a
        ret nz
        ld a,(fo_busy)
        dec a
        cp c
        jr z,ffr1
        xor a
        ret
ffr1:
        or 1
        ret

fo_count:                       ; A = the field slots taken
        ld hl,fo_blk
        ld de,SL_LEN
        ld bc,FO_N*256
fcn1:
        ld a,(hl)
        or a
        jr z,fcn2
        inc c
fcn2:
        add hl,de
        djnz fcn1
        ld a,c
        ret

fo_k:                           ; BC = cur_slot - 2 (the object's index)
        ld a,(cur_slot)
        sub 2
        ld c,a
        ld b,0
        ret

; fo_tick (each tick, after the logic): each object's wanted picture (fo_want) against the one drawn;
; a change marks it dirty. The picture: its frame (1-3, 6, 7; 4 and 5 go to a sprite slot) | facing
; << 3 | silhouette (the hit flash on frame 3) << 4, and its frame's lines below its arrival (dy).
fo_tick:
        ld bc,0                 ; (B 0: fo_want's tables are indexed by BC)
fot1:
        push bc
        call fo_want            ; A = the picture (0 none), E = dy
        ld b,0
        ld hl,fo_wpic
        add hl,bc
        ld (hl),a
        ld hl,fo_wdy
        add hl,bc
        ld (hl),e
        ld hl,fo_pic
        add hl,bc
        cp (hl)
        jr nz,fot2
        ld a,e
        ld hl,fo_dy
        add hl,bc
        cp (hl)
        jr z,fot3
fot2:
        ld a,c
        call fo_bit
        ld hl,fo_dirty
        or (hl)
        ld (hl),a
fot3:
        pop bc
        inc c
        ld a,c
        cp FO_N
        jr c,fot1
        ret

fo_want:                        ; C = an object: A = its wanted picture, E = its dy (BC kept; B 0)
        push bc
        ld a,c
        add a,2
        call sl_ptr_a           ; HL -> its block
        push hl
        pop ix                  ; IX -> its block (en_on's offsets: SL_*)
        xor a
        ld e,a
        bit 0,(ix+0)            ; (en_on)
        jr z,fow9
        ld a,(ix+en_type-en_on)
        cp 002h
        ld a,0
        jr nz,fow9
        ld a,(ix+en_frame-en_on)
        cp 4
        jr z,fow0
        cp 5
        jr z,fow0
        cp 8
        jr nc,fow0
        ld d,a
        ld a,(ix+en_face-en_on)
        and 1
        add a,a
        add a,a
        add a,a
        or d
        ld d,a                  ; bit 4: frame 3's hit flash (its silhouette); frames 1-2's gun of the
        ld a,(ix+en_frame-en_on) ; bursts (+$1E 2: the arcade draws a gun piece by +$1E, $66F8), 0 the
        cp 3                    ; single shots' (+$1E 1)
        jr z,fow_h
        jr nc,fow1
        ld a,(ix+en_f1e-en_on)
        cp 2
        jr nz,fow1
        set 4,d
        jr fow1
fow_h:
        ld a,(ix+en_flash-en_on)
        or a
        jr z,fow1
        set 4,d
fow1:
        pop bc                  ; (C = the object)
        push bc
        ld hl,fo_py
        add hl,bc
        ld a,(ix+en_y-en_on)    ; dy = y - (fo_py + 256 + FO_DY): its y below the arrival's
        sub (hl)
        sub FO_DY
        ld e,a                  ; (the low bytes: a hop of a few lines)
        ld a,d
        jr fow9
fow0:
        xor a
fow9:
        pop bc
        ret

fo_bit:                         ; A = an object: A = its bit
        ld b,a
        ld a,1
        inc b
fbt1:
        dec b
        ret z
        add a,a
        jr fbt1

fo_col_done:                    ; A = a map column the scroll has just drawn: the objects with a strip
        ld e,a                  ; there are dirty (their strip there is to be captured and drawn)
        ld c,0
fcd1:
        push bc
        push de
        ld b,0
        ld hl,fo_wpic
        add hl,bc
        ld a,(hl)
        ld hl,fo_pic
        add hl,bc
        or (hl)
        jr z,fcd2               ; (none there)
        ld hl,fo_mx
        add hl,bc
        add hl,bc
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a                  ; HL = its map x
        push hl
        ld a,l                  ; its first column: x / 16
        srl h
        rra
        srl h
        rra
        srl h
        rra
        srl h
        rra
        ld b,a
        pop hl
        ld de,FO_W-1
        add hl,de
        ld a,l
        srl h
        rra
        srl h
        rra
        srl h
        rra
        srl h
        rra                     ; A = its last column
        pop de
        push de
        cp e
        jr c,fcd2               ; last < the column
        ld a,e
        cp b
        jr c,fcd2               ; the column < first
        ld a,c
        call fo_bit
        ld hl,fo_dirty
        or (hl)
        ld (hl),a
fcd2:
        pop de
        pop bc
        inc c
        ld a,c
        cp FO_N
        jr c,fcd1
        ret

; fo_feed (the feeder, the VDP idle): the object job's next command, one a call: its strips' captures
; (fo_st 1), the scratch's background (2) and frame (3), the copies onto the page being built (4),
; then onto the shown page or the ring (5); then the next dirty object's job. NZ: a command issued.
fo_feed:
        ld a,(fo_busy)
        or a
        jr nz,ff_step
        ld a,(fo_dirty)
        or a
        ret z
        ld a,(fo_cur)           ; the next dirty object after the last one (in turn: the lowest first
        ld c,a                  ; starved the others while one hopped)
        ld b,FO_N
fof1:
        inc c
        ld a,c
        cp FO_N
        jr c,fof1a
        ld c,0
fof1a:
        ld a,c
        push bc
        call fo_bit
        pop bc
        ld hl,fo_dirty
        and (hl)
        jr nz,fof2
        djnz fof1
        ret
fof2:
        ld a,c
        ld (fo_cur),a
        call fo_bit
        cpl
        ld hl,fo_dirty
        and (hl)
        ld (hl),a
        ld a,(fo_cur)           ; (fo_busy: the object + 1 while its job runs: the checks leave it out)
        inc a
        ld (fo_busy),a
        ld a,(fo_cur)
        ld c,a
        ld b,0
        ld hl,fo_wpic           ; the picture it is to show
        add hl,bc
        ld a,(hl)
        ld (fo_jpic),a
        ld hl,fo_wdy
        add hl,bc
        ld a,(hl)
        ld (fo_jdy),a
        ld hl,fo_cap            ; (its captures go to fo_jcap until the job is done: the checks read
        add hl,bc               ; fo_cap and fo_pic as the strips that show its picture drawn)
        ld a,(hl)
        ld (fo_jcap),a
        call fo_strips          ; its strips (fo_sn, fo_s0/fo_sw/fo_sc)
        ld a,1
        ld (fo_st),a
        xor a
        ld (fo_si),a
        ld (fo_pj),a
ff_step:
        ld a,(fo_st)
        cp 2
        jp c,ff_cap
        jp z,ff_bg
        cp 3
        jp z,ff_fr
        jp ff_cp

ff_strip:                       ; IX -> strip fo_si, C = fo_si; carry while fo_si < fo_sn
        ld a,(fo_si)
        ld c,a
        add a,a
        add a,a
        ld e,a
        ld d,0
        ld ix,fo_s0
        add ix,de
        ld a,(fo_sn)
        dec a
        cp c
        ccf
        ret

fo_cx:                          ; A = the job's object's cache x, FO_W k (B spoilt)
        ld a,(fo_cur)
        ld b,a
        xor a
        inc b
fcx1:
        dec b
        ret z
        add a,FO_W
        jr fcx1

fo_capbit:                      ; A = a strip: A = its bit, HL -> fo_jcap (B spoilt)
        call fo_bit
        ld hl,fo_jcap
        ret

ff_cap:                         ; 1: the next strip shown somewhere and not captured: captured from there,
        ld a,(fo_pj)            ; then its parts in other objects' rectangles that they have captured
        or a                    ; patched from their caches (fo_patch, RAM code: their background
        jr z,ffa0               ; there is clean, the page may show their pictures)
        call fo_patch
        ret nz
ffa0:
        call ff_strip
        jr nc,ffa9
        ld a,c
        call fo_capbit
        and (hl)
        jr nz,ffa8              ; captured already
        xor a                   ; the ring or the shown page first
        call fo_where
        jr z,ffa2
        ld a,1                  ; else the page being built
        call fo_where
        jr nz,ffa8
ffa2:
        ld hl,fo_cb             ; HMMM: the page -> the cache
        ld (hl),e               ; SX
        inc hl
        ld (hl),d
        inc hl
        call fo_line            ; SY = the rectangle's page line + 256 page
        call fo_cx              ; DX = FO_W k + the strip's offset
        add a,(ix+0)
        ld hl,(fo_x0)
        sub l
        ld (fo_cb+4),a
        xor a
        ld (fo_cb+5),a
        ld hl,FC_Y
        ld (fo_cb+6),hl
        call fo_nxny            ; NX, NY
        ld a,0D0h
        call fo_go
        ld a,(fo_si)            ; (captured)
        call fo_capbit
        or (hl)
        ld (hl),a
        ld a,1                  ; (its patches next; fo_patch moves fo_si on)
        ld (fo_pj),a
        or a
        ret
ffa8:
        ld hl,fo_si
        inc (hl)
        jr ff_cap
ffa9:
        ld a,(fo_jcap)          ; none captured: none can be drawn (the job done)
        or a
        jp z,ff_done
        ld a,2
        ld (fo_st),a
ff_bg:                          ; 2: the scratch: the cache (all of it)
        call fo_cx
        ld l,a
        ld h,0
        ld (fo_cb),hl           ; SX = FO_W k
        ld hl,FC_Y
        ld (fo_cb+2),hl
        ld hl,FS_X
        ld (fo_cb+4),hl
        ld hl,FC_Y
        ld (fo_cb+6),hl
        ld hl,FO_W
        ld (fo_cb+8),hl
        ld hl,FO_H
        ld (fo_cb+10),hl
        xor a
        ld (fo_cb+12),a
        ld (fo_cb+13),a
        ld (fo_nj),a
        ld (fo_si),a
        ld a,3
        ld (fo_st),a
        ld a,0D0h
        call fo_go
        or 1
        ret
ff_fr:                          ; 3: the frames over it (LMMM, TIMP), one a call (fo_nbr, RAM code): in the
        call fo_nbr             ; objects' order (the checks' order: a later one on top), ours whole, the
        ret nz                  ; others' in our strips where they have captured them (rectangles 36 px
        ld a,4                  ; wide, 32 px apart in stage 1's restaurant: they share a few columns)
        ld (fo_st),a
        xor a
        ld (fo_si),a
ff_cp:                          ; 4: the captured strips onto the page being built, 5: onto the shown
        ld a,(fo_st)            ; page or the ring
        sub 4
        xor 1
        ld (fo_side),a
ffc1:
        call ff_strip
        jr nc,ffc9
        ld a,c
        call fo_capbit
        and (hl)
        jr z,ffc8               ; not captured: not drawn
        ld a,(fo_side)
        call fo_where
        jr nz,ffc8
        ld (fo_cb+4),de         ; DX
        ld hl,fo_cb+6
        call fo_line            ; DY
        ld a,(ix+0)             ; SX = FS_X + the strip's offset
        ld hl,(fo_x0)
        sub l
        add a,FS_X
        ld (fo_cb),a
        xor a
        ld (fo_cb+1),a
        ld hl,FC_Y
        ld (fo_cb+2),hl
        call fo_nxny
        ld a,0D0h
        call fo_go
        ld hl,fo_si
        inc (hl)
        or 1
        ret
ffc8:
        ld hl,fo_si
        inc (hl)
        jr ffc1
ffc9:
        xor a
        ld (fo_si),a
        ld hl,fo_st
        inc (hl)
        ld a,(hl)
        cp 6
        jr c,ff_cp
ff_done:                        ; (the VDP idle: the job's last command done) its picture drawn
        ld a,(fo_cur)
        ld c,a
        ld b,0
        ld a,(fo_jpic)
        ld hl,fo_pic
        add hl,bc
        ld (hl),a
        ld a,(fo_jdy)
        ld hl,fo_dy
        add hl,bc
        ld (hl),a
        ld a,(fo_jcap)
        ld hl,fo_cap
        add hl,bc
        ld (hl),a
        xor a
        ld (fo_busy),a
        ld (fo_st),a
        ret                     ; Z (the scroll's turn before the next job: jobs on every tick, a
                                ; killed gunman's hop, kept the V9958's ring from its next column)

fo_strips:                      ; fo_cur's strips: fo_sn (3-4), each its map x (fo_s0, word), width
        ld a,(fo_cur)           ; (fo_sw), column (fo_sc)
        ld c,a
        ld b,0
        ld hl,fo_mx
        add hl,bc
        add hl,bc
        ld e,(hl)
        inc hl
        ld d,(hl)               ; DE = x0
        ld (fo_x0),de
        ld ix,fo_s0
        xor a
        ld (fo_sn),a
fst1:
        ld (ix+0),e             ; the strip's x
        ld (ix+1),d
        ld a,e                  ; its column
        ld h,d
        ld l,e
        srl h
        rr l
        srl h
        rr l
        srl h
        rr l
        srl h
        rr l
        ld (ix+3),l
        ld a,e                  ; width: to the column's end or the rectangle's
        and 15
        neg
        add a,16                ; 16 - (x mod 16)
        ld b,a
        ld hl,(fo_x0)
        ld a,FO_W
        add a,l
        ld l,a
        jr nc,fst2
        inc h
fst2:                           ; HL = x0 + FO_W (the end)
        or a
        sbc hl,de               ; what is left
        ld a,l
        cp b
        jr c,fst3
        ld a,b
fst3:
        ld (ix+2),a
        ld hl,fo_sn
        inc (hl)
        add a,e                 ; the next strip's x
        ld e,a
        jr nc,fst4
        inc d
fst4:
        ld hl,(fo_x0)
        ld bc,FO_W
        add hl,bc
        or a
        sbc hl,de
        jr z,fst9
        jr c,fst9
        ld bc,4
        add ix,bc
        jr fst1
fst9:
        ret

; A strip's place on a page: fo_pg (V9958: the ring's page for its x; V9938: 0 the shown page, 1 the
; page being built), Z when the page shows it (its column drawn), DE = its x there.
fo_where:                       ; IX -> a strip, A = 0 (the ring, or the shown page) or 1 (the build)
        ld (fo_pg),a
        ld a,(is9958)
        or a
        jr z,fwh38
        ld a,(fo_pg)            ; V9958: the ring only
        or a
        jr nz,fwh_n58
        ld a,(ix+3)             ; drawn: col_lo <= column <= col_hi, not the one being drawn
        ld hl,col_lo
        cp (hl)
        jr c,fwh_n58
        ld hl,col_hi
        cp (hl)
        jr z,fwh1
        jr nc,fwh_n58
fwh1:
        ld hl,cj_col
        cp (hl)
        jr nz,fwh2
        ld a,(cj_row)
        cp CJ_END
        jr nc,fwh2
fwh_n58:
        or 1
        ret
fwh2:
        ld a,(ix+1)             ; ring x = x mod 512: its page and x
        and 1
        ld (fo_pg),a
        ld e,(ix+0)
        ld d,0
        xor a
        ret
fwh38:
        ld a,(fo_pg)
        or a
        jr nz,fwh_b
        ld hl,(d_base)          ; the shown page: d_base <= x and x + w <= d_base + 256
        ld a,(d_page)
        ld (fo_pgv),a
        jr fwh_in
fwh_b:
        ld a,(b_state)          ; the build: its copy made; its new column only once drawn
        cp 2
        jr c,fwh_no
        ld hl,(b_base)
        ld a,(d_page)
        xor 1
        ld (fo_pgv),a
        ld a,(b_state)
        cp 3
        jr z,fwh_in
        push hl                 ; (the new column: b_base / 16 + 15 forwards, b_base / 16 backwards)
        ld a,l
        srl h
        rra
        srl h
        rra
        srl h
        rra
        srl h
        rra
        ld e,a
        ld a,(b_dir)
        dec a
        ld a,e
        jr nz,fwh_b1
        add a,15
fwh_b1:
        pop hl
        cp (ix+3)
        jr nz,fwh_in
        ld a,(cj_row)           ; the new column: drawn once its job is done (b_state is still 2 when
        cp CJ_END               ; fo_col_done marks its objects: refusing it then left a strip of a
        jr c,fwh_no             ; gunman at the right edge undrawn until his picture changed, test24)
fwh_in:                         ; HL = the page's base: base <= x, x + w <= base + 256
        ld e,(ix+0)
        ld d,(ix+1)
        ex de,hl
        or a
        sbc hl,de               ; x - base
        jr c,fwh_no
        ld a,h
        or a
        jr nz,fwh_no
        ld a,l
        add a,(ix+2)
        jr c,fwh_no0            ; past 256 (exactly 256 is fine: carry with A = 0)
fwh_ok:
        ex de,hl                ; DE = x - base
        ld a,(fo_pgv)
        ld (fo_pg),a
        xor a
        ret
fwh_no0:
        or a
        jr z,fwh_ok
fwh_no:
        or 1
        ret

fo_line:                        ; HL -> two bytes: the rectangle's page line + 256 fo_pg (HL += 2)
        push de
        ld a,(fo_cur)
        ld e,a
        ld d,0
        push hl
        ld hl,fo_py
        add hl,de
        ld a,(hl)
        pop hl
        ld (hl),a
        inc hl
        ld a,(fo_pg)
        ld (hl),a
        inc hl
        pop de
        ret

fo_nxny:                        ; NX = the strip's width, NY = FO_H; CLR, ARG 0
        ld a,(ix+2)
        ld (fo_cb+8),a
        xor a
        ld (fo_cb+9),a
        ld (fo_cb+11),a
        ld (fo_cb+12),a
        ld (fo_cb+13),a
        ld a,FO_H
        ld (fo_cb+10),a
        ret

fo_ent:                         ; A = a picture: IY -> its fld_tab entry, (frame - 1) x 4 + facing x 2 +
        ld c,a                  ; alt; NZ when it has a frame (w not 0)
        and 7
        ret z
        dec a
        add a,a
        add a,a
        ld b,a
        ld a,c
        rrca
        rrca
        and 2
        add a,b
        ld b,a
        ld a,c
        rrca
        rrca
        rrca
        rrca
        and 1
        add a,b                 ; the entry
        add a,a
        add a,a
        add a,a                 ; 8 bytes an entry
        ld l,a
        ld h,0
        ld de,fld_tab
        add hl,de
        push hl
        pop iy
        ld a,(iy+3)             ; w 0: none
        or a
        ret

fo_frame:                       ; the frame's LMMM into fo_cb: carry when there is one (some line left)
        ld a,(fo_jpic)
        call fo_ent
        jr z,fr_none
        ld a,(iy+0)             ; SX, SY
        ld (fo_cb),a
        xor a
        ld (fo_cb+1),a
        ld a,(iy+1)
        ld (fo_cb+2),a
        ld a,(iy+2)
        ld (fo_cb+3),a
        ld a,(iy+3)             ; NX
        ld (fo_cb+8),a
        ld a,(iy+5)             ; DX = FS_X + the frame's x in the rectangle
        add a,FS_X
        ld (fo_cb+4),a
        xor a
        ld (fo_cb+5),a
        ld a,(fo_jdy)           ; its top: the frame's y in the rectangle + dy, clipped to it
        add a,(iy+6)
        ld c,(iy+4)             ; NY
        bit 7,a
        jr z,fcm1
        add a,c                 ; above the rectangle: its lines from -top
        jp m,fr_none
        jr z,fr_none
        ld c,a
        ld a,(iy+4)
        sub c                   ; the lines left out
        add a,(iy+1)
        ld (fo_cb+2),a
        jr nc,fcm0
        ld hl,fo_cb+3
        inc (hl)
fcm0:
        xor a
fcm1:
        ld b,a                  ; top
        add a,c
        sub FO_H
        jr c,fcm2
        jr z,fcm2
        ld d,a                  ; past the bottom
        ld a,c
        sub d
        jr z,fr_none
        jr c,fr_none
        ld c,a
fcm2:
        ld a,c
        ld (fo_cb+10),a
        xor a
        ld (fo_cb+11),a
        ld (fo_cb+9),a
        ld hl,FC_Y
        ld a,b
        add a,l
        ld l,a
        jr nc,fcm3
        inc h
fcm3:
        ld (fo_cb+6),hl
        scf
        ret
fr_none:
        or a
        ret

fo_go:                          ; A = the command: fo_cb issued (the VDP idle: fo_feed's caller saw it)
        ld (fo_cb+14),a
fgo1:
        call vdp_busy
        rrca
        jr c,fgo1
        ld hl,fo_cb
        jp vdp_cmd_go

; A killed gunman's fall (frame 4 on) goes to sprite slot 1 when it is free (the working block
; copied there: it falls, lands and lies there as the sprites' gunmen do); else he is gone at once.
fo_handover:
        ld a,(en_on)
        or a
        ret z
        ld a,(en_dead)
        or a
        ret z
        ld a,(en_frame)
        cp 4
        ret c
        ld a,(sl_blk+SL_LEN)    ; slot 1's en_on
        or a
        jr nz,foh1
        ld hl,en_on
        ld de,sl_blk+SL_LEN
        ld bc,SL_LEN
        ldir
foh1:
        xor a
        ld (en_on),a
        ret
