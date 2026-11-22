; msx/fieldnb.asm (included by msx/ram2.asm, run from RAM): the play-field objects that share columns.
; An object's rectangle is FO_W = 36 px wide (its pictures' union, the guns'), and stage 1's restaurant
; has its gunmen 32 px apart: neighbours' rectangles share up to 4 px. A job copies whole strips of its
; rectangle onto the pages, so it must hold the others' pictures there too, and its background must
; be clean (the scenery only):
; - fo_patch: a strip just captured from a page, where another object may show its picture, takes the
;   part inside another object's rectangle from that object's cache when it has captured that column
;   (clean: the first object to capture a column found it clean, the next ones take theirs from it);
; - fo_nbr: the frames over the scratch in the objects' order, a later one on top (tools/checkframe.py
;   draws them so): another object's frame in each of our strips where it has captured that column,
;   clipped to that part and to our rectangle's lines; ours whole (fo_frame).
; Each call issues at most one VDP command (the VDP idle: fo_feed's caller saw it). NZ: one issued.

x_fo_patch:                     ; state 1, the strip fo_si just captured: its parts in the others' caches
        call ff_strip18          ; IX -> the strip
        ld a,(fo_pj)
        dec a                   ; the next object to try
xfp1:
        cp FO_N
        jr nc,xfp_done
        ld hl,fo_cur
        cp (hl)
        jr z,xfp_next
        push af
        call xf_ovl
        pop bc                  ; B = the object
        jr z,xfp_go
        ld a,b
xfp_next:
        inc a
        jr xfp1
xfp_done:                       ; (the strip done: the next one)
        xor a
        ld (fo_pj),a
        ld hl,fo_si
        inc (hl)
        ret                     ; Z
xfp_go:
        ld a,b
        add a,2
        ld (fo_pj),a            ; (the next object + 1)
        ld a,b                  ; HMMM its cache -> ours: SX = FO_W j + (a - its x)
        call xf_cx
        ld hl,xf_a
        add a,(hl)
        ld hl,xf_mx
        sub (hl)
        ld (fo_cb),a
        ld a,(fo_cur)           ; DX = FO_W k + (a - our x)
        call xf_cx
        ld hl,xf_a
        add a,(hl)
        ld hl,fo_x0
        sub (hl)
        ld (fo_cb+4),a
        xor a
        ld (fo_cb+1),a
        ld (fo_cb+5),a
        ld (fo_cb+9),a
        ld (fo_cb+11),a
        ld (fo_cb+12),a
        ld (fo_cb+13),a
        ld a,(xf_w)             ; NX
        ld (fo_cb+8),a
        ld hl,(fc_y)            ; the lines both rectangles hold: d = our line - its
        ld de,(fc_y)
        ld a,(xf_d)
        or a
        jp p,xfp2
        neg                     ; d < 0: ours from line -d
        add a,e
        ld e,a
        jr nc,xfp3
        inc d
        jr xfp3
xfp2:
        add a,l                 ; d >= 0: its from line d
        ld l,a
        jr nc,xfp3
        inc h
xfp3:
        ld (fo_cb+2),hl         ; SY
        ld (fo_cb+6),de         ; DY
        ld a,(xf_d)
        or a
        jp p,xfp4
        neg
xfp4:
        ld b,a
        ld a,FO_H
        sub b
        ld (fo_cb+10),a         ; NY = FO_H - |d|
        ld a,0D0h
        call fo_go18
        or 1
        ret

x_fo_nbr:                       ; state 3: the next frame onto the scratch (fo_nj the object, fo_si our strip)
        ld a,(fo_nj)
        cp FO_N
        jr nc,xfn_done
        ld hl,fo_cur
        cp (hl)
        jr nz,xfn_other
        inc a                   ; ours, whole
        ld (fo_nj),a
        xor a
        ld (fo_si),a
        call fo_frame18
        jr nc,x_fo_nbr
        ld a,098h
        call fo_go18
        or 1
        ret
xfn_other:
        call ff_strip18          ; IX -> our strip fo_si
        jr c,xfn_s
        ld hl,fo_nj             ; our strips done: the next object
        inc (hl)
        xor a
        ld (fo_si),a
        jr x_fo_nbr
xfn_s:
        ld hl,fo_si
        inc (hl)                ; (the next strip, the next time)
        ld a,(fo_nj)
        call xf_ovl
        jr nz,x_fo_nbr
        call xf_lmmm
        jr nc,x_fo_nbr
        ld a,098h
        call fo_go18
        or 1
        ret
xfn_done:
        xor a                   ; Z: the frames done
        ret

xf_cx:                          ; A = an object: A = its cache's x, FO_W x A (B spoilt)
        ld b,a
        xor a
        inc b
xcx1:
        dec b
        ret z
        add a,FO_W
        jr xcx1

; A = another object (xf_j), IX -> one of our strips (x word, width, map column): Z when its
; rectangle holds part of the strip and it has captured that column, its rectangle's lines within FO_H
; of ours: xf_a (word) the part's map x, xf_w its width (both even), xf_mx its rectangle's x, xf_d our
; rectangle's line less its (signed)
xf_ovl:
        ld (xf_j),a
        ld c,a
        ld b,0
        ld hl,fo_py
        add hl,bc
        ld a,(fo_cur)
        ld e,a
        ld d,0
        push hl
        ld hl,fo_py
        add hl,de
        ld a,(hl)               ; our line
        pop hl
        sub (hl)                ; less its
        ld (xf_d),a
        jr nc,xfo1
        neg
xfo1:
        cp FO_H
        jr nc,xfo_no
        ld hl,fo_mx             ; its rectangle's x
        add hl,bc
        add hl,bc
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld (xf_mx),de
        ld a,e                  ; its first column: x / 16
        srl d
        rra
        srl d
        rra
        srl d
        rra
        srl d
        rra
        ld b,a
        ld a,(ix+3)             ; the strip's column, as its strip k
        sub b
        jr c,xfo_no
        cp 4
        jr nc,xfo_no
        call fo_bit             ; its bit k: captured?
        ld e,a
        ld a,(xf_j)
        ld c,a
        ld b,0
        ld hl,fo_cap
        add hl,bc
        ld a,e
        and (hl)
        jr z,xfo_no
        ld e,(ix+0)             ; the part: from max(the strip's x, its x)
        ld d,(ix+1)
        ld hl,(xf_mx)
        or a
        sbc hl,de
        jr c,xfo2
        ld de,(xf_mx)
xfo2:
        ld (xf_a),de
        ld l,(ix+0)             ; to min(the strip's end, its end)
        ld h,(ix+1)
        ld c,(ix+2)
        ld b,0
        add hl,bc
        push hl
        ld hl,(xf_mx)
        ld bc,FO_W
        add hl,bc
        pop de
        or a
        sbc hl,de
        jr nc,xfo3
        add hl,de
        ex de,hl
xfo3:                           ; DE = the end
        ld hl,(xf_a)
        ex de,hl
        or a
        sbc hl,de
        jr c,xfo_no
        jr z,xfo_no
        ld a,l
        ld (xf_w),a
        xor a
        ret
xfo_no:
        or 1
        ret

; xf_j's frame onto the scratch, clipped to the part (xf_a, xf_w) and to our rectangle's lines (and to
; its own, as the checks draw it): carry with its LMMM in fo_cb
xf_lmmm:
        ld a,(xf_j)
        ld c,a
        ld b,0
        ld hl,fo_pic
        add hl,bc
        ld a,(hl)
        call fo_ent18            ; IY -> its frame's entry
        jp z,xfl_no
        ld hl,(xf_mx)           ; its frame's x: its rectangle's + the frame's place in it
        ld e,(iy+5)
        ld d,0
        add hl,de
        ld (xf_f0),hl
        ld de,(xf_a)            ; from max(the part's x, the frame's)
        or a
        sbc hl,de
        jr c,xfl1
        ld de,(xf_f0)
xfl1:
        ld (xf_a2),de
        ld hl,(xf_a)            ; to min(the part's end, the frame's)
        ld a,(xf_w)
        ld c,a
        ld b,0
        add hl,bc
        push hl
        ld hl,(xf_f0)
        ld c,(iy+3)
        add hl,bc
        pop de
        or a
        sbc hl,de
        jr nc,xfl2
        add hl,de
        ex de,hl
xfl2:                           ; DE = the end
        ld hl,(xf_a2)
        ex de,hl
        or a
        sbc hl,de
        jp c,xfl_no
        jp z,xfl_no
        ld a,l
        ld (fo_cb+8),a          ; NX
        ld a,(xf_a2)            ; SX = the atlas x + (from - the frame's x)
        ld hl,xf_f0
        sub (hl)
        add a,(iy+0)
        ld (fo_cb),a
        ld a,(xf_a2)            ; DX = FS_X + (from - our x)
        ld hl,fo_x0
        sub (hl)
        add a,FS_X
        ld (fo_cb+4),a
        ld a,(xf_j)             ; its frame's top in its rectangle: r0 = its oy + its dy (signed)
        ld c,a
        ld b,0
        ld hl,fo_dy
        add hl,bc
        ld a,(iy+6)
        add a,(hl)
        ld (xf_r0),a
        ld a,(xf_d)             ; its lines drawn: v0 = max(0, max(0, d) - r0)
        bit 7,a
        jr z,xfl3
        xor a
xfl3:
        ld hl,xf_r0
        sub (hl)
        bit 7,a
        jr z,xfl4
        xor a
xfl4:
        ld (xf_v0),a
        ld a,(xf_d)             ; to v1 = min(h, FO_H + min(0, d) - r0)
        bit 7,a
        jr nz,xfl5
        xor a
xfl5:
        add a,FO_H
        ld hl,xf_r0
        sub (hl)
        bit 7,a
        jr nz,xfl_no
        cp (iy+4)
        jr c,xfl6
        ld a,(iy+4)
xfl6:
        ld hl,xf_v0
        sub (hl)
        jr c,xfl_no
        jr z,xfl_no
        ld (fo_cb+10),a         ; NY
        ld l,(iy+1)             ; SY = the atlas line + v0
        ld h,(iy+2)
        ld a,(xf_v0)
        ld e,a
        ld d,0
        add hl,de
        ld (fo_cb+2),hl
        ld a,(xf_r0)            ; DY = fc_y + r0 + v0 - d (its line v0 in our rectangle)
        ld hl,xf_v0
        add a,(hl)
        ld hl,xf_d
        sub (hl)
        ld e,a
        ld d,0
        ld hl,(fc_y)
        add hl,de
        ld (fo_cb+6),hl
        xor a
        ld (fo_cb+1),a
        ld (fo_cb+5),a
        ld (fo_cb+9),a
        ld (fo_cb+11),a
        ld (fo_cb+12),a
        ld (fo_cb+13),a
        scf
        ret
xfl_no:
        or a
        ret
