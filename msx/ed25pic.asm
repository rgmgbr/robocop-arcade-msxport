; msx/ed25pic.asm (included by msx/far22.asm with M7_ON 1; F12b2, 2026-11-27): $25's picture, drawn by the bosses'
; page-flip job (msx/boss5.asm F10d3's, on ED-209's engine's object at tc_slot) from the blob ED7 (tools/msxed25.py:
; ED-209's cells at 80 %, one facing stored). A single-page copy of its box (108 x 94) takes about 30 ms (HMMM 5.9 us a
; byte), past the 23 ms a copy started behind the beam has: it would tear (docs/FULL_PORT_PLAN.md, the van's measure),
; so each picture is drawn on the page not shown and the pages flip, as maps 2-6's bosses do.
; The homes, all in page 2 (the tile cache's VRAM; the camera stays still from T + 1): rows 0-5 and 8-13 (tile slots
; 0-95 and 128-223) held empty from the spawn (e7_hold), rows 6-7 and 14-15 kept for the fight's tiles (F12b1's watch:
; the only page 2 writes after the spawn were rows 6-7's):
; - the band (lines 512-605 from x 0): the page shown's lines 130-223 at view x e7_vb0 (55 at the camera's 259) to 255,
;   taken once the play field's work is over (e7_tick, then the set-up's steps 20-21);
; - its guns at x 202: gun 1 (38 x 21) at line 512, gun 2 (32 x 31) at 533, gun 3 (26 x 41) at 564;
; - its bodies in 3 slots (lines 640-733 at x 0, 84, 168): the body wanted and the two next to it; a body is loaded
;   first when wanted, its next in its walk's way meanwhile (a stride every 5 ticks, a body 3.1-3.7 KB, E7_CHUNK a tick).
; One facing in VRAM (e7_sf): a turn empties every home and loads them again, the left facing each line read backwards
; with its nibbles swapped; the picture waits while its cells are missing (the page shown keeps the last one).
; The camera at 259 puts the view's x 0 at page x 3 (e7_x0): on the V9958 a picture is page d_page's x 3-255 and the
; other page's x 0-2 (msx/vdp.asm: R#26 32 x d_page, R#27 the camera's), so a copy across view x 253 goes in two parts;
; the V9938's view ends at its page's right.
; The picture (e7_want, then its job x_e7_feed, a command a call): the union of its box on both pages and the new one
; (lines 130-223) restored from the band on the hidden picture, its body and gun drawn there (LMMM TIMP; its hit's
; flash: TNOT, then TOR), the other objects' rectangles copied from the page shown outside the union (e7_sync), item D's
; boxes in it repaired (x_pv_fix), and the flip. tools/checkframe.py draws the record of the page shown.

E7R:       equ E5O+20           ; (past the fields msx/ed25.asm uses: E5O + 0-19 and 58 on)
e7_r0:     equ E7R              ; page 0's picture: x (word, 0 none), body 1-8, facing (1 left), gun 1-3, flash (1)
e7_r1:     equ E7R+6            ; page 1's
e7_rj:     equ E7R+12           ; the job's
e7_ux:     equ E7R+18           ; the union: its first view x, then its width
e7_uw:     equ E7R+19
e7_set:    equ E7R+20           ; 0: the set-up to come; 1: done (the two pages on); 2: ended, he gone (F12c6)
e7_jf:     equ E7R+21           ; the job's part: bit 0 a command's second part (past the page's edge), bit 1 the TOR
e7_sl:     equ E7R+22           ; 3: each body slot's body 1-8 (0: none), in the facing e7_sf
e7_sf:     equ E7R+25           ; the facing of the cells in VRAM (FFh: none)
e7_gm:     equ E7R+26           ; its guns in VRAM: bit g - 1
e7_ls:     equ E7R+27           ; the home of the cell being loaded: slot 0-2, 3 its gun's
e7_x0:     equ E7R+28           ; the page x of view x 0 (the camera's x less the page's base: 3 at 259)
e7_r23:    equ E7R+29           ; R#23 in the fight
e7_vb0:    equ E7R+30           ; the band's first view x (its page x even)
e7_sx:     equ E7R+31           ; a cell's home: its x (pixels, after the cut), its line (word)
e7_sy:     equ E7R+32
e7_vx:     equ E7R+34           ; a copy's first view x and width
e7_vw:     equ E7R+35
E7R_END:   equ E7R+36
        if E7R_END > e5_stop
        error "msx/ed25pic.asm: its state over msx/ed25.asm's"
        endif
e7_lk:     equ ED_PH+7          ; the cell being loaded (0-7 a body, 8-10 a gun; FFh: none): ED-209's loader's bytes
e7_ll:     equ ED_PH+8          ; its lines loaded                   (msx/ed209.asm ed_lk-ed_bud, map 1's only)
e7_src:    equ ED_PH+9          ; word: its next line's offset in ED7
e7_vl:     equ ED_PH+11         ; word: its next line's VRAM line
e7_hx:     equ ED_PH+13         ; its home's x in bytes, its bytes a line, its lines
e7_hw:     equ ED_PH+14
e7_hh:     equ ED_PH+15
e7_bud:    equ ED_PH+16         ; word: the bytes still allowed this tick
E7_TOP:    equ 130              ; its box's lines: 130-223 (its feet's line 479 - 256; the bodies' least dy -93)
E7_LINES:  equ 94
E7_FEET:   equ 223
E7_BAND_L: equ 512
E7_GUN_X:  equ 202
E7_SL_L:   equ 640
E7_BX0:    equ -40              ; its box from its feet: facing right x - 40, left x - 50, 92 wide (ed25.inc E25_BOX*)
E7_BX1:    equ -50
E7_BW:     equ 92
E7_CHUNK:  equ 768              ; the bytes loaded a tick (three times as many while the body or gun wanted is missing)

; --- (the spawn, before x_e25_init: tc_slot's entries of the tiles held are $25's bytes) page 2's rows 0-5 and 8-13
; held (tc_ref 2) and empty, every tile under 124 unlinked from its slot, the picture's state cleared
e7_hold:
        ld c,0
q7_eh1:
        ld a,c
        cp 96
        jr c,q7_eh2
        cp 128
        jr c,q7_eh6
        cp 224
        jr c,q7_eh2
        cp TC_SLOTS
        jr nc,q7_eh4
q7_eh6:                         ; (F12b3) rows 6-7 and 14-15 stay the cache's, but a tile under 124 in them is unlinked
        ld b,0                  ; from its slot (tc_tile FFFFh): the clock taking the slot would write FFh into its
        ld hl,tc_tile+1         ; tc_slot entry, $25's byte (F12b2's foreign write: tcg4, PC 4B29h, on the HB)
        add hl,bc
        add hl,bc
        ld a,(hl)
        or a
        jr nz,q7_eh3
        dec hl
        ld a,(hl)
        cp 124
        jr nc,q7_eh3
        ld (hl),0FFh
        inc hl
        ld (hl),0FFh
        jr q7_eh3
q7_eh2:
        ld b,0
        ld hl,tc_ref
        add hl,bc
        ld (hl),2
        ld hl,tc_tile
        add hl,bc
        add hl,bc
        ld e,(hl)
        ld (hl),0FFh
        inc hl
        ld d,(hl)
        ld (hl),0FFh
        ld a,d
        and e
        inc a
        jr z,q7_eh3
        ld a,d                  ; (a tile under 124: tc_slot's entry is $25's byte, its block E5O, kept: none of
        or a                    ; them is fetched again in the fight, F12b1's watch)
        jr nz,q7_eh2b
        ld a,e
        cp 124
        jr c,q7_eh3
q7_eh2b:
        ld hl,tc_slot
        add hl,de
        ld (hl),0FFh
q7_eh3:
        inc c
        jr q7_eh1
q7_eh4:
        ld hl,E5O+16            ; (its hit's bytes and flash, then the picture's)
        ld b,E7R_END-E5O-16
        xor a
q7_eh5:
        ld (hl),a
        inc hl
        djnz q7_eh5
        dec a
        ld (e7_sf),a
        ld (e7_lk),a
        ret

; --- the tick's part (from the spawn on, after its own): the set-up once the play field's work is over, then the
; loads and the picture wanted
e7_tick:
        ld a,(e7_set)
        or a
        jr nz,q7_et3
        ld a,(ex_job)
        or a
        ret nz
        ld a,(cj_row)           ; (msx/boss5.asm bl_bg's: no column job, crate, camera move or page build)
        cp CJ_END
        ret c
        ld a,(cr_jk)
        or a
        ret nz
        ld a,(cam_rem)
        or a
        ret nz
        ld a,(is9958)
        or a
        jr nz,q7_et1
        ld a,(b_state)
        dec a
        cp 2
        ret c
q7_et1:
        ld hl,(cam_x)           ; the view's page x 0: V9958 the ring's (cam_x + v) & 255, V9938 cam_x + v - d_base
        ld a,(is9958)
        or a
        jr nz,q7_et2
        ld de,(d_base)
        or a
        sbc hl,de
q7_et2:
        ld a,l
        ld (e7_x0),a
        add a,56                ; the band from view x 55 or 56: its page x even
        and 0FEh
        sub l
        ld (e7_vb0),a
        ld a,(nx_r23)
        ld (e7_r23),a
        xor a
        ld (e7_jf),a
        ld a,20
        ld (ex_job),a
        ret
q7_et3:                         ; (F12c6) e7_set 2: the two pages ended, he gone: (F12c8) his object given back
        dec a
        jp nz,e7_free
        call e7_ldr
        call e7_want
        ld a,(e5_die)           ; (F12c6) gone, no job, the last flip shown and the page shown's record none: the
        inc a                   ; two pages off, the play field's own pages and builds back. Left on, every build's
        ret nz                  ; flip past the lock met a job's flip back (d_page 0 at each col_start: page 0 never
        ld hl,ex_job            ; built again, page 1 its copy shifted, columns 32-47 never shown: F12c5's windows
        or (hl)                 ; at the camera's 512, F12c6 k8)
        ld hl,vf_job
        or (hl)
        ld hl,vf_win
        or (hl)
        ret nz
        ld hl,e7_r0
        ld a,(d_page)
        or a
        jr z,q7_eo1
        ld hl,e7_r1
q7_eo1:
        ld a,(hl)
        inc hl
        or (hl)
        ret nz
        ld (vf_on),a            ; (A 0)
        ld (b_state),a          ; (a build begun under the two pages dropped: the camera's next step begins one
        ld a,2                  ; from the page shown, x_camv_ready; the V9958's ring: e7_free)
        ld (e7_set),a
        ret

; --- (F12c8) e7_set 2 and his missiles gone: $25 retired, e5_on 4 (msx/ed25.asm's tick skips him; msx/kid27.asm k7_lk
; gives the locks back and k7_slot shows $27 from then). His object E5O is tc_slot's entries 0-123 (E5_END), which the
; scroll reads as tile slots: past the lock every tile under 124 was copied from the slot his byte named (F12c8's trace,
; k5 on the Expert: 211 of 256 copies, tc_tile FFFFh, 174 from page 2's row 0, his band's home: F12c5's windows where the
; office wall is). The entries are made "none" (FFh) again before the camera moves, and page 2's rows 0-5 go back to
; the cache (rows 8-13, the taker's home, stay held: msx/kid27.asm k7_slot).
e7_free:
        ld hl,M26
        ld de,M26_LEN
        ld b,M26_N
q7_ef1:
        ld a,(hl)
        or a
        ret nz
        add hl,de
        djnz q7_ef1
        ld (mk_n),a             ; (A 0: the ITEM marker's rows no longer the missiles', msx/ed25.asm m26_wo)
        ld a,4
        ld (e5_on),a
        ld hl,tc_slot
        ld de,tc_slot+1
        ld bc,E5_END-tc_slot-1
        ld (hl),0FFh
        ldir
        ld hl,tc_ref
        ld de,tc_ref+1
        ld bc,95
        ld (hl),0
        ldir
        ld a,(is9958)           ; V9958: the ring's half 0 held the two pages' copies: its columns (32 on) drawn
        or a                    ; again as the camera comes (v58_columns), (F12c12) once the entries are none.
        ret z                   ; Cut at e7_set 2 (F12c6), columns 32-33 were drawn at once from the slots his bytes
        ld a,(col_hi)           ; named: on the HB-F1XDJ (k5) column 32's row 3 came from slot 0, page 2's row 0 (his
        cp 32                   ; band's home), an 8 x 16 grey block at the view's left from the camera's 512. The
        ret c                   ; view meanwhile shows only the ring's x 0-2 of them, the two pages' last copy (the
        ld a,31                 ; camera still till e5_on 4)
        ld (col_hi),a
        ret

; --- the loader: E7_CHUNK bytes a tick, the cells of the facing it shows
e7_ldr:
        ld a,(e5_face)
        ld hl,e7_sf
        cp (hl)
        jr z,q7_eld1
        ld b,a                  ; (a turn: every home emptied, once no job draws from them)
        ld a,(ex_job)
        dec a
        cp 3
        ret c
        ld (hl),b
        xor a
        ld (e7_sl),a
        ld (e7_sl+1),a
        ld (e7_sl+2),a
        ld (e7_gm),a
        dec a
        ld (e7_lk),a
q7_eld1:
        call e7_fw
        ld a,c
        call e7_slot
        jr c,q7_eld2
        call e7_fg
        call e7_gbit
        ld hl,E7_CHUNK
        jr nz,q7_eld3
q7_eld2:
        ld hl,3*E7_CHUNK
q7_eld3:
        ld (e7_bud),hl
q7_eld4:
        ld a,(e7_lk)
        inc a
        jr nz,q7_eld5
        call e7_pick
        ret c
        call e7_start
q7_eld5:
        call e7_line
        ld hl,(e7_bud)
        bit 7,h
        ret nz
        ld a,h
        or l
        ret z
        jr q7_eld4

e7_fw:                          ; C = the body wanted (its frame; 0 before its first tick: 1)
        ld a,(e5_f)
        or a
        jr nz,q7_efw1
        inc a
q7_efw1:
        ld c,a
        ret
e7_fg:                          ; A = the gun wanted (0: 1)
        ld a,(e5_gf)
        or a
        ret nz
        inc a
        ret
e7_slot:                        ; A = a body: NC, A = its slot; C: in none
        ld hl,e7_sl
        ld b,3
        ld c,0
q7_esl1:
        cp (hl)
        jr z,q7_esl2
        inc hl
        inc c
        djnz q7_esl1
        scf
        ret
q7_esl2:
        ld a,c
        or a
        ret
e7_gbit:                        ; A = a gun 1-3: NZ when in VRAM
        ld b,a
        ld a,(e7_gm)
q7_egb1:
        rrca
        djnz q7_egb1
        sbc a,a
        ret

e7_pick:                        ; the next cell (NC: A, its home in e7_ls; C: none): the body wanted, its gun, the next
        call e7_fw              ; body and the last, the other guns
        ld a,c
        call q7_epk_body
        ret nc
        call e7_fg
        ld b,a
        call q7_epk_gun
        ret nc
        call e7_fw
        ld a,c
        inc a
        cp 9
        jr c,q7_epk1
        ld a,1
q7_epk1:
        call q7_epk_body
        ret nc
        call e7_fw
        ld a,c
        dec a
        jr nz,q7_epk2
        ld a,8
q7_epk2:
        call q7_epk_body
        ret nc
        ld b,1
        call q7_epk_gun
        ret nc
        ld b,2
        call q7_epk_gun
        ret nc
        ld b,3
q7_epk_gun:                        ; B = a gun: NC and A its cell when VRAM lacks it; C: in VRAM
        push bc
        ld a,b
        call e7_gbit
        pop bc
        scf
        ret nz
        ld a,3
        ld (e7_ls),a
        ld a,b
        add a,7
        or a
        ret
q7_epk_body:                       ; A = a body: NC and A its cell, e7_ls the slot given; C: in a slot, or no slot free
        ld d,a
        call e7_slot
        ccf
        ret c
        ld e,0
        ld hl,e7_sl
q7_epb1:
        ld a,(hl)
        or a
        jr z,q7_epb2
        call q7_epk_keep
        jr nz,q7_epb2
        inc hl
        inc e
        ld a,e
        cp 3
        jr c,q7_epb1
        scf
        ret
q7_epb2:
        ld (hl),0               ; (the slot empty while it loads)
        ld a,e
        ld (e7_ls),a
        ld a,d
        dec a
        or a
        ret
q7_epk_keep:                       ; A = a slot's body: Z when kept (the body wanted, next to it, or the job's: steps 1-2)
        push bc
        ld b,a
        call e7_fw
        ld a,b
        cp c
        jr z,q7_ekz
        ld a,c
        inc a
        cp 9
        jr c,q7_ek1
        ld a,1
q7_ek1:
        cp b
        jr z,q7_ekz
        ld a,c
        dec a
        jr nz,q7_ek2
        ld a,8
q7_ek2:
        cp b
        jr z,q7_ekz
        ld a,(ex_job)
        dec a
        cp 2
        jr nc,q7_eknz
        ld a,(e7_rj+2)
        cp b
        jr z,q7_ekz
q7_eknz:
        or 1
        pop bc
        ret
q7_ekz:
        xor a
        pop bc
        ret

e7_start:                       ; A = the cell to load (e7_ls its home): its bytes, size and home
        ld (e7_lk),a
        ld c,a
        xor a
        ld (e7_ll),a
        ld a,c
        add a,a
        ld e,a
        ld d,0
        ld hl,e7_off
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld (e7_src),de
        ld a,c
        call e7_cgp
        ld a,(hl)
        srl a
        ld (e7_hw),a
        inc hl
        ld a,(hl)
        ld (e7_hh),a
        ld a,(e7_ls)
        cp 3
        jr z,q7_est1
        ld e,a
        ld d,0
        ld hl,e7_slx
        add hl,de
        ld a,(hl)
        ld (e7_hx),a
        ld hl,E7_SL_L
        ld (e7_vl),hl
        ret
q7_est1:
        ld a,E7_GUN_X/2
        ld (e7_hx),a
        ld a,c
        sub 8
        call e7_gyl_at
        ld (e7_vl),hl
        ret
e7_gyl_at:                      ; A = a gun 0-2: HL = its home's line
        add a,a
        ld e,a
        ld d,0
        ld hl,e7_gyl
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ret
e7_cgp:                         ; A = a cell: HL -> its w, h, dx facing right, dx facing left, dy
        ld l,a
        ld h,0
        ld e,l
        ld d,h
        add hl,hl
        add hl,hl
        add hl,de
        ld de,e7_cg
        add hl,de
        ret

e7_line:                        ; a line of the cell under way (facing left: read backwards, its nibbles swapped)
        ld hl,(e7_vl)
        ld a,l
        rla
        ld a,h
        rla
        ld b,a
        ld a,l
        and 127
        srl a
        ld h,a
        ld a,0
        rra
        ld l,a
        ld a,(e7_hx)
        or l
        ld l,a
        ld a,b
        call vram_ati
        ld a,(sh_8)
        push af
        ld de,(e7_src)
        ld a,(e7_hw)
        ld c,a
        ld a,(e7_sf)
        or a
        jr nz,q7_eln_l
q7_eln_r:
        call e7_at
        cp c
        jr c,q7_elr1
        ld a,c
q7_elr1:
        ld b,a
        push bc
        push de
        ld c,VDP_DATA
        call outi_b
        pop de
        pop bc
        ld a,e
        add a,b
        ld e,a
        jr nc,q7_elr2
        inc d
q7_elr2:
        ld a,c
        sub b
        ld c,a
        jr nz,q7_eln_r
        jr q7_eln_end
q7_eln_l:
        ld a,c
        dec a
        add a,e
        ld e,a
        jr nc,q7_ell0
        inc d
q7_ell0:
        call e7_atb
        cp c
        jr c,q7_ell1
        ld a,c
q7_ell1:
        ld b,a
        push bc
        push de
        ld c,VDP_DATA
q7_ell2:
        ld a,(hl)
        dec hl
        rrca
        rrca
        rrca
        rrca
        out (c),a
        djnz q7_ell2
        pop de
        pop bc
        ld a,e
        sub b
        ld e,a
        jr nc,q7_ell3
        dec d
q7_ell3:
        ld a,c
        sub b
        ld c,a
        jr nz,q7_ell0
q7_eln_end:
        pop af
        call map8
        ld a,(e7_hw)
        ld e,a
        ld d,0
        ld hl,(e7_src)
        add hl,de
        ld (e7_src),hl
        ld hl,(e7_vl)
        inc hl
        ld (e7_vl),hl
        ld hl,(e7_bud)
        or a
        sbc hl,de
        ld (e7_bud),hl
        ld hl,e7_ll
        inc (hl)
        ld a,(e7_hh)
        cp (hl)
        ret nz
        ld a,(e7_lk)            ; (the cell in VRAM)
        cp 8
        jr nc,q7_eln_g
        inc a
        ld b,a
        ld a,(e7_ls)
        ld e,a
        ld d,0
        ld hl,e7_sl
        add hl,de
        ld (hl),b
        jr q7_eln_x
q7_eln_g:
        sub 7
        ld b,a
        ld a,1
        dec b
        jr z,q7_elg2
q7_elg1:
        add a,a
        djnz q7_elg1
q7_elg2:
        ld hl,e7_gm
        or (hl)
        ld (hl),a
q7_eln_x:
        ld a,0FFh
        ld (e7_lk),a
        ret
e7_at:                          ; DE = an offset in ED7: its bank at 8000h, HL -> its byte, A = the bytes from it to its
        call e7_bk              ; bank's end (255 at most)
        cp 1Fh
        ld a,255
        jr c,q7_eat1
        ld a,l
        neg
        jr nz,q7_eat1
        ld a,255
q7_eat1:
        set 7,h
        ret
e7_atb:                         ; the same, A = the bytes from its bank's start to it (255 at most)
        call e7_bk
        or a
        ld a,255
        jr nz,q7_eab1
        ld a,l
        inc a
        jr nz,q7_eab1
        ld a,255
q7_eab1:
        set 7,h
        ret
e7_bk:                          ; DE = an offset in ED7: its bank mapped at 8000h, HL = DE & 1FFFh, A = H
        ld a,d
        rlca
        rlca
        rlca
        and 7
        add a,ED7_BANK
        call map8
        ld a,d
        and 1Fh
        ld h,a
        ld l,e
        ret

; --- the picture wanted (msx/boss5.asm b5_want's): a job when its record differs from the page shown's and VRAM
; holds its cells
e7_want:
        ld a,(ex_job)
        or a
        ret nz
        ld a,(vf_on)
        or a
        ret z
        ld hl,0                 ; x: none once gone
        ld a,(e5_die)
        inc a
        jr z,q7_ew1
        ld hl,(e5_x)
q7_ew1:
        ld (e7_rj),hl
        call e7_fw
        ld a,c
        ld (e7_rj+2),a
        ld a,(e5_face)
        ld (e7_rj+3),a
        call e7_fg
        ld (e7_rj+4),a
        ld a,(E5O+19)           ; (its hit's flash: ED-209's ex_fl)
        or a
        jr z,q7_ew2
        ld a,1
q7_ew2:
        ld (e7_rj+5),a
        ld a,h
        or l
        jr z,q7_ew3
        ld a,(e7_sf)            ; its cells in VRAM? else not yet
        ld hl,e7_rj+3
        cp (hl)
        ret nz
        ld a,(e7_rj+2)
        call e7_slot
        ret c
        ld a,(e7_rj+4)
        call e7_gbit
        ret z
q7_ew3:
        ld hl,(e7_rj)           ; (F12c13) gone, on the V9958: against page 1's record while it is not none. Picture 1
        ld a,h                  ; (page 1's x 3-255, page 0's x 0-2) is the ring's view at the camera's 259 once the
        or l                    ; two pages end (vf_on 0: R#26 the ring's, msx/vdp.asm). Checked against the page
        jr nz,q7_ew5            ; shown only, k5 on the HB-F1XDJ ended them with page 0 shown none and page 1 still
        ld a,(is9958)           ; his last picture (body 5): the ring showed it at world x 462-514 till the camera
        or a                    ; passed. A job now draws picture 1 none and flips to it (d_page 1, the ring's page;
        jr z,q7_ew5             ; from page 1 shown with him, two jobs); the V9938's path is unchanged
        ld hl,(e7_r1)
        ld a,h
        or l
        ld a,1
        jr nz,q7_ew6
q7_ew5:
        ld a,(d_page)           ; against the page shown's
q7_ew6:
        call e7_rec
        ld de,e7_rj
        ld b,6
q7_ew4:
        ld a,(de)
        cp (hl)
        jr nz,q7_ew_go
        inc hl
        inc de
        djnz q7_ew4
        ret
q7_ew_go:
        ld a,0FFh
        ld (e7_ux),a
        xor a
        ld (e7_uw),a
        ld hl,e7_r0
        call e7_ub
        ld hl,e7_r1
        call e7_ub
        ld hl,e7_rj
        call e7_ub
        ld a,(e7_ux)
        inc a
        jr nz,q7_ewg1
        xor a                   ; (none in view on either page: both pages' records the job's)
        call e7_set1
        ld a,1
        jp e7_set1
q7_ewg1:
        ld a,(e7_ux)
        ld c,a
        ld a,(e7_uw)
        sub c
        inc a
        ld (e7_uw),a
        ld b,a
        ld a,(e7_x0)            ; (vf_hcopy's and e7_sync's: its page x, the part before the page's edge)
        add a,c
        ld (vf_ux),a
        neg
        jr z,q7_ewg2
        cp b
        jr nc,q7_ewg2
        ld b,a
q7_ewg2:
        ld a,b
        ld (vf_uw),a
        ld a,E7_TOP
        ld (vf_uy),a
        ld a,E7_LINES
        ld (vf_uh),a
        xor a
        ld (e7_jf),a
        inc a
        ld (vf_job),a
        ld (ex_job),a
        ret
e7_ub:                          ; HL -> a picture's record: its box (in view) into the union (first, last)
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld a,d
        or e
        ret z
        inc hl
        inc hl
        ld a,(hl)
        ld hl,E7_BX0
        or a
        jr z,q7_eub1
        ld hl,E7_BX1
q7_eub1:
        add hl,de
        ld de,(cam_x)
        or a
        sbc hl,de
        dec h
        ld a,h
        or a
        ret nz                  ; (wholly right of the view; never left of it: x >= 624)
        ld a,(e7_ux)
        cp l
        jr c,q7_eub2
        ld a,l
        ld (e7_ux),a
q7_eub2:
        ld a,l
        add a,E7_BW-1
        jr nc,q7_eub3
        ld a,255
q7_eub3:
        ld hl,e7_uw
        cp (hl)
        ret c
        ld (hl),a
        ret
e7_rec:                         ; A = a page: HL -> its picture's record
        ld hl,e7_r0
        or a
        ret z
        ld hl,e7_r1
        ret
e7_set1:                        ; A = a page: its record the job's
        call e7_rec
        ex de,hl
        ld hl,e7_rj
        ld bc,6
        ldir
        ret

; --- e7_part: C = 0 the hidden picture, 1 the page shown: the part e7_jf bit 0 of view x [e7_vx, e7_vx + e7_vw):
; A its width (0: none), E its page x, D its page, B its first x from e7_vx; carry: a second part follows (part 0 of
; a copy across the page's edge, view x 256 - x0: the V9958's other page, the V9938's off its page)
e7_part:
        ld a,(is9958)
        or a
        jr z,q7_ept38
        ld a,(e7_x0)
        neg
        ld l,a                  ; L = the edge (0: none)
        ld a,(e7_vx)
        ld b,a
        ld a,(e7_vw)
        ld h,a
        ld a,(e7_jf)
        rrca
        jr c,q7_ept1
        ld a,l
        or a
        jr z,q7_ept0
        ld a,b
        cp l
        jr nc,q7_ept_s
        ld a,l
        sub b
        cp h
        jr nc,q7_ept0
        ld h,a
        call q7_ept_b
        scf
        ret
q7_ept0:
        call q7_ept_b
        or a
        ret
q7_ept_b:
        ld a,(e7_x0)
        add a,b
        ld e,a
        call q7_ept_pg
        ld b,0
        ld a,h
        ret
q7_ept1:
        ld a,b
        add a,h
        sub l
        ld h,a
        ld a,l
        sub b
        ld b,a
        ld e,0
        jr q7_ept_s2
q7_ept_s:
        ld a,b
        sub l
        ld e,a
        ld b,0
q7_ept_s2:
        ld a,(is9958)
        or a
        jr z,q7_ept_n
        call q7_ept_pg
        ld a,d
        xor 1
        ld d,a
        ld a,h
        or a
        ret
q7_ept_n:
        xor a
        ret
q7_ept38:                       ; (the V9938: one part, its page x v + x0, x0 = cam_x - d_base signed -7..8, cut to
        ld a,(e7_x0)            ; its page; the view's first columns left of the page when x0 < 0)
        ld e,a
        rla
        sbc a,a
        ld d,a
        ld a,(e7_vx)
        ld l,a
        ld h,0
        add hl,de
        ld a,(e7_vw)
        ld b,a
        ld a,h
        or a
        jr z,q7_e38b
        inc a
        jr nz,q7_ept_n
        ld a,l
        neg
        cp b
        jr nc,q7_ept_n
        ld h,a
        ld a,b
        sub h
        ld b,a
        ld a,h
        ld l,0
        jr q7_e38c
q7_e38b:
        xor a
q7_e38c:
        push af
        ld a,l
        neg
        jr z,q7_e38d
        cp b
        jr nc,q7_e38d
        ld b,a
q7_e38d:
        ld e,l
        call q7_ept_pg
        pop af
        ld h,b
        ld b,a
        ld a,h
        or a
        ret
q7_ept_pg:                         ; C = 0 the hidden picture, 1 the page shown: D = the page of its bulk (before the
        call e7_shp             ; set-up's end the V9958's is the ring's: the camera's x's page)
        xor c
        xor 1
        ld d,a
        ret
e7_shp:                         ; A = the page shown (its bulk)
        ld a,(e7_set)
        or a
        ld a,(d_page)
        ret nz
        ld a,(is9958)
        or a
        ld a,(d_page)
        ret z
        ld a,(cam_x+1)
        and 1
        ret

; --- its job's steps (bb_call from msx/ed209.asm x_ed_feed through j_vb_feed, A = ex_job; the VDP idle): 1 the band
; over the union, 2 its body, 3 its gun, 4 the sync, item D's boxes and the flip (feed_step only); 20-21 the set-up's
x_e7_feed:
        cp 4
        jr c,q7_xf1
        ld c,a
        ld hl,2                 ; (bb_call's caller's return: the pump's, pmp_fed, or feed_step's)
        add hl,sp
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld hl,pmp_fed
        or a
        sbc hl,de
        ret z
        ld a,c
q7_xf1:
        push ix
        push iy
        call q7_xf2
        pop iy
        pop ix
        ret
q7_xf2:
        cp 20
        jp z,e7_s20
        jp nc,e7_s21
        dec a
        jr z,e7_j1
        dec a
        jp z,e7_j2
        dec a
        jp z,e7_j3
        dec a
        jp z,e7_j4
        ret

e7_j1:                          ; (1) the band over the union on the hidden picture (HMMM; an odd part LMMM), once the
        ld a,(vf_win)           ; last flip is shown
        or a
        ret nz
        ld a,(e7_ux)
        ld (e7_vx),a
        ld a,(e7_uw)
        ld (e7_vw),a
        ld c,0
        call e7_part
        call q7_ej_adv
        or a
        ret z
        ld c,a
        ld (cmd_p+8),a
        ld a,e
        ld (cmd_p+4),a
        ld a,E7_TOP
        ld (cmd_p+6),a
        ld a,d
        ld (cmd_p+7),a
        ld a,(e7_ux)
        add a,b
        ld hl,e7_vb0
        sub (hl)
        ld (cmd_p),a
        ld hl,E7_BAND_L
        ld (cmd_p+2),hl
        ld a,E7_LINES
        ld (cmd_p+10),a
q7_ej_hl:                          ; (C = the width, E = the page x) HMMM, or LMMM IMP for an odd x or width
        ld a,e
        or c
        rrca
        ld a,0D0h
        jp nc,e7_go
        ld a,090h
        jp e7_go

e7_j2:                          ; (2) its body: LMMM from its slot onto the hidden picture
        ld hl,(e7_rj)
        ld a,h
        or l
        jp z,q7_ej_next
        ld a,(e7_rj+2)
        call e7_slot
        jp c,q7_ej_next            ; (never: the job waited for it)
        ld e,a
        ld d,0
        ld hl,e7_slx
        add hl,de
        ld a,(hl)
        add a,a
        ld (e7_sx),a
        ld hl,E7_SL_L
        ld (e7_sy),hl
        ld a,(e7_rj+2)
        dec a
        ld de,0
        jr q7_ej_cell
e7_j3:                          ; (3) its gun at the gun's place for its body (dx mirrored facing left)
        ld hl,(e7_rj)
        ld a,h
        or l
        jp z,q7_ej_next
        ld a,(e7_rj+4)
        dec a
        call e7_gyl_at
        ld (e7_sy),hl
        ld a,E7_GUN_X
        ld (e7_sx),a
        ld a,(e7_rj+2)
        dec a
        add a,a
        ld e,a
        ld d,0
        ld hl,e5_gun_at
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld a,(e7_rj+3)
        or a
        jr z,q7_ej3a
        ld a,e
        neg
        ld e,a
q7_ej3a:
        ld a,(e7_rj+4)
        add a,7
q7_ej_cell:                        ; A = the cell, E = dx, D = dy of its place from the feet; e7_sx, e7_sy its home
        push de
        call e7_cgp
        pop de
        ld b,(hl)               ; B = its width
        inc hl
        ld c,(hl)               ; C = its lines
        inc hl
        ld a,(e7_rj+3)
        or a
        jr z,q7_ejc1
        inc hl
q7_ejc1:
        ld a,(hl)
        add a,e
        push af                 ; (its left from the feet)
        inc hl
        ld a,(e7_rj+3)
        or a
        jr nz,q7_ejc2
        inc hl
q7_ejc2:
        ld a,(hl)
        add a,d
        add a,E7_FEET
        ld (cmd_p+6),a          ; DY: its page line
        ld a,c
        ld (cmd_p+10),a         ; NY
        pop af
        ld e,a
        rla
        sbc a,a
        ld d,a
        ld hl,(e7_rj)
        add hl,de
        ld de,(cam_x)
        or a
        sbc hl,de
        dec h                   ; HL = its view x
        ld a,h
        or a
        jr z,q7_ejc_in
        inc a
        jp nz,q7_ej_next           ; (right of the view)
        ld a,l                  ; (left of it by -L: cut)
        neg
        cp b
        jp nc,q7_ej_next
        ld e,a
        ld a,b
        sub e
        ld b,a
        ld a,(e7_sx)
        add a,e
        ld (e7_sx),a
        xor a
        jr q7_ejc_x
q7_ejc_in:
        ld a,l
q7_ejc_x:
        ld (e7_vx),a
        neg
        jr z,q7_ejc_w
        cp b
        jr nc,q7_ejc_w
        ld b,a
q7_ejc_w:
        ld a,b
        ld (e7_vw),a
        ld c,0
        call e7_part
        push af
        ld a,(e7_rj+5)          ; C = the op: TIMP; flashing TNOT, then TOR
        or a
        ld c,098h
        jr z,q7_ejo1
        ld a,(e7_jf)
        and 2
        ld c,09Ch
        jr z,q7_ejo1
        ld c,09Ah
q7_ejo1:
        pop af
        call q7_ej_adv
        or a
        ret z
        ld (cmd_p+8),a
        ld a,e
        ld (cmd_p+4),a
        ld a,d
        ld (cmd_p+7),a
        ld a,(e7_sx)
        add a,b
        ld (cmd_p),a
        ld hl,(e7_sy)
        ld (cmd_p+2),hl
        ld a,c
        jp e7_go
q7_ej_next:                        ; (nothing to draw: the next step)
        xor a
        ld (e7_jf),a
        ld hl,ex_job
        inc (hl)
        ret
q7_ej_adv:                         ; carry: the command's second part next; else its TOR pass (steps 2-3, flashing), or the
        push af                 ; next step; A, BC, DE kept
        ld hl,e7_jf
        jr nc,q7_eja1
        set 0,(hl)
        pop af
        ret
q7_eja1:
        res 0,(hl)
        ld a,(e7_rj+5)
        or a
        jr z,q7_eja2
        ld a,(ex_job)
        cp 2
        jr c,q7_eja2
        bit 1,(hl)
        jr nz,q7_eja2
        set 1,(hl)
        pop af
        ret
q7_eja2:
        ld (hl),0
        ld hl,ex_job
        inc (hl)
        pop af
        ret

e7_j4:                          ; (4) the sync, item D's boxes, the flip (msx/boss5.asm bf3's)
        ld a,(pv_due)
        and 010h
        ret nz
        ld a,(fo_busy)
        or a
        ret nz
        ld a,1
        ld (vf_own),a
        call e7_sync
        xor a
        ld (vf_own),a
        call vdp_wait
        call e7_dfix
        ld a,(d_page)
        xor 1
        push af
        call e7_set1
        pop bc
        ld a,b
        rrca
        rrca
        rrca
        ld c,a
        di
        ld a,(cur_a)
        and 0DFh
        or c
        ld (cur_a),a
        ld a,(nx_a)
        and 0DFh
        or c
        ld (nx_a),a
        ld a,b
        ld (d_page),a
        ld a,1
        ld (vf_win),a
        ei
        xor a
        ld (vf_dn),a
        ld (ex_job),a
        ld (vf_job),a
        ld (e7_jf),a
        ret

e7_go:                          ; A = the command; cmd_p's SX, SY, DX, DY (words but DX's), NX, NY's low bytes set
        ld (cmd_p+14),a
        xor a
        ld (cmd_p+9),a
e7_go9:
        xor a
        ld (cmd_p+1),a
        ld (cmd_p+5),a
        ld (cmd_p+11),a
        ld (cmd_p+12),a
        ld (cmd_p+13),a
        inc a
        ld (vf_own),a
        ld hl,cmd_p
        call vdp_cmd_go
        xor a
        ld (vf_own),a
        ret

; --- the set-up's steps (feed_step's): 20 the band, 21 the pages
e7_s20:                         ; (20) the band: the page shown's lines 130-223 at view x e7_vb0-255 into page 2's 512 on
        ld a,(e7_vb0)
        ld (e7_vx),a
        neg
        ld (e7_vw),a
        ld c,1
        call e7_part
        ld hl,e7_jf
        jr nc,q7_es20a
        set 0,(hl)
        jr q7_es20b
q7_es20a:
        ld (hl),0
        ld hl,ex_job
        inc (hl)
q7_es20b:
        or a
        ret z
        ld c,a
        ld (cmd_p+8),a
        ld a,e
        ld (cmd_p),a
        ld a,E7_TOP
        ld (cmd_p+2),a
        ld a,d
        ld (cmd_p+3),a
        ld a,(e7_vx)
        add a,b
        ld hl,e7_vb0
        sub (hl)
        ld (cmd_p+4),a
        ld hl,E7_BAND_L
        ld (cmd_p+6),hl
        ld a,E7_LINES
        ld (cmd_p+10),a
        jp q7_ej_hl
e7_s21:                         ; (21) the page shown onto the other picture (its lines from R#23, 200), then the pages on
        ld a,(e7_r23)
        ld (cmd_p+2),a
        ld (cmd_p+6),a
        ld a,PLAY_H
        ld (cmd_p+10),a
        call e7_shp
        ld (cmd_p+3),a
        xor 1
        ld (cmd_p+7),a
        ld a,(is9958)
        or a
        jr nz,q7_es21a
        xor a                   ; (the V9938: its whole lines)
        ld (cmd_p),a
        ld (cmd_p+4),a
        ld (cmd_p+8),a
        inc a
        ld (cmd_p+9),a
        call e7_on
        ld a,0D0h
        ld (cmd_p+14),a
        jp e7_go9
q7_es21a:
        ld hl,e7_jf             ; (the V9958: the bulk from its first even x, its odd first column, the other page's
        ld a,(hl)               ; x 0 to x0 - 1)
        inc (hl)
        or a
        jr nz,q7_es21c
        ld a,(e7_x0)
        inc a
        and 0FEh
        ld (cmd_p),a
        ld (cmd_p+4),a
        neg
        ld (cmd_p+8),a
        ld a,0
        jr nz,q7_es21b
        inc a
q7_es21b:
        ld (cmd_p+9),a
        ld a,0D0h
        ld (cmd_p+14),a
        jp e7_go9
q7_es21c:
        dec a
        jr nz,q7_es21d
        ld a,(e7_x0)
        bit 0,a
        ret z
        ld (cmd_p),a
        ld (cmd_p+4),a
        ld a,1
        ld (cmd_p+8),a
        ld a,090h
        jp e7_go
q7_es21d:
        ld a,(cmd_p+3)          ; (the sliver: the other page's x 0 to x0 - 1, the pages swapped)
        ld b,a
        ld a,(cmd_p+7)
        ld (cmd_p+3),a
        ld a,b
        ld (cmd_p+7),a
        call e7_on
        ld a,(e7_x0)
        or a
        ret z
        ld (cmd_p+8),a
        xor a
        ld (cmd_p),a
        ld (cmd_p+4),a
        ld a,090h
        jp e7_go
e7_on:                          ; the set-up done: the V9958's page shown and its base as the V9938's (the view at
        ld a,(is9958)           ; d_base + x0), both records none, the two pages on (vf_on)
        or a
        jr z,q7_eon1
        ld hl,(cam_x)
        ld a,h
        and 1
        ld (d_page),a
        ld l,0
        ld (d_base),hl
q7_eon1:
        xor a
        ld (b_state),a
        ld (vf_job),a
        ld (vf_dn),a
        ld (ex_job),a
        ld (e7_jf),a
        ld hl,e7_r0
        ld b,12
q7_eon2:
        ld (hl),a
        inc hl
        djnz q7_eon2
        inc a
        ld (vf_on),a
        ld (e7_set),a
        ret

; --- the other objects' rectangles (VF_DL) outside the union: HMMM the page shown -> the hidden page (msx/boss5.asm
; vf_sync's, its view lines from e7_r23, the union's page x vf_ux, vf_uw)
e7_sync:
        ld a,(vf_dn)
        or a
        ret z
        cp VF_DN+1
        jr c,q7_es0
        ld a,VF_DN
q7_es0:
        ld b,a
        ld hl,VF_DL
q7_es1:
        push bc
        ld b,(hl)
        inc hl
        ld c,(hl)
        inc hl
        ld a,(e7_r23)
        ld e,a
        ld a,(hl)
        sub e
        ld d,a
        inc hl
        ld a,(hl)
        sub e
        ld e,a
        inc hl
        push hl
        ld a,d
        cp 200
        jr c,q7_es1a
        ld a,e
        cp 200
        jr nc,q7_es2
        ld d,0
        jr q7_es1b
q7_es1a:
        ld a,e
        cp 200
        jr c,q7_es1b
        ld e,199
q7_es1b:
        ld a,e
        cp d
        jr nc,q7_es1c
        push bc
        push de
        ld e,199
        call q7_es_rect
        pop de
        pop bc
        ld d,0
q7_es1c:
        call q7_es_rect
q7_es2:
        pop hl
        pop bc
        djnz q7_es1
        ret
q7_es_rect:                        ; B, C, D, E (view lines): its parts above, below, left and right of the union
        ld a,(e7_r23)
        neg
        add a,E7_TOP
        ld h,a
        add a,E7_LINES
        ld l,a
        ld a,d
        cp h
        jr nc,q7_esr1
        push de
        ld a,h
        dec a
        cp e
        jr nc,q7_esr0
        ld e,a
q7_esr0:
        call q7_es_part
        pop de
q7_esr1:
        ld a,e
        cp l
        jr c,q7_esr2
        push de
        ld a,d
        cp l
        jr nc,q7_esr1a
        ld d,l
q7_esr1a:
        call q7_es_part
        pop de
q7_esr2:
        ld a,d
        cp h
        jr nc,q7_esr3
        ld d,h
q7_esr3:
        ld a,l
        dec a
        cp e
        jr nc,q7_esr4
        ld e,a
q7_esr4:
        ld a,e
        cp d
        ret c
        ld a,(vf_ux)
        ld h,a
        ld a,b
        cp h
        jr nc,q7_esr5
        push bc
        ld a,h
        dec a
        cp c
        jr nc,q7_esr4a
        ld c,a
q7_esr4a:
        call q7_es_part
        pop bc
q7_esr5:
        ld a,(vf_uw)
        add a,h
        ret c
        ld h,a
        ld a,c
        cp h
        ret c
        ld a,b
        cp h
        jr nc,q7_es_part
        ld b,h
q7_es_part:                        ; B, C, D, E (view lines): HMMM the page shown -> the hidden page; BC, DE, HL kept
        ld a,c
        cp b
        ret c
        ld a,e
        cp d
        ret c
        push bc
        push de
        push hl
        ld a,b
        ld (cmd_p),a
        ld (cmd_p+4),a
        ld a,(e7_r23)
        add a,d
        ld (cmd_p+2),a
        ld (cmd_p+6),a
        ld a,(d_page)
        ld (cmd_p+3),a
        xor 1
        ld (cmd_p+7),a
        ld a,c
        sub b
        inc a
        ld (cmd_p+8),a
        ld a,e
        sub d
        inc a
        ld (cmd_p+10),a
        call vdp_wait
        ld a,0D0h
        call e7_go
        pop hl
        pop de
        pop bc
        ret
e7_dfix:                        ; item D's boxes in the union repaired (msx/boss5.asm b5_dfix's: last_cmd an HMMM of the
        ld a,(pv_due)           ; union, the hidden page onto itself, never issued)
        rla
        ret nc
        ld a,(vf_ux)
        ld (last_cmd),a
        ld (last_cmd+4),a
        ld a,E7_TOP
        ld (last_cmd+2),a
        ld (last_cmd+6),a
        ld a,(d_page)
        xor 1
        ld (last_cmd+3),a
        ld (last_cmd+7),a
        ld a,(vf_uw)
        ld (last_cmd+8),a
        ld a,E7_LINES
        ld (last_cmd+10),a
        xor a
        ld (last_cmd+1),a
        ld (last_cmd+5),a
        ld (last_cmd+9),a
        ld (last_cmd+11),a
        ld (last_cmd+12),a
        ld (last_cmd+13),a
        ld a,0D0h
        ld (last_cmd+14),a
        ld hl,(last_cmd+6)
        ld (pv_dy0),hl
        ld hl,pv_due
        set 5,(hl)
        ld a,(sh_8)
        push af
        ld hl,pv_fix4
        call f4_keep
        pop af
        call map8
        ld hl,pv_due
        res 5,(hl)
        jp vdp_wait

e7_cg:                          ; by cell (bodies 1-8, guns 1-3): w, h, dx facing right, dx facing left, dy (from the
        db 84,89,-32,-49,-88    ; place: the feet, or the gun's place; tools/msxed25.py's e25_tab)
        db 74,91,-35,-36,-90
        db 68,94,-39,-27,-93
        db 66,94,-32,-31,-93
        db 84,89,-32,-49,-88
        db 74,91,-35,-36,-90
        db 68,94,-39,-27,-93
        db 66,94,-32,-31,-93
        db 38,21,-22,-13,-11
        db 32,31,-23,-7,-11
        db 26,41,-23,-1,-11
e7_off:                         ; by cell: its bytes' offset in ED7 (e25_off)
        dw 0,3738,7105,10301,13403,17141,20508,23704,26806,27205,27701
e7_slx: db 0,42,84              ; the body slots' x in bytes
e7_gyl: dw 512,533,564          ; the guns' lines (at x E7_GUN_X)
