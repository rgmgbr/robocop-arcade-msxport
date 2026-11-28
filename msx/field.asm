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
FC_Y:      equ FIELD_Y0+FIELD_LINES ; the caches' line (VRAM page 3; the code reads fc_y, x_map_set's)
; A map whose gunmen come in two object palettes (map 2: 10 and 8, docs/F5_DESIGN.md 6.8) has the second
; atlas at FLD8_Y (FLD8_LINES lines: lines 856-926, the caches' place) and its caches and scratch in page 2
; at FC2_Y (the tile cache's slot rows 0-3, columns 0-13: held, tc_ref 2, for the whole map); fo_frame
; takes a palette-8 object's pictures there (msx/fojob.asm fo_atl), checkframe each object's from the
; atlas of its palette
FLD8_Y:    equ 856
FLD8_LINES: equ 71
FC2_Y:     equ 512
FS_X:      equ FO_W*FO_N       ; the scratch's x
FV_HI:     equ FIELD_Y0*128/16384  ; the atlas's VRAM address, A16-A14 and A13-A0
FV_LO:     equ FIELD_Y0*128-FV_HI*16384

; (fo_init: msx/gameinit_far.asm, in the far bank FAR2 since F1, docs/FULL_PORT_PLAN.md)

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

; The play-field objects meet the VDP's other pictures (the grenade ghost: F5a a3's x_m5_090, a grenade
; taken into a gunman's background by his job's capture, redrawn with each of his pictures). A field
; job never starts while a grenade's or the crates' explosion's picture lies over its rectangle or their
; job runs there (msx/m1far.asm fo_gmeet), and their jobs that take a background wait while a field job
; runs over their box (fo_jmeet: msx/gren.asm gj_go, msx/boom.asm bm_tick): neither picture is ever
; taken into the other's background, nor changed under it (docs/F5_DESIGN.md 6.2's rule, its smallest
; form: the jobs wait instead of composing both).
;
; (b4h) The flying drum (msx/drumvdp.asm) is under every other VDP object: a grenade's, the explosion's and the
; mover's jobs wait while its picture drawn, or its job's union while it runs, lies over their union (df_meet; a
; play-field object's: msx/m1far.asm fo_gmeet), and its own job draws nothing where their pictures lie.
df_meet:                        ; HL = a box's map x, A = its page line, B = its width, E = its lines: NZ when it
        ld c,a                  ; meets the flying drum's picture or its job's union (DF_ANY 0, map 1: none), or (F7b)
        ld a,(DF_ANY)           ; the lift's (msx/liftvdp.asm: LV_ANY 0, none). HL, B, C, E, IX kept; the lines
        or a                    ; modulo 256
        jr z,dmq_lv
        push ix
        ld ix,H_BLK+SDO_DF      ; (the drum's box drawn: DF_H lines; its union at +5 while its job runs, 64-70)
        ld d,DF_H
        ld a,(ED_PH+6)
        sub 64
        cp 7
        jr nc,dmq1
        ld ix,H_BLK+SDO_DF+5
        ld d,(ix+4)
dmq1:
        call dmq_box
        pop ix
        ret nz
dmq_lv:
        ld a,(LV_ANY)
        or a
        ret z
        push ix
        ld ix,LVD               ; (the lift's box drawn, its lines at +4; its union at +5 while its job runs, 72-78)
        ld a,(ED_PH+6)
        sub LV_JOB
        cp 7
        jr nc,dmq2
        ld ix,LVD+5
dmq2:
        if M7_ON                ; (FIX38) map 7: a cage drawn is no obstacle: the other VDP objects go over it (its picture
        jr c,dmq2j              ;   taken into their backgrounds) and its job waits while one lies over its boxes
        ld a,(st_map)           ;   (msx/cagevdp.asm cvo_no, cv_obd); only a cage job under way keeps them out (its union).
        cp 7                    ;   Before, they waited for a cage drawn (or went over one held by CG3 or CG4 when the block
        jr z,dmq_c0             ;   before it was free: the chain below stopped there) and the cage erased itself under them
dmq2j:                          ;   (cv_obst): mapa 9's CAGE NOT DRAWN, the cage edges at x 46-49, a grenade's picture held
        endif                   ;   for its whole flight beside a cage
        ld d,(ix+4)
        call dmq_box
        if M6_ON                ; (M6a6) maps 6-7: the other cage block's box drawn too (CG2 holds LVD's +0-+4;
        jr nz,dmq_cg            ; the block not in LVD stays still while a job runs)
        ld a,(st_map)
        cp 6
        jr c,dmq_c0
        ld a,(CG2+3)
        or a
        jr z,dmq_cg
        ld ix,CG2
        ld d,(ix+4)
        call dmq_box
        if M7_ON                ; (F12c21) map 7's third block, CG3 (map 6: none drawn)
        jr nz,dmq_cg
        ld a,(CG3+3)
        or a
        jr z,dmq_cg
        ld ix,CG3
        ld d,(ix+4)
        call dmq_box
        jr nz,dmq_cg            ; (F12c29) and the fourth, CG4
        ld a,(CG4+3)
        or a
        jr z,dmq_cg
        ld ix,CG4
        ld d,(ix+4)
        call dmq_box
        endif
        jr dmq_cg
dmq_c0:
        xor a
dmq_cg:
        endif
        pop ix
        ret
dmq_box:                        ; IX -> a box: map x (word), page line, width; D its lines: NZ when the box meets it
        ld a,(ix+2)
        sub c                   ; (its line within the box's lines, or the box's within its)
        cp e
        jr c,dmq3
        neg
        cp d
        jr nc,dmq_n
dmq3:
        push hl
        push de
        ld e,(ix+0)
        ld d,(ix+1)
        or a
        sbc hl,de
        jr c,dmq4
        ld a,h
        or a
        jr nz,dmq_p
        ld a,l
        cp (ix+3)
        jr dmq5
dmq4:
        ld a,l
        cpl
        ld l,a
        ld a,h
        cpl
        ld h,a
        inc hl
        ld a,h
        or a
        jr nz,dmq_p
        ld a,l
        cp b
dmq5:
        pop de
        pop hl
        jr nc,dmq_n
        or 1
        ret
dmq_p:
        pop de
        pop hl
dmq_n:
        xor a
        ret

fo_jmeet:                       ; HL = a box's map x, A = its page line, B = its width, E = its lines: NZ
        push af                 ; while a field job runs (fo_busy) over its object's rectangle (C spoilt)
        if M7_ON                ; (FIX33) and on map 7 while the ridden lift waits for its cage (CG_HLD, last tick's:
        ld a,(st_map)           ;   msx/cagevdp.asm cg_hold): the cage's job takes the channel first, the grenades', the
        cp 7                    ;   drum's and the explosion's wait a tick. test138's mapa 9: the grenades' jobs (ed_job
        jr nz,fjm7              ;   32-39) took it every tick and held lift 3 from 99 to 109 s (a move in 25 ticks)
        ld a,(CG_HLD)           ; (FIX38: 81h-82h, the ridden lift held while its cage waits for another VDP object over its
        dec a                   ;   boxes, holds no job: that object's goes on, msx/cagevdp.asm cgr_w)
        cp 2
        jr nc,fjm7
        pop af
        or 1
        ret
fjm7:
        endif
        ld a,(fo_busy)
        or a
        jr z,fjm0
        dec a
        ld c,a
        pop af
        jr fo_rmeet
fjm0:
        pop af
        xor a
        ret
fo_rmeet:                       ; HL = a box's map x, A = its page line, B = its width, E = its lines, C =
        push af                 ; a field object: NZ when the box meets its rectangle (FO_W x FO_H; the
        push de                 ; lines mod 256, the ring of the vertical maps)
        ex de,hl
        ld l,c
        ld h,0
        add hl,hl
        push bc
        ld bc,fo_mx
        add hl,bc
        pop bc
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ex de,hl
        or a
        sbc hl,de               ; d: the box's x less the rectangle's
        pop de
        jr c,frm1
        ld a,h
        or a
        jr nz,frm_no
        ld a,l
        cp FO_W
        jr nc,frm_no
        jr frm2
frm1:
        ld a,h
        inc a
        jr nz,frm_no
        xor a
        sub l
        cp b
        jr nc,frm_no
frm2:
        pop af                  ; its line less the rectangle's (mod 256): within its lines, or the box
        ld hl,fo_py             ; above it reaching into it
        push de
        ld e,c
        ld d,0
        add hl,de
        pop de
        sub (hl)
        cp FO_H
        jr c,frm_yes
        add a,e
        jr c,frm_yes
        xor a
        ret
frm_yes:
        or 1
        ret
frm_no:
        pop af
        xor a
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

; (the objects' job, fo_feed to fo_go: msx/fojob.asm, in the engine bank FAR5 since room r1)

; A killed gunman goes to sprite slot 1 when it is free, from his death's first tick (the working
; block copied there): he falls at once, with no hop (obj_02 $6770: +$27 = 4, gravity from the tick
; after the kill, MAME m1n: y 359 to 479 in 22 ticks), lands and lies there as the sprites' gunmen do.
; The copy's sprites are prepared at once (en_prep, slot 1's draw block: db_ptr gives it to the field
; slots), so the picture that loses him from the field has him in sprites. While slot 1 is busy his hit
; pose (frame 3) waits in the field slot at his place (en_step: no move there); from frame 4 on, with
; slot 1 still busy, he is gone at once.
fo_handover:
        ld a,(en_on)
        or a
        ret z
        ld a,(en_dead)
        or a
        ret z
        ld a,(sl_blk+SL_LEN)    ; slot 1's en_on
        or a
        jr nz,foh0
        ld hl,en_on
        ld de,sl_blk+SL_LEN
        ld bc,SL_LEN
        ldir
        call fo_k               ; (FIX27) his sprites wait while his field picture shows (en_prep_h): en_hid
        ld hl,fo_pic            ; nonzero, not drawn this tick
        add hl,bc
        ld a,(hl)
        ld (en_hid),a
        call en_prep
foh1:
        xor a
        ld (en_on),a
        ld (en_flash),a         ; (FIX27) the block left: his erase's state (fo_h5) at its start
        ret
foh0:
        ld a,(en_frame)
        cp 4
        ret c
        jr foh1

; (FIX27) One body on the screen at every picture, as the arcade's one object. A killed gunman handed over to
; sprite slot 1 (fo_handover) was drawn in sprites at once while his field picture waited for its erase's job
; (1-4 ticks: the V9938's page build or the V9958's ring column goes first), so his old pose stayed in the
; window while his body fell: the user's report on test129. Now his sprites wait while that picture shows,
; until the job's copy onto the shown page or the ring is due (msx/fojob.asm fo_h5 holds it for the picture
; that first draws him, then makes it right after that picture's VBL). The state, in the block he left
; (en_on 0; its en_flash): 0 the job not there yet, 1 held (fo_h5), 3 drawn (x_hprep, from a tick with no column
; being drawn: none can start while the job holds; FIX27e: en_close keeps that burst's last_tick), 4 that burst's picture
; shown (a later burst begun): the copy goes; 5 (FIX27e) the copy went 8 VBLs after 1, before any picture drew him: his
; sprites wait until it is done (fo_pic 0). FIX27's 2 (drawn, show_pending not seen yet) is gone: the HB-F1XDJ's slow
; bursts let the count run out in it, or no call saw that picture's show_pending, and the picture showed both.
; checkframe fails a picture with both unless the state is 3.
en_prep_h:                      ; (enemies.asm's slot loop, eu_w) en_prep; slot 1 by the state above (msx/fojob.asm
        ld a,(cur_slot)         ; x_hprep, in FAR18: the fixed code had no room)
        dec a
        jr nz,eph9
        ld a,FAR18_BANK
        call mapa
        call hprep18
eph9:
        jp en_prep
