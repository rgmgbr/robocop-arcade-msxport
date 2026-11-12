; msx/bikevdp.asm (included by msx/far.asm, run from the far bank): the motorcycle drawn into the play
; field by the VDP at 90 % of the arcade's (tools/msxbike.py's pictures in the stage's colours; the
; user's choice, 2026-11-10: in sprites, one colour a line of 16 pixels, it came out in grey and black
; bands). docs/ENGINE2_PLAN.md, "The motorcycle drawn by the VDP at 90 %".
;
; Its logic stays msx/bike.asm's (the street's slot 0, type $05), which keeps it off the sprite plane
; (en_hid). Each tick (bk_tick, from ed_tick before ED-209 comes) its box follows the slot: its
; picture's rectangle (bk_pics), clipped to what the page shown holds (the V9958's drawn columns
; col_lo-col_hi: the ring's new columns always come outside them; the V9938's d_base + 0-255), its
; sides even (the HMMM copies go by bytes). When the box or the picture changed and the VDP's job is
; free (ed_job: one job at a time, shared with ED-209's, the crates' explosion's and the grenades'),
; its job (ed_job 48 on, a command each call from the feeder, the VDP idle) composes the union of the
; old box and the new one in the scratch: the page shown under it; the old box's clean background
; from the cache over it; the new box's into the cache; the picture's slabs (LMMM, TIMP); then copies
; the scratch onto the V9938's page being built (its copy made) and onto the page shown (on the ring
; in two copies across a page's edge: msx/gren.asm gn_copy). Its end (the slot no longer the bike): the
; cache back onto the pages.
;
; VRAM: the current set's slabs (one action's pictures in one facing: tools/msxbike.py packs every
; set into page 0's lines 0-31, 256 x 32) in a band the display never shows: in maps 1 and 5 page 0's
; lines 0-31 (above the play field); on the vertical maps, whose pages are rings that show every line,
; page 2's lines 640-671, the tile cache's rows 8-9 (BK_BY: F4b-2); loaded by the CPU when the set
; changes, the VDP's job free and idle. The scratch (BK_SX, BK_SY: 112 x 96) and the cache (BK_CX,
; BK_CY: 80 x 80) in page 2's tile cache too: those slots (67 of 255, and the band's 32 on the vertical
; maps) are held (tc_ref 2: msx/tiles.asm's clock passes them) from the bike's first tick to its
; picture's end. Its state: BKR (F224h-F23Fh, after the grenades'), its temporaries BKT (the effects'
; second slot, F2FAh).

BK_SX:     equ 144             ; the scratch: page 2, x 144-255, lines 672-767 (the tile cache's columns
BK_SY:     equ 672             ; 9-15, rows 10-15): a union of up to 112 x 96 (the job lags the bike by
BK_UW:     equ 112             ; a few ticks; the wheelie's last box and riding's first, 93 lines)
BK_UH:     equ 96
BK_CX:     equ 64              ; the cache: x 64-143, lines 688-767 (columns 4-8, rows 11-15): a box of
BK_CY:     equ 688             ; up to 80 x 80
BK_W:      equ 80
BK_BY:     equ 640             ; the vertical maps' band: its first line (page 2, the tile cache's row 8)
BKR:       equ GNR+36          ; F224h-F23Fh (the dumps' F200h-F23Fh: tools/checkframe.py reads it)
bk_res:    equ BKR             ; 1: the tile cache's blocks held
bk_set:    equ BKR+1           ; the set in the bands: 2 x set + facing (FFh: none)
bk_dx:     equ BKR+2           ; word: the box drawn: its map x (FFFFh: none), line, width, height,
bk_dy:     equ BKR+4           ;   picture, facing, the picture's map x (word, its left before the clip)
bk_dw:     equ BKR+5
bk_dh:     equ BKR+6
bk_dp:     equ BKR+7
bk_df:     equ BKR+8
bk_dpx:    equ BKR+9
bk_nx:     equ BKR+11          ; word: the new box: map x, line, width, height, picture, facing
bk_ny:     equ BKR+13
bk_nw:     equ BKR+14
bk_nh:     equ BKR+15
bk_np:     equ BKR+16
bk_nf:     equ BKR+17
bk_px:     equ BKR+18          ; word: the new picture's map x (its left, before the clip)
bk_ux:     equ BKR+20          ; word: the union: map x, line, width, height
bk_uy:     equ BKR+22
bk_uw:     equ BKR+23
bk_uh:     equ BKR+24
bk_sl:     equ BKR+25          ; the job's next slab
BK_ANY:    equ BKR+26          ; 1: a picture on the pages (gn_tick: the crates' redraw waits)
bk_pw:     equ BKR+27          ; the new picture's width
BKR_LEN:   equ 28
BKT:       equ pcm_s+20        ; F2FAh: the effects' second slot, unused since test38: the temporaries
                               ; (BKT+0 to +13; its last byte is msx/ram.inc's pcm_fr)
bk_vl:     equ BKT             ; word: the new picture's part shown: its left (map x), width
bk_vw:     equ BKT+2
bk_ptr:    equ BKT+3           ; word: bk_load's next byte
bk_v:      equ BKT+5           ; word: its next row's VRAM address
bk_rr:     equ BKT+7           ; word: (bk_box) the range's right
bk_part:   equ BKT+10          ; step 48's strip (0-3: left, right, above, below the old box)
bk_jt:     equ BKT+11          ; the ticks the job under way has taken so far,
bk_k:      equ BKT+12          ;   and the last one's (0-3): the picture is drawn that far ahead
SL_VX:     equ en_vx-en_on
SL_VY:     equ en_vy-en_on
SL_AIR:    equ en_air-en_on
bk_feed:   equ BKT+9           ; 1: bk_tick called from the job's end (the feeder: no set loaded, its
                               ; callers keep their banks at 8000h)
SL_TYPE:   equ en_type-en_on
SL_FRAME:  equ en_frame-en_on
SL_FACE:   equ en_face-en_on
SL_DEAD:   equ en_dead-en_on

bk_clear:                       ; (bm_load: the stage's first tick) nothing drawn, nothing held
        ld hl,BKR
        ld b,BKR_LEN
bkc1:
        ld (hl),0
        inc hl
        djnz bkc1
        xor a
        ld (bk_feed),a          ; (the temporaries' flag: 0, power-on RAM)
        ld a,0FFh
        ld (bk_set),a
        ld (bk_dx),a
        ld (bk_dx+1),a
        ret

; --- the tick (ed_tick, ED_PH 0); nothing while its job runs (the job reads the boxes, the union and
; the set; the blocks stay held)
bk_tick:
        ld a,(ed_job)
        cp 48
        jr c,bkt0
        ld hl,bk_jt             ; (a job of its under way: one tick more)
        inc (hl)
        ret
bkt0:
        ld ix,sl_blk            ; the street's slot: the bike, alive?
        ld a,(ix+0)
        or a
        jp z,bkt_none
        ld a,(ix+SL_TYPE)
        cp 005h
        jp nz,bkt_none
        ld a,(ix+SL_DEAD)
        or a
        jp nz,bkt_none
        ld a,(bk_res)
        or a
        call z,bk_hold
        ld a,(ix+SL_FRAME)      ; its picture and facing
        dec a
        cp 5
        jr nc,bkt_none
        inc a
        ld (bk_np),a
        ld a,(ix+SL_FACE)
        and 1
        ld (bk_nf),a
        call bk_pic             ; HL -> its bk_pics entry
        ld a,(hl)               ; its set: in the bands?
        ld b,a
        ld a,(bk_set)
        cp b
        jr z,bkt1
        ld a,(bk_feed)          ; (loaded in the tick only, the VDP's job free; on the vertical maps the
        or a                    ; VDP idle too: a tile's copy may be reading the band's slots)
        ret nz
        ld a,(ed_job)
        or a
        ret nz
        ld a,(st_flags)
        rrca
        jr nc,bkt_ld
        push bc
        call vdp_busy
        pop bc
        rrca
        ret c
bkt_ld:
        push hl
        ld a,b
        call bk_load
        pop hl
bkt1:
        call bk_box             ; the new box (NZ: not shown)
        jr nz,bkt_none
        ld a,(bk_dx+1)          ; drawn as it is now: nothing to do
        inc a
        jr z,bkt_job
        ld hl,bk_dx
        ld de,bk_nx
        ld b,7
bkt2:
        ld a,(de)
        cp (hl)
        jr nz,bkt_job
        inc hl
        inc de
        djnz bkt2
        ret
bkt_job:
        ld a,(ed_job)
        or a
        ret nz
        call bk_scroll          ; (the scroll's work first)
        ret nz
        call bk_union           ; NZ: too far from the old one: that one off first
        jr nz,bkt_off
        ld a,(bk_jt)            ; (the job's ticks: the next picture as far ahead)
        cp 4
        jr c,bkj1
        ld a,3
bkj1:
        ld (bk_k),a
        xor a
        ld (bk_jt),a
        ld (bk_sl),a
        ld (bk_part),a
        ld (gn_part),a
        ld a,48
        ld (ed_job),a
        ret
bkt_none:                       ; no bike to show: its picture off, then the blocks free
        ld a,(bk_dx+1)
        inc a
        jr z,bkt_free
bkt_off:
        ld a,(ed_job)
        or a
        ret nz
        call bk_scroll
        ret nz
        xor a
        ld (gn_part),a
        ld a,60
        ld (ed_job),a
        ret
bkt_free:
        xor a
        ld (BK_ANY),a
        ld a,(bk_res)
        or a
        ret z
        ld a,(ix+0)             ; (still the bike, but not shown: kept)
        or a
        jp z,bk_free
        ld a,(ix+SL_TYPE)
        cp 005h
        ret z
        jp bk_free

bk_scroll:                      ; NZ when the scroll has work to start first: the V9958's ring lacks a column
        ld a,(is9958)           ; (the camera never waits for the ring: the bike's jobs one after another
        or a                    ; kept its columns from starting, test41's first build), the V9938's page
        jp nz,v58_need          ; copy waits to be issued (the camera waits for it) or is under way: its
        ld a,(b_state)          ; 25.6 KB take the VDP 150 ms, and a job started then drew where the bike
        cp 1                    ; had been 4-5 ticks before (test43's first build)
        jr z,bksc1
        cp 2
        jr nz,bksc0
        call vdp_busy
        rrca
        jr c,bksc1
bksc0:
        xor a
        ret
bksc1:
        or 1
        ret

bk_pic:                         ; HL -> the bk_pics entry of (bk_np, bk_nf): set, width, height, ax, ay
        ld a,(bk_np)
        dec a
        add a,a
        ld b,a
        ld a,(bk_nf)
        add a,b
        ld l,a
        add a,a
        add a,a
        add a,l                 ; 5 a picture
        ld l,a
        ld h,0
        ld de,bk_pics
        add hl,de
        ret

bk_box:                         ; HL -> the picture's entry: the new box from the slot (IX): Z shown, NZ not
        inc hl
        ld a,(hl)               ; its width,
        ld (bk_pw),a
        inc hl
        ld a,(hl)               ; height,
        ld (bk_nh),a
        inc hl
        ld c,(hl)               ; anchor x,
        inc hl
        ld b,(hl)               ; anchor y
        ld l,(ix+SL_Y)          ; its line: y - WORLD_Y0 - ay, within the play field's lines (in the air,
        ld h,(ix+SL_Y+1)        ; bk_k ticks of its speed ahead, as x)
        ld a,(ix+SL_AIR)
        or a
        ld a,(ix+SL_VY+1)
        call nz,bk_ahead
        ld de,-WORLD_Y0
        add hl,de
        ld a,l
        sub b
        ld l,a
        ld a,h
        sbc a,0
        ld h,a                  ; (HL: its map line)
        ld a,(st_flags)
        rrca
        jp c,bkb_v
        ld a,h
        or a
        jr nz,bkb_no
        ld a,l
        cp VIEW_Y
        jr c,bkb_no
        ld (bk_ny),a
        ld b,a
        ld a,(bk_nh)
        add a,b
        jr c,bkb_no
        cp VIEW_Y+PLAY_H+1
        jr nc,bkb_no
bkb_x:
        ld l,(ix+SL_X)          ; its map x: x - WORLD_X0 - ax, where it will be when the picture shows:
        ld h,(ix+SL_X+1)        ; bk_k ticks (the last job's) of its speed ahead (test42 drew it where it
        ld a,(ix+SL_VX+1)       ; had been: 18-30 px behind)
        call bk_ahead
        ld de,-WORLD_X0
        add hl,de
        ld b,0
        or a
        sbc hl,bc
        ld (bk_px),hl
        call bk_range           ; the part shown: from max(its left, the range's) ...
        ld (bk_rr),de
        ld de,(bk_px)
        call bk_max
        ld (bk_vl),hl
        res 0,l                 ; (the box: that, even)
        ld (bk_nx),hl
        ld hl,(bk_px)           ; ... to min(its right, the range's)
        ld a,(bk_pw)
        ld e,a
        ld d,0
        add hl,de
        ld de,(bk_rr)
        call bk_min
        ld de,(bk_vl)
        or a
        sbc hl,de
        jr c,bkb_no
        jr z,bkb_no
        ld a,h
        or a
        jr nz,bkb_no
        ld a,l
        ld (bk_vw),a
        add hl,de               ; the box's right: the part's, rounded up to even
        inc hl
        res 0,l
        ld de,(bk_nx)
        or a
        sbc hl,de
        ld a,h
        or a
        jr nz,bkb_no
        ld a,l
        cp BK_W+1
        jr nc,bkb_no
        ld (bk_nw),a
        xor a
        ret
bkb_no:
        or 1
        ret
bkb_v:                          ; the vertical maps (F4b-2): its map line within the view's (from v_eby -
        push hl                 ; 249: cam_y - 256 + st_viewy), and its page line (the map line's low
        ld de,(v_eby)           ; byte) not across the ring's line 255: its copies never wrap
        or a
        sbc hl,de
        ld de,249
        add hl,de               ; (its line in the view)
        ld a,h
        or a
        jr nz,bkb_vno
        ld a,(bk_nh)
        add a,l
        jr c,bkb_vno
        cp PLAY_H+1
        jr nc,bkb_vno
        pop hl
        ld a,(bk_nh)
        add a,l
        jr c,bkb_no
        ld a,l
        ld (bk_ny),a
        jp bkb_x
bkb_vno:
        pop hl
        jr bkb_no
bk_ahead:                       ; HL += A (signed px a tick) x bk_k; BC kept
        ld e,a
        rla
        sbc a,a
        ld d,a
        ld a,(bk_k)
        or a
        ret z
bka1:
        add hl,de
        dec a
        jr nz,bka1
        ret
bk_max:                         ; HL = max(HL, DE), unsigned
        or a
        sbc hl,de
        add hl,de
        ret nc
        ex de,hl
        ret
bk_min:                         ; HL = min(HL, DE), unsigned
        or a
        sbc hl,de
        add hl,de
        ret c
        ex de,hl
        ret

bk_range:                       ; HL = the left, DE = the right (exclusive): the map x the page shown holds
        ld a,(is9958)
        or a
        jr z,bkr38
        ld a,(col_lo)           ; V9958: its drawn columns
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld a,(col_hi)
        inc a
        ld e,a
        ld d,0
        ex de,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ex de,hl
        ret
bkr38:
        ld hl,(d_base)          ; V9938: the page shown
        ld de,256
        ex de,hl
        add hl,de
        ex de,hl
        ret

bk_union:                       ; the union of the box drawn (if any) and the new one: NZ when over the
                                ; scratch (BK_UW x BK_UH)
        ld hl,(bk_nx)
        ld (bk_ux),hl
        ld a,(bk_ny)
        ld (bk_uy),a
        ld a,(bk_nw)
        ld (bk_uw),a
        ld a,(bk_nh)
        ld (bk_uh),a
        ld a,(bk_dx+1)
        inc a
        ret z
        ld hl,(bk_dx)           ; left: the lesser
        ld de,(bk_nx)
        ld a,h
        cp d
        jr nz,bku1
        ld a,l
        cp e
bku1:
        jr c,bku2
        ex de,hl
bku2:
        ld (bk_ux),hl
        ld hl,(bk_dx)           ; right: the greater
        ld a,(bk_dw)
        ld e,a
        ld d,0
        add hl,de
        push hl
        ld hl,(bk_nx)
        ld a,(bk_nw)
        ld e,a
        add hl,de
        pop de
        ld a,h
        cp d
        jr nz,bku3
        ld a,l
        cp e
bku3:
        jr nc,bku4
        ex de,hl
bku4:
        ld de,(bk_ux)
        or a
        sbc hl,de
        ld a,h
        or a
        ret nz
        ld a,l
        cp BK_UW+1
        jr nc,bku_no
        ld (bk_uw),a
        ld a,(bk_dy)            ; top: the lesser; bottom: the greater
        ld b,a
        ld a,(bk_ny)
        cp b
        jr c,bku5
        ld a,b
bku5:
        ld (bk_uy),a
        ld c,a
        ld a,(bk_dh)
        add a,b
        ld b,a
        ld a,(bk_ny)
        ld d,a
        ld a,(bk_nh)
        add a,d
        cp b
        jr nc,bku6
        ld a,b
bku6:
        sub c
        cp BK_UH+1
        jr nc,bku_no
        ld (bk_uh),a
        xor a
        ret
bku_no:
        or 1
        ret

; --- the tile cache's blocks: slots 16 r + c, the scratch's r 10-15 c 9-15, the cache's r 11-15 c 4-8,
; on the vertical maps the slabs' band's r 8-9 (slot 255 is none)
bk_hold:
        ld a,1
        ld (bk_res),a
        ld c,2                  ; (2: held, msx/tiles.asm's clock passes it)
        jr bk_slots
bk_free:
        xor a
        ld (bk_res),a
        ld c,0                  ; (0: free)
bk_slots:                       ; C = each slot's reference value; their tiles no longer held
        ld b,10*16              ; B = the slot (the vertical maps: from row 8, the band's)
        ld a,(st_flags)
        rrca
        jr nc,bks1
        ld b,BK_BY-512          ; (16 slots a row of 16 lines from line 512)
bks1:
        ld a,b
        cp TC_SLOTS
        ret nc
        cp 10*16
        jr c,bks1b              ; (rows 8-9: the band, all of it)
        and 15
        cp 9
        jr nc,bks1b             ; (columns 9-15: the scratch's, rows 10-15)
        cp 4
        jr c,bks3
        ld a,b                  ; (columns 4-8: the cache's, rows 11-15)
        cp 11*16
        jr c,bks3
bks1b:
        push bc
        ld l,b
        ld h,0
        ld de,tc_ref
        add hl,de
        ld (hl),c
        ld l,b                  ; tc_tile[slot] FFFFh, tc_slot[its tile] FFh
        ld h,0
        add hl,hl
        ld de,tc_tile
        add hl,de
        ld e,(hl)
        ld (hl),0FFh
        inc hl
        ld d,(hl)
        ld (hl),0FFh
        ld a,e
        and d
        inc a
        jr z,bks2
        ld hl,tc_slot
        add hl,de
        ld (hl),0FFh
bks2:
        pop bc
bks3:
        inc b
        jr nz,bks1
        ret

; --- a set's slabs into the bands (A = 2 x set + facing; the CPU, the VDP's job free; IX kept)
bk_seta:                        ; A = 2 x set + facing: its bank at 8000h, IY -> its table there (6 bytes,
        add a,BIKE_BANK         ; then BK_SLAB a slab: tools/msxbike.py)
        call map8
        ld iy,08000h
        ret
bk_load:
        ld (bk_set),a
        call bk_seta            ; (its bytes from its offset)
        ld l,(iy+1)
        ld h,(iy+2)
        ld de,08000h
        add hl,de
        ld (bk_ptr),hl
        ld b,(iy+5)
        ld de,6
        add iy,de               ; IY -> its first slab: x, y (word), width, height, first row, picture, column
bkl1:
        push bc
        ld a,(iy+1)             ; its VRAM address: y x 128 + x / 2 (y < 32: tools/msxbike.py)
        srl a
        ld h,a
        ld a,0
        rra
        ld l,a
        ld a,(iy+2)
        rrca
        or h
        ld h,a
        ld a,(iy+0)
        srl a
        ld e,a
        ld d,0
        add hl,de
        ld a,(st_flags)         ; (the vertical maps: the band at BK_BY, page 2's line 640: 14000h on)
        rrca
        jr nc,bkl1a
        set 6,h
bkl1a:
        ld (bk_v),hl
        ld b,(iy+4)             ; its rows, 128 apart
bkl2:
        push bc
        ld hl,(bk_v)
        ld a,h
        rlca
        rlca
        and 3
        bit 6,h                 ; (the band's 4000h: A16 too, page 2)
        jr z,bkl2a
        or 4
bkl2a:
        call vram_ati
        ld de,128
        add hl,de
        ld (bk_v),hl
        ld hl,(bk_ptr)
        ld a,(iy+3)
        srl a
        ld b,a
        ld c,VDP_DATA
        call outi_b
        ld (bk_ptr),hl
        pop bc
        djnz bkl2
        ld de,BK_SLAB
        add iy,de
        pop bc
        djnz bkl1
        ret

; --- its job (A = ed_job - 48): 48 the page shown into the scratch where the union is not the old box
; (up to four strips; all of it when none was drawn); 49 the old box's clean background from the cache;
; 50 the new box's into the cache; 51 the picture's slabs (LMMM, TIMP; one a call); 52 onto the V9938's
; page being built; 53 onto the page shown; 54 drawn. 60-61 its end: the cache onto the pages; 62 none
; drawn. A call goes on with the next steps at once while they issue no command (another picture's
; slab, an empty strip, the V9958's page being built): the VDP waits for the feeder less.
x_bk_feed:
        call bk_step
bkf1:
        call vdp_busy           ; (a command issued: the next step at the next call)
        rrca
        ret c
        ld a,(ed_job)
        sub 48
        ret c
        call bk_step
        jr bkf1
bk_step:
        or a
        jp z,bj48
        dec a
        jp z,bj49
        dec a
        jp z,bj50
        dec a
        jp z,bj51
        dec a
        jp z,bj52
        dec a
        jp z,bj53
        dec a
        jp z,bj54
        sub 6
        jp z,bj60
        dec a
        jp z,bj61
        dec a
        jp z,bj62
        xor a
        ld (ed_job),a
        ret

bk_ucopy:                       ; gc_* for the union and the scratch; A = the direction, C = the page
        ld (gc_dir),a
        ld a,c
        ld (gc_pg),a
        ld hl,(bk_ux)
        ld (gc_x),hl
        ld a,(bk_uy)
        ld (gc_y),a
        ld a,(bk_uw)
        ld (gc_w),a
        ld a,(bk_uh)
        ld (gc_h),a
        ld a,BK_SX
        ld (gc_ox),a
        ld hl,BK_SY
        ld (gc_oy),hl
        ret
bk_dcopy:                       ; gc_* for the box drawn and the cache, onto page C
        xor a
        ld (gc_dir),a
        ld a,c
        ld (gc_pg),a
        ld hl,(bk_dx)
        ld (gc_x),hl
        ld a,(bk_dy)
        ld (gc_y),a
        ld a,(bk_dw)
        ld (gc_w),a
        ld a,(bk_dh)
        ld (gc_h),a
        ld a,BK_CX
        ld (gc_ox),a
        ld hl,BK_CY
        ld (gc_oy),hl
        ret

bj48:                           ; the union's background from the page shown into the scratch, but the
        ld a,(bk_dx+1)          ; old box's (from the cache: 49): the strips left, right, above and below
        inc a                   ; it; all of the union when none was drawn
        jr nz,bj48s
        ld a,1
        ld c,0
        call bk_ucopy
        call gn_copy
        ret nc                  ; (its second part next: this step again)
        jr bj48e
bj48s:
        ld a,(bk_part)
        cp 4
        jr nc,bj48e
        call bk_strip
        jr z,bj48n              ; (empty)
        call gn_copy
        ret nc
bj48n:
        ld hl,bk_part
        inc (hl)
        ret
bj48e:
        xor a
        ld (bk_part),a
        ld a,49
        ld (ed_job),a
        ret
bk_strip:                       ; strip bk_part of the union less the old box: gc_* (from the page shown
        ld a,1                  ; into the scratch) and NZ, or Z when empty
        ld (gc_dir),a
        xor a
        ld (gc_pg),a
        ld a,(bk_part)
        or a
        jr z,bks_l
        dec a
        jr z,bks_r
        dec a
        jr z,bks_t
        ld a,(bk_dy)            ; below: x dx, width dw, line dy + dh, height uy + uh - (dy + dh)
        ld b,a
        ld a,(bk_dh)
        add a,b
        ld b,a
        ld a,(bk_uy)
        ld c,a
        ld a,(bk_uh)
        add a,c
        sub b
        ret z
        ld c,a
        jr bks_m
bks_t:                          ; above: x dx, width dw, line uy, height dy - uy
        ld a,(bk_uy)
        ld b,a
        ld a,(bk_dy)
        sub b
        ret z
        ld c,a
bks_m:
        ld hl,(bk_dx)
        ld a,(bk_dw)
        jr bks_s
bks_l:                          ; left: x ux, width dx - ux, line uy, height uh
        ld hl,(bk_dx)
        ld de,(bk_ux)
        or a
        sbc hl,de
        ret z
        ld a,l
        ex de,hl
        jr bks_f
bks_r:                          ; right: x dx + dw, width ux + uw - (dx + dw), line uy, height uh
        ld hl,(bk_dx)
        ld a,(bk_dw)
        ld e,a
        ld d,0
        add hl,de
        push hl
        ld hl,(bk_ux)
        ld a,(bk_uw)
        ld e,a
        add hl,de
        pop de
        or a
        sbc hl,de
        ret z
        ld a,l
        ex de,hl
bks_f:
        push af
        ld a,(bk_uy)
        ld b,a
        ld a,(bk_uh)
        ld c,a
        pop af
bks_s:                          ; HL = its map x, A its width, B its line, C its height
        ld (gc_x),hl
        ld (gc_w),a
        ld a,b
        ld (gc_y),a
        ld a,c
        ld (gc_h),a
        ld de,(bk_ux)           ; the scratch's place: BK_SX + x - ux, BK_SY + line - uy
        or a
        sbc hl,de
        ld a,l
        add a,BK_SX
        ld (gc_ox),a
        ld a,(bk_uy)
        ld c,a
        ld a,b
        sub c
        ld l,a
        ld h,0
        ld de,BK_SY
        add hl,de
        ld (gc_oy),hl
        or 1
        ret
bj49:                           ; the old box's clean background from the cache over the scratch
        ld a,50
        ld (ed_job),a
        ld a,(bk_dx+1)
        inc a
        ret z                   ; (none drawn)
        ld hl,(bk_dx)           ; DX = BK_SX + its x - the union's
        ld de,(bk_ux)
        or a
        sbc hl,de
        ld a,l
        add a,BK_SX
        ld e,a
        ld a,(bk_uy)            ; DY = BK_SY + its line - the union's
        ld b,a
        ld a,(bk_dy)
        sub b
        ld l,a
        ld h,0
        ld bc,BK_SY
        add hl,bc
        ex de,hl                ; DE = DY, L = DX
        ld a,(bk_dw)
        ld c,a
        ld a,(bk_dh)
        ld b,a
        ld a,l
        ld hl,BK_CY
        push hl
        ld h,BK_CX
        jr bk_hmmm              ; (SX BK_CX, SY BK_CY on the stack; DX A, DY DE; NX C, NY B)
bj50:                           ; the new box's clean background from the scratch into the cache
        ld a,51
        ld (ed_job),a
        xor a
        ld (bk_sl),a
        ld hl,(bk_nx)           ; SX = BK_SX + its x - the union's
        ld de,(bk_ux)
        or a
        sbc hl,de
        ld a,l
        add a,BK_SX
        ld h,a                  ; (H = SX)
        ld a,(bk_uy)
        ld b,a
        ld a,(bk_ny)
        sub b
        ld e,a
        ld d,0
        push hl
        ld hl,BK_SY
        add hl,de
        ex (sp),hl              ; (SY on the stack, H = SX)
        ld de,BK_CY             ; DX BK_CX, DY BK_CY
        ld a,(bk_nw)
        ld c,a
        ld a,(bk_nh)
        ld b,a
        ld a,BK_CX
bk_hmmm:                        ; HMMM: SX H, SY on the stack, DX A, DY DE, NX C, NY B
        ld (cmd_p+4),a
        xor a
        ld (cmd_p+1),a
        ld (cmd_p+5),a
        ld (cmd_p+9),a
        ld (cmd_p+11),a
        ld (cmd_p+12),a
        ld (cmd_p+13),a
        ld a,h
        ld (cmd_p),a
        pop hl
        ld (cmd_p+2),hl
        ld (cmd_p+6),de
        ld a,c
        ld (cmd_p+8),a
        ld a,b
        ld (cmd_p+10),a
        ld a,0D0h
        ld (cmd_p+14),a
        ld hl,cmd_p
        jp vdp_cmd_go

bj51:                           ; the next slab of the new picture (LMMM, TIMP), clipped to the part shown
        ld a,(bk_set)
        call bk_seta
        ld a,(bk_sl)
        cp (iy+5)
        jp nc,bj51_end
        inc a
        ld (bk_sl),a
        dec a
        add a,a                 ; IY -> slab A: 6 + BK_SLAB A
        add a,a
        add a,a
        add a,6
        ld e,a
        ld d,0
        add iy,de
        ld a,(bk_np)            ; (another picture's slab: none to draw)
        cp (iy+6)
        ret nz
        ld hl,(bk_vl)           ; its columns c0 to c0 + w against the part shown, v0 = vl - px to v0 + vw:
        ld de,(bk_px)           ; from s = max(c0, v0) to min(c0 + w, v0 + vw)
        or a
        sbc hl,de
        ld a,(iy+7)
        cp l
        jr nc,bj51a
        ld a,l
bj51a:
        ld c,a                  ; C = s
        ld a,(bk_vw)
        add a,l
        ld b,a
        ld a,(iy+7)
        add a,(iy+3)
        cp b
        jr c,bj51b
        ld a,b
bj51b:
        sub c
        ret c                   ; (none of it shown)
        ret z
        ld (cmd_p+8),a          ; NX
        ld a,c                  ; SX = the slab's x + s - c0
        sub (iy+7)
        add a,(iy+0)
        ld (cmd_p),a
        ld l,(iy+1)             ; SY = the slab's y (the vertical maps: in the band at BK_BY)
        ld h,(iy+2)
        ld a,(st_flags)
        rrca
        jr nc,bj51c
        ld de,BK_BY
        add hl,de
bj51c:
        ld (cmd_p+2),hl
        ld l,c                  ; DX = BK_SX + px + s - ux
        ld h,0
        ld de,(bk_px)
        add hl,de
        ld de,(bk_ux)
        or a
        sbc hl,de
        ld a,l
        add a,BK_SX
        ld (cmd_p+4),a
        ld a,(bk_uy)            ; DY = BK_SY + the picture's line - the union's + the slab's first row
        ld b,a
        ld a,(bk_ny)
        sub b
        add a,(iy+5)
        ld l,a
        ld h,0
        ld de,BK_SY
        add hl,de
        ld (cmd_p+6),hl
        ld a,(iy+4)             ; NY = its height
        ld (cmd_p+10),a
        xor a
        ld (cmd_p+1),a
        ld (cmd_p+5),a
        ld (cmd_p+9),a
        ld (cmd_p+11),a
        ld (cmd_p+12),a
        ld (cmd_p+13),a
        ld a,098h
        ld (cmd_p+14),a
        ld hl,cmd_p
        jp vdp_cmd_go
bj51_end:
        ld a,52
        ld (ed_job),a
        ret
bj52:                           ; the scratch onto the page being built (the V9938's, its copy made)
        xor a
        ld c,1
        call bk_ucopy
        call gn_copy
        ret nc
        ld a,53
        ld (ed_job),a
        ret
bj53:                           ; then onto the page shown
        xor a
        ld c,0
        call bk_ucopy
        call gn_copy
        ret nc
        ld a,54
        ld (ed_job),a
        ret
bj54:                           ; (drawn: the box drawn is the new one)
        ld hl,bk_nx
        ld de,bk_dx
        ld bc,7
        ldir
        ld hl,(bk_px)
        ld (bk_dpx),hl
        ld a,1
        ld (BK_ANY),a
bj_next:                        ; the job's end: the next one at once if the bike has moved meanwhile (not
        xor a                   ; at its next tick: the picture lags the bike less)
        ld (ed_job),a
        inc a
        ld (bk_feed),a
        push ix
        call bk_tick
        pop ix
        xor a
        ld (bk_feed),a
        ret
bj60:                           ; its end: the cache onto the page being built
        ld c,1
        call bk_dcopy
        call gn_copy
        ret nc
        ld a,61
        ld (ed_job),a
        ret
bj61:                           ; then onto the page shown
        ld c,0
        call bk_dcopy
        call gn_copy
        ret nc
        ld a,62
        ld (ed_job),a
        ret
bj62:                           ; (none drawn)
        ld a,0FFh
        ld (bk_dx),a
        ld (bk_dx+1),a
        xor a
        ld (BK_ANY),a
        jr bj_next
