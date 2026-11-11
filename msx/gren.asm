; msx/gren.asm (included by msx/far.asm, run from the far bank): the bald thrower's grenade drawn into
; the play field by the VDP (tools/msxgren.py's 4 pictures at 1:1 in all their colours: the dark olive
; of entry 0 through a mask). As one sprite it had one colour a line: stripes, then a blob (the user,
; 2026-11-09); the user chose this on build/msx/ROBOCOP_ARCADE_grenade_mockup.png.
;
; A grenade is an enemy bullet (msx/thrower.asm: eb_tab types GR_FLY to GR_ROLL+18, its picture
; +1 - 16, +12 0: not the spark it becomes without an explosion); msx/bullets.asm leaves it off the
; sprite plane. Two can fly at once: two slots hold what each shows. Each tick (gn_tick, from ed_tick in
; every phase) a slot follows its bullet; when the job is free (ed_job 32 on: one VDP job at a time,
; shared with ED-209's and the crates' explosion's) the slot whose grenade moved gets its job: the union
; of its old box and its new one (32 x 32 at most) composed in the scratch (the page shown under the
; union, the old box's clean background from the cache over it, the new box's background into the
; cache, the picture: LMMM AND of its mask, then TIMP of its colours) and copied onto the V9938's page
; being built (its copy made), then onto the page shown (the V9958's ring: two copies where it crosses
; a page's edge), each in one copy: the grenade never goes missing in between. Its end, or a box not
; wholly in the view: the cache back onto the pages. The crates' redraw waits while one is shown
; (GN_ANY, feed_step). Its state lives at GNR (F200h, under the stack's lowest: F35Eh on the Expert,
; F35Ch on the turbo R, measured 2026-11-09), cleared on the stage's first tick (bm_load).

gn_s:      equ GNR             ; two slots of GS_LEN: its bullet (FFh none, FEh its end), its box's x
GS_LEN:    equ 6               ; (word, FFFFh: none drawn), y, picture, the picture's offset in it (0, 1)
gn_js:     equ GNR+12          ; the job's slot
gn_nx:     equ GNR+13          ; word: the job's new box: x, y, picture, offset
gn_ny:     equ GNR+15
gn_nf:     equ GNR+16
gn_no:     equ GNR+17
gn_ux:     equ GNR+18          ; word: the job's union: x, y, width, height (tools/checkframe.py: unchecked)
gn_uy:     equ GNR+20
gn_uw:     equ GNR+21
gn_uh:     equ GNR+22
gn_part:   equ GNR+23          ; a copy's second part pending (the V9958's ring)
; GN_ANY (GNR+24, msx/ram.inc): a picture on the pages
gn_rr:     equ GNR+25          ; the next slot looked at first
gc_x:      equ GNR+26          ; word: a copy: the page side's map x, line, width, height, the page 3
gc_y:      equ GNR+28          ; side's x and line (word), to the page (0) or from it (1), the page
gc_w:      equ GNR+29          ; shown (0) or being built (1)
gc_h:      equ GNR+30
gc_ox:     equ GNR+31
gc_oy:     equ GNR+32
gc_dir:    equ GNR+34
gc_pg:     equ GNR+35
GN_LEN:    equ 36
GN_BW:     equ 18              ; a box: 18 x 16 (the 16-px picture at either x parity, copied by bytes)
GN_BH:     equ 16

gn_clear:                       ; (bm_load: the stage's first tick) no slot, nothing drawn; the pictures into VRAM
        ld hl,GNR
        ld b,GN_LEN
gcl1:
        ld (hl),0
        inc hl
        djnz gcl1
        ld a,0FFh
        ld (gn_s),a
        ld (gn_s+GS_LEN),a
        ld (gn_s+1),a
        ld (gn_s+2),a
        ld (gn_s+GS_LEN+1),a
        ld (gn_s+GS_LEN+2),a
        ld a,GN_BANK
        call map8
        ld hl,08000h
        ld de,(GN_Y-GN_Y/128*128)*128
        ld b,16
gcl2:
        push bc
        ex de,hl
        ld a,GN_Y/128
        di
        call vram_at
        ei
        ex de,hl
        ld b,GN_LINE
        ld c,VDP_DATA
        call outi_b
        push hl
        ld hl,128
        add hl,de
        ex de,hl
        pop hl
        pop bc
        djnz gcl2
        ret

gn_live:                        ; IX -> a bullet: Z when it is a grenade in flight or rolling
        ld a,(ix+0)
        cp GR_FLY
        jr c,gnl_no
        cp GR_ROLL+19
        jr nc,gnl_no
        ld a,(ix+12)
        or a
        ret
gnl_no:
        or 1
        ret

gn_bix:                         ; A = a bullet's index: IX -> it
        ld ix,eb_tab
        or a
        ret z
        ld de,EB_LEN
gbx1:
        add ix,de
        dec a
        jr nz,gbx1
        ret

gn_six:                         ; A = a slot: IY -> it
        ld iy,gn_s
        or a
        ret z
        ld iy,gn_s+GS_LEN
        ret

gn_tick:                        ; (ed_tick, every phase) the slots follow their bullets; a job if one is due
        xor a
        call gtk_end
        ld a,1
        call gtk_end
        ld b,0                  ; each grenade without a slot: a free one (none free: it waits)
gtk1:
        push bc
        ld a,b
        call gn_bix
        call gn_live
        jr nz,gtk3
        pop bc
        push bc
        ld a,(gn_s)
        cp b
        jr z,gtk3
        ld a,(gn_s+GS_LEN)
        cp b
        jr z,gtk3
        ld hl,gn_s
        ld a,(hl)
        inc a
        jr z,gtk2
        ld hl,gn_s+GS_LEN
        ld a,(hl)
        inc a
        jr nz,gtk3
gtk2:
        ld (hl),b
gtk3:
        pop bc
        inc b
        ld a,b
        cp EB_N
        jr c,gtk1
        ld a,(gn_s+2)           ; GN_ANY: a picture drawn (box x not FFFFh), or the motorcycle's
        ld hl,gn_s+GS_LEN+2
        and (hl)
        inc a
        ld hl,BK_ANY            ; (msx/bikevdp.asm)
        or (hl)
        ld (GN_ANY),a           ; (0 none: both FFh)
        ld a,(ed_job)
        or a
        ret nz
        ld a,(gn_rr)            ; a job: this slot, else the other
        push af
        xor 1
        ld (gn_rr),a
        pop af
        call gtk_job
        ret z
        ld a,(gn_rr)
        jp gtk_job

gtk_end:                        ; A = a slot: its bullet no longer a grenade: its end (FEh)
        call gn_six
        ld a,(iy+0)
        cp EB_N
        ret nc
        call gn_bix
        call gn_live
        ret z
        ld (iy+0),0FEh
        ret

gtk_job:                        ; A = a slot: Z when a job started for it
        ld (gn_js),a
        call gn_six
        ld a,(iy+0)
        cp 0FFh
        jr z,gj_no
        cp 0FEh
        jr nz,gj_live
        ld a,(iy+2)             ; its end: its picture off (job 40), or the slot free at once
        inc a
        jr nz,gj_off
        ld (iy+0),0FFh
gj_no:
        or 1
        ret
gj_off:
        ld l,(iy+1)             ; (ED-209's picture's job over its box: it waits, test70)
        ld h,(iy+2)
        ld a,GN_BW
        call eg_meet
        jr nz,gj_wait
        xor a
        ld (gn_part),a
        ld a,40
        ld (ed_job),a
        xor a
        ret
gj_wait:
        or 1
        ret
gj_live:
        call gn_bix             ; its new box from its bullet: its picture's x - 8 and line - 8 (the
        ld l,(ix+3)             ; sprite it was: msx/bullets.asm eb_place), on the map and the page
        ld h,(ix+4)
        ld de,-WORLD_X0-8
        add hl,de
        ld a,l
        and 1
        ld (gn_no),a
        res 0,l
        ld (gn_nx),hl
        ld l,(ix+6)
        ld h,(ix+7)
        ld de,-WORLD_Y0-8
        add hl,de
        ld a,h                  ; (in the play field's lines, else not shown)
        or a
        jr nz,gj_hide
        ld a,l
        cp VIEW_Y
        jr c,gj_hide
        cp VIEW_Y+PLAY_H-GN_BH+1
        jr nc,gj_hide
        ld (gn_ny),a
        ld a,(ix+1)
        sub 16
        and 3
        ld (gn_nf),a
        ld hl,(gn_nx)           ; wholly in the view?
        call gn_inview
        jr nz,gj_hide
        ld a,(iy+2)             ; drawn as it is now: nothing to do
        inc a
        jr z,gj_union
        ld hl,(gn_nx)
        ld e,(iy+1)
        ld d,(iy+2)
        or a
        sbc hl,de
        jr nz,gj_union
        ld a,(gn_ny)
        cp (iy+3)
        jr nz,gj_union
        ld a,(gn_nf)
        cp (iy+4)
        jr nz,gj_union
        ld a,(gn_no)
        cp (iy+5)
        jr nz,gj_union
        or 1
        ret
gj_hide:                        ; not shown: its picture off, if drawn
        ld a,(iy+2)
        inc a
        jp nz,gj_off
        or 1
        ret
gj_union:                       ; the union of its old box (if drawn) and its new one: 32 x 32 at most.
        ld a,(iy+2)             ; Drawn: the new box at most 14 px across and 16 lines from the old, nearer
        inc a                   ; its grenade (it catches up the next time) when it moved further while the
        jr z,gjc2               ; job was ED-209's (test70: they take the job by turns; taken off first,
        ld e,(iy+1)             ; it blinked)
        ld d,(iy+2)
        ld hl,(gn_nx)
        or a
        sbc hl,de               ; HL = new - old
        bit 7,h
        jr nz,gjc0
        ld bc,15
        or a
        sbc hl,bc
        jr c,gjc1               ; (0 to 14 right: as it is)
        ld hl,14
        jr gjc4
gjc0:
        ld bc,14
        add hl,bc
        jr c,gjc1               ; (1 to 14 left: as it is)
        ld hl,-14
gjc4:
        add hl,de
        ld (gn_nx),hl
gjc1:
        ld a,(gn_ny)
        sub (iy+3)
        jr c,gjc3
        cp 17
        jr c,gjc2               ; (0 to 16 down)
        ld a,(iy+3)
        add a,16
        ld (gn_ny),a
        jr gjc2
gjc3:
        cp -16
        jr nc,gjc2              ; (1 to 16 up)
        ld a,(iy+3)
        sub 16
        ld (gn_ny),a
gjc2:
        ld hl,(gn_nx)           ; (a union still over 32 x 32: its picture off first, drawn afresh the
        ld (gn_ux),hl           ; next time)
        ld a,(gn_ny)
        ld (gn_uy),a
        ld a,GN_BW
        ld (gn_uw),a
        ld a,GN_BH
        ld (gn_uh),a
        ld a,(iy+2)
        inc a
        jr z,gj_go
        ld l,(iy+1)             ; x: min, then max of the right ends
        ld h,(iy+2)
        ld de,(gn_nx)
        or a
        sbc hl,de
        jr nc,gju1
        add hl,de               ; (old left of new)
        ld (gn_ux),hl
        ex de,hl
        or a
        sbc hl,de               ; HL = new - old
        ld a,h
        or a
        jp nz,gj_off
        ld a,l
        add a,GN_BW
        jp c,gj_off
        cp 33
        jp nc,gj_off
        ld (gn_uw),a
        jr gju2
gju1:                           ; (old right of new or the same: HL = old - new)
        ld a,h
        or a
        jp nz,gj_off
        ld a,l
        add a,GN_BW
        jp c,gj_off
        cp 33
        jp nc,gj_off
        ld (gn_uw),a
gju2:
        ld a,(gn_ny)            ; y: likewise
        ld b,a
        ld a,(iy+3)
        sub b
        jr nc,gju3
        neg                     ; (old above new by A)
        ld c,a
        ld a,(iy+3)
        ld (gn_uy),a
        ld a,c
gju3:
        add a,GN_BH
        cp 33
        jp nc,gj_off
        ld (gn_uh),a
gj_go:
        ld hl,(gn_ux)           ; (ED-209's picture's job over its union: it waits, test70)
        ld a,(gn_uw)
        call eg_meet
        jp nz,gj_wait
        xor a
        ld (gn_part),a
        ld a,32
        ld (ed_job),a
        xor a
        ret

gn_inview:                      ; HL = a box's map x (GN_BW wide): Z when the page shown holds all of it
        ld a,(is9958)
        or a
        jr z,giv38
        push hl                 ; V9958: its columns drawn (col_lo-col_hi)
        call bm_col
        ld b,a
        ld a,(col_lo)
        cp b
        jr z,giv1
        jr nc,giv_no
giv1:
        pop hl
        ld de,GN_BW-1
        add hl,de
        call bm_col
        ld b,a
        ld a,(col_hi)
        cp b
        jr c,giv_no2
        xor a
        ret
giv_no:
        pop hl
giv_no2:
        or 1
        ret
giv38:
        ld de,(d_base)          ; V9938: d_base <= x and x + GN_BW <= d_base + 256
        or a
        sbc hl,de
        jr c,giv_no2
        ld a,h
        or a
        jr nz,giv_no2
        ld a,l
        add a,GN_BW
        jr c,giv_no2
        xor a
        ret

; --- its job (A = ed_job - 32): 32 the page shown under the union into the scratch; 33 the old box's
; clean background from the cache over it; 34 the new box's into the cache; 35-36 the picture (mask AND,
; colours TIMP); 37 onto the page being built; 38 onto the page shown; 39 drawn. 40-41 its end: the
; cache onto the pages; 42 none drawn.
x_gn_feed:
        or a
        jp z,gj32
        dec a
        jp z,gj33
        dec a
        jp z,gj34
        dec a
        jp z,gj35
        dec a
        jp z,gj36
        dec a
        jp z,gj37
        dec a
        jp z,gj38
        dec a
        jp z,gj39
        dec a
        jp z,gj40
        dec a
        jp z,gj41
        dec a
        jp z,gj42
        xor a
        ld (ed_job),a
        ret

gj_union_copy:                  ; gc_* for the union and the scratch; A = the direction, C = the page
        ld (gc_dir),a
        ld a,c
        ld (gc_pg),a
        ld hl,(gn_ux)
        ld (gc_x),hl
        ld a,(gn_uy)
        ld (gc_y),a
        ld a,(gn_uw)
        ld (gc_w),a
        ld a,(gn_uh)
        ld (gc_h),a
        ld a,GN_SX
        ld (gc_ox),a
        ld hl,GN_SY
        ld (gc_oy),hl
        ret
gj_old_copy:                    ; gc_* for the old box and the cache, onto page C
        xor a
        ld (gc_dir),a
        ld a,c
        ld (gc_pg),a
        ld a,(gn_js)
        call gn_six
        ld l,(iy+1)
        ld h,(iy+2)
        ld (gc_x),hl
        ld a,(iy+3)
        ld (gc_y),a
        ld a,GN_BW
        ld (gc_w),a
        ld a,GN_BH
        ld (gc_h),a
        call gj_cx
        ld (gc_ox),a
        ld hl,GN_Y
        ld (gc_oy),hl
        ret

gj32:                           ; the page shown under the union into the scratch
        ld a,1
        ld c,0
        call gj_union_copy
        call gn_copy
        ret nc                  ; (a second part to copy: this step again)
        ld a,33
        ld (ed_job),a
        ret
gj33:                           ; the old box's clean background from the cache over the scratch
        ld a,34
        ld (ed_job),a
        ld a,(gn_js)
        call gn_six
        ld a,(iy+2)
        inc a
        ret z                   ; (none drawn)
        ld l,(iy+1)
        ld h,(iy+2)
        ld de,(gn_ux)
        or a
        sbc hl,de
        ld a,l
        add a,GN_SX
        ld e,a                  ; DX
        ld a,(gn_uy)
        ld b,a
        ld a,(iy+3)
        sub b
        add a,GN_SY-768         ; (GN_SY's line in page 3: DY high byte 3)
        ld d,a
        call gj_cx
        ld l,a
        ld h,GN_Y-768
        ld c,GN_BW
        ld a,0D0h
        jr gn_p3
gj34:                           ; the new box's clean background from the scratch into the cache
        ld a,35
        ld (ed_job),a
        call gj_newofs          ; L = its x in the scratch, H = its line there (page 3)
        call gj_cx
        ld e,a
        ld d,GN_Y-768
        ld c,GN_BW
        ld a,0D0h
        jr gn_p3
gj35:                           ; the picture's mask (LMMM AND: its dark olive 0s)
        ld a,36
        ld (ed_job),a
        ld b,0
        ld a,091h
        jr gj_pic
gj36:                           ; its colours (LMMM TIMP)
        ld a,37
        ld (ed_job),a
        ld b,16
        ld a,098h
gj_pic:                         ; A = the command, B = 0 (its mask) or 16 (its colours)
        push af
        push bc
        call gj_newofs
        ld a,(gn_no)
        add a,l
        ld e,a                  ; DX: the box's x + the picture's offset
        ld d,h
        pop bc
        ld a,(gn_nf)
        add a,a
        add a,a
        add a,a
        add a,a
        add a,a                 ; (32 a picture)
        add a,b
        ld l,a
        ld h,GN_Y-768
        ld c,16
        pop af
gn_p3:                          ; HL = SX, SY (its line in page 3), DE = DX, DY (likewise), C = NX, A = the
        ld (cmd_p+14),a         ; command; NY the box's 16, or the union's for HMMMs from the scratch
        ld a,l
        ld (cmd_p),a
        ld a,h
        ld (cmd_p+2),a
        ld a,e
        ld (cmd_p+4),a
        ld a,d
        ld (cmd_p+6),a
        ld a,3
        ld (cmd_p+3),a
        ld (cmd_p+7),a
        xor a
        ld (cmd_p+1),a
        ld (cmd_p+5),a
        ld (cmd_p+9),a
        ld (cmd_p+11),a
        ld (cmd_p+12),a
        ld (cmd_p+13),a
        ld a,c
        ld (cmd_p+8),a
        ld a,16
        ld (cmd_p+10),a
        ld hl,cmd_p
        jp vdp_cmd_go
gj_cx:                          ; A = the job's slot's cache's x (each slot its own: two grenades can fly)
        ld a,(gn_js)
        or a
        ld a,GN_CX
        ret z
        ld a,GN_CX+GN_BW
        ret
gj_newofs:                      ; L = the new box's x in the scratch, H = its line in page 3
        ld hl,(gn_nx)
        ld de,(gn_ux)
        or a
        sbc hl,de
        ld a,l
        add a,GN_SX
        ld l,a
        ld a,(gn_uy)
        ld b,a
        ld a,(gn_ny)
        sub b
        add a,GN_SY-768
        ld h,a
        ret
gj37:                           ; the scratch onto the page being built (the V9938's, its copy made)
        xor a
        ld c,1
        call gj_union_copy
        call gn_copy
        ret nc
        ld a,38
        ld (ed_job),a
        ret
gj38:                           ; then onto the page shown
        xor a
        ld c,0
        call gj_union_copy
        call gn_copy
        ret nc
        ld a,39
        ld (ed_job),a
        ret
gj39:                           ; (drawn: the slot shows the new box)
        ld a,(gn_js)
        call gn_six
        ld hl,(gn_nx)
        ld (iy+1),l
        ld (iy+2),h
        ld a,(gn_ny)
        ld (iy+3),a
        ld a,(gn_nf)
        ld (iy+4),a
        ld a,(gn_no)
        ld (iy+5),a
        xor a
        ld (ed_job),a
        ret
gj40:                           ; its end: the cache onto the page being built
        ld c,1
        call gj_old_copy
        call gn_copy
        ret nc
        ld a,41
        ld (ed_job),a
        ret
gj41:                           ; then onto the page shown
        ld c,0
        call gj_old_copy
        call gn_copy
        ret nc
        ld a,42
        ld (ed_job),a
        ret
gj42:                           ; (none drawn; its bullet gone: the slot free)
        ld a,(gn_js)
        call gn_six
        ld (iy+1),0FFh
        ld (iy+2),0FFh
        ld a,(iy+0)
        cp 0FEh
        jr nz,gj42a
        ld (iy+0),0FFh
gj42a:
        xor a
        ld (ed_job),a
        ret

; gn_copy: one HMMM between page 3 (gc_ox, gc_oy) and a page (gc_x on the map, line gc_y, gc_w x gc_h),
; to it (gc_dir 0) or from it (1): the page shown (gc_pg 0: the V9958's ring, the V9938's d_page) or the
; V9938's page being built (1, its copy made, its new column at 240 not yet). Clipped to the page; on the
; ring, a rectangle across a page's edge goes in two copies (gn_part 0, then 1). NC: called again for the
; second part; C: done (a command issued, or none to issue).
gn_copy:
        ld a,(is9958)
        or a
        jr z,gc38
        ld a,(gc_pg)            ; V9958: the ring only
        or a
        scf
        ret nz
        ld hl,(gc_x)            ; ring x = x mod 512: its page, its x; the part before the page's edge,
        ld a,h                  ; then the rest at x 0 of the next page
        and 1
        ld d,a                  ; D = the page
        ld e,l                  ; E = its x there
        ld a,(gc_w)
        ld c,a                  ; C = the width
        ld b,0                  ; B = the part of the rectangle skipped (its left)
        ld a,l
        add a,c
        jr nc,gc58b             ; (within the page: one copy)
        jr z,gc58b
        ld a,(gn_part)
        or a
        jr nz,gc58a
        ld a,l                  ; part 0: up to the edge
        neg
        ld c,a
        ld a,1
        ld (gn_part),a
        call gc_go
        or a                    ; (NC: again for the rest)
        ret
gc58a:
        xor a                   ; part 1: the rest, at x 0 of the next page
        ld (gn_part),a
        ld a,l
        neg
        ld b,a                  ; (its left skipped)
        ld a,c
        sub b
        ld c,a
        ld e,0
        ld a,d
        xor 1
        ld d,a
gc58b:
        call gc_go
        scf
        ret
gc38:
        ld a,(gc_pg)
        or a
        jr nz,gc38b
        ld de,(d_base)
        ld a,(d_page)
        jr gc38c
gc38b:
        ld a,(b_state)          ; (no page being built with its copy made: none)
        cp 2
        jr c,gc38x
        ld de,(b_base)
        ld a,(d_page)
        xor 1
gc38c:                          ; DE = the page's base, A = the page
        push af
        ld hl,(gc_x)
        or a
        sbc hl,de               ; HL = its x on the page (signed)
        pop de                  ; (D = the page)
        ld a,(gc_w)
        ld c,a
        ld b,0
        bit 7,h
        jr z,gc38d
        ld a,h                  ; left of it: the part cut (less than its width), or none
        inc a
        jr nz,gc38x
        ld a,l
        neg
        cp c
        jr nc,gc38x
        ld b,a
        ld a,c
        sub b
        ld c,a
        ld hl,0
gc38d:
        ld a,h
        or a
        jr nz,gc38x
        ld e,l
        ld a,240                ; the page being built in its column's state: up to 240
        ld h,a
        ld a,(gc_pg)
        or a
        jr z,gc38e
        ld a,(b_state)
        cp 2
        jr z,gc38f
gc38e:
        ld a,l                  ; else up to 256
        add a,c
        jr nc,gc38g
        jr z,gc38g
        ld a,l
        neg
        ld c,a
        jr gc38g
gc38f:
        ld a,l
        cp h
        jr nc,gc38x
        ld a,h
        sub l
        cp c
        jr nc,gc38g
        ld c,a
gc38g:
        call gc_go
gc38x:
        scf
        ret

gc_go:                          ; D = the page, E = the x on it, C = the width, B = the left skipped: HMMM
        ld a,(gc_ox)            ; between page 3 (gc_ox + B, gc_oy) and the page (E, D x 256 + gc_y)
        add a,b
        ld l,a                  ; (page 3's x)
        ld a,(gc_dir)
        or a
        jr nz,gcg_from
        ld a,l                  ; to the page: SX page 3, DX the page
        ld (cmd_p),a
        ld hl,(gc_oy)
        ld (cmd_p+2),hl
        ld a,e
        ld (cmd_p+4),a
        ld a,(gc_y)
        ld (cmd_p+6),a
        ld a,d
        ld (cmd_p+7),a
        jr gcg_n
gcg_from:                       ; from the page: SX the page, DX page 3
        ld a,e
        ld (cmd_p),a
        ld a,(gc_y)
        ld (cmd_p+2),a
        ld a,d
        ld (cmd_p+3),a
        ld a,l
        ld (cmd_p+4),a
        ld hl,(gc_oy)
        ld (cmd_p+6),hl
gcg_n:
        xor a
        ld (cmd_p+1),a
        ld (cmd_p+5),a
        ld (cmd_p+9),a
        ld (cmd_p+11),a
        ld (cmd_p+12),a
        ld (cmd_p+13),a
        ld a,c
        ld (cmd_p+8),a
        ld a,(gc_h)
        ld (cmd_p+10),a
        ld a,0D0h
        ld (cmd_p+14),a
        ld hl,cmd_p
        jp vdp_cmd_go
