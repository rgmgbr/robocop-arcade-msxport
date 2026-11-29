; msx/drumvdp.asm (included by msx/far5.asm, run from FAR5 at A000h): the flying drum (SO-05, F5's b4h) drawn into
; the play field by the VDP, as the grenade is (msx/gren.asm), with no sprite. Its logic is msx/solids.asm's (df_start,
; df_fly, df_want: maps 2-7); here, each tick after the mover's (bk_tick_d, from et_w0), its job when the box wanted
; (df_want's, at the job's start copied into the job's box) differs from the one drawn:
; - VRAM (docs/F5_DESIGN.md 6.8a): its picture (tools/msxdrum.py, the blob DF27: the facing it flies with, $F's
;   columns mirrored) at x 0-31 of page 2's lines 672-718 and its cache at x 0-31 of 719-765, the tile cache's rows
;   10-15, columns 0-1 (12 slots); its scratch the street actor's (x 144-255 of 672-767, BK_SX: 112 x 96; one job at
;   a time, ed_job), its 42 slots held by the drum too while no street actor holds them. The picture is loaded when
;   it flies off (16 bytes a row through OTIR, the VDP idle), the slots held from then to its picture's end.
; - The job (ed_job 64-70, a command a call from x_bk_feed, the VDP idle; inside a V9938 page build as a mover's:
;   bk_scroll, bp_skip, bp_out, F5_DESIGN 6.5): the page shown under the union of the box drawn and the job's box
;   into the scratch (HMMM, even sides); the box drawn's background from the cache over it (LMMM: the boxes are
;   pixel-exact, the arcade's x - 15 is odd as often as not); the job's box's background into the cache; the picture
;   (LMMM TIMP: no entry 0); the scratch onto the V9938's page being built (its copy made), then onto the page shown
;   (vm_copy: the V9958's ring in two copies across its page edge, the vertical maps' seam). A union over the
;   scratch (a job lagging the drum by 6 ticks): the picture drawn is taken off first, the new one drawn afresh.
; - Under every other VDP object (6.8a): while the job's box would meet the mover's picture drawn, a grenade's or
;   the crates' explosion's, it is not drawn (taken off; shown again past them), and their jobs wait while its
;   picture or its job lies over their union (the fixed code's df_meet: msx/gren.asm gj_go, msx/boom.asm bm_tick,
;   bkt_job; msx/m1far.asm fo_gmeet for a play-field object): no cache ever holds another object's pixels. Item D's
;   projectiles go over it by vdp_cmd_go's repair, as over a grenade. A crate's cell under its box or its union
;   waits (msx/solids.asm sd_meet). Its first picture waits for its own cells' redraw (they would come back).
; (tools/msxdrum.py's drum.inc, DF_R0, DF_ROWS and its facings' columns, comes with the blob DF27: tools/mkrom.py
; includes a blob's own .inc)
        if DF_ROWS-DF_H
        error "msx/drumvdp.asm: drum.inc's rows are not msx/ram.inc's DF_H (tools/msxdrum.py)"
        endif
        if DF_R0
        error "msx/drumvdp.asm: drum.inc's first row is not the box's (msx/solids.asm df_want draws from y - 23)"
        endif
DF_PY:     equ 672             ; its picture's first line (page 2)
DF_CY:     equ 719             ; its cache's
DF_SX:     equ BK_SX           ; the scratch: the street actor's
DF_SY:     equ BK_SY
DF_SW:     equ 112
DF_SH:     equ 96
DFR:       equ PAL_RAM+SDR_DF  ; its logic and the job's box (msx/ram.inc DFL_*)
DFD:       equ H_BLK+SDO_DF    ; the box drawn: x (word, FFFFh none), line, width, column (bit 7: $F); the union:
                               ; x (word), line, width, lines

bk_tick_d:                      ; (j_bk_tick5: et_w0's bk_tick_w) the mover's tick, (F7b) the lifts' pictures'
        call bk_tick            ; (msx/liftvdp.asm: no deeper than the drum's), then the drum's
        call lv_tick
        call pm_tick            ; (F7t3b: map 4's presses, msx/pressvdp.asm)
        call sb_tickf           ; (F8b: map 3's slabs, msx/far17.asm)
        if RBV
        call rb_tickf           ; (F10f2: map 5's dome robots, msx/far23.asm)
        endif
        call df_tick            ; (MAG8) the drum's job before the magnets' want: a moving magnet wants a job every
        jp mg_late5             ; tick, and taken first it left ed_job busy at df_tick every tick, so a shot drum's
                                ; picture stood at its first box for 35 ticks, its own cells waiting under it
                                ; (UX1a's course, the FS-A1GT, MAG 2); then F7t1f's magnets (msx/magvdp.asm, FAR14),
                                ; whose hold (x_mv_hold) feeds the drum's job and draws them before the picture
        if RBV
rb_tickf:                       ; (F10f2) map 5: the dome robots' ticks in their blocks (msx/far23.asm x_rb_tick)
        if M6_ON
        ld a,(st_map)
        cp 5
        jr z,$+5
        cp 6
        if M7_ON                ; (F12a) maps 6 and 7, the vertical maps (st_map >= 6)
        ret c
        else
        ret nz
        endif
        ld a,FAR23_BANK
        ld hl,rb_tick23
        else
        ld a,(st_map)
        cp 5
        ret nz
        ld a,FAR23_BANK
        ld hl,rb_tick23
        endif
        jp fx_far
        endif
sb_tickf:                       ; (F8b) map 3: the slabs' ticks and their job (msx/far17.asm)
        ld a,(st_map)
        cp 3
        ret nz
        ld a,FAR17_BANK
        ld hl,sb_tick17
        jp fx_far
df_tick:                        ; (maps 2-7) its picture, slots and job's box decided in FAR6 (msx/drum6.asm
        ld a,(st_map)           ; x_df_tick6: NZ, a job's union set), then the job, as a mover's
        cp 2
        ret c
        ld a,(ed_job)
        or a
        ret nz
        ld ix,DFR               ; its slots: held while it flies (a street actor's end frees the scratch's: held
        ld a,(ix+DFL_ON)        ; again), freed once its picture is off
        or a
        jr z,dft5_off
        call df_hold
        jr dft5_go
dft5_off:
        ld hl,(DFD)
        ld a,h
        and l
        inc a
        jr nz,dft5_go           ; (drawn: its end)
        ld a,(ix+DFL_HOLD)
        or a
        ret z
        jp df_free
dft5_go:
        ld hl,df_tick6
        call f6_call
        ret z
        ld hl,(DFD+5)           ; (a play-field object's job over the union: it waits, msx/field.asm)
        ld a,(DFD+8)
        ld b,a
        ld a,(DFD+9)
        ld e,a
        ld a,(DFD+7)
        call fo_jmeet
        ret nz
        call bk_scroll          ; (the scroll's work first, as a mover's: F5_DESIGN 6.5; Z: the job starts,
        ret nz                  ; inside the V9938's build when bk_scroll asked for it)
        xor a
        ld (gn_part),a
        ld (vm_vp),a
        inc a
        ld (DF_ANY),a
        ld a,64
        ld (ed_job),a
        ret

df_hold:                        ; IX -> its state: its slots held (tc_ref 2, their tiles forgotten): the picture's
        ld a,(ix+DFL_HOLD)      ; and cache's (rows 10-15, columns 0-1) and the scratch's (columns 9-15), unless
        or a                    ; held already (the scratch's first slot still 2)
        jr z,dfh0
        ld a,(tc_ref+16*10+9)
        cp 2
        ret z
dfh0:
        ld (ix+DFL_HOLD),1
        ld c,2
        ld d,c
dfh_all:                        ; C = the reference value, D 0: the scratch's columns left as they are
        ld b,16*10
dfh1:
        ld e,0
dfh2:
        ld a,e
        cp 2
        jr c,dfh3
        cp 9
        jr c,dfh4
        ld a,d
        or a
        jr z,dfh4
dfh3:
        ld a,b
        add a,e
        push bc
        push de
        call bk_slot
        pop de
        pop bc
dfh4:
        inc e
        ld a,e
        cp 16
        jr c,dfh2
        ld a,b
        add a,16
        ld b,a
        jr nc,dfh1
        ret
df_free:                        ; its slots free (the scratch's kept while a street actor's home holds them), no
        ld (ix+DFL_HOLD),0      ; picture in VRAM
        ld (ix+DFL_PIC),0FFh
        ld c,0
        ld a,(bk_res)
        xor 1
        ld d,a
        jr dfh_all

; --- its job (A = ed_job - 64, from bk_step): 64 the page shown under the union into the scratch; 65 the box drawn's
; background from the cache over it; 66 the job's box's into the cache; 67 the picture; 68 onto the page being
; built; 69 onto the page shown; 70 drawn
df_step:
        cp 8                    ; (F7b: 72 on, the lifts' pictures: msx/liftvdp.asm)
        jp nc,dj_lv
        or a
        jr z,dj0
        dec a
        jr z,dj1
        dec a
        jr z,dj2
        dec a
        jr z,dj3
        dec a
        jp z,dj4
        dec a
        jp z,dj5
        jp dj6
dj0:
        ld a,1
        ld c,0
        call dj_ucopy
        call vm_copy
        ret nc
        ld a,65
        ld (ed_job),a
        ret
dj1:
        ld a,66
        ld (ed_job),a
        ld hl,(DFD)
        ld a,h
        and l
        inc a
        ret z
        ld de,(DFD+5)
        or a
        sbc hl,de
        ld a,l
        add a,DF_SX
        ld e,a                  ; DX: its place in the scratch
        ld a,(DFD+7)
        ld b,a
        ld a,(DFD+2)
        sub b
        add a,DF_SY-512
        ld d,a
        ld a,(DFD+4)
        and 03Fh
        ld l,a                  ; SX: its column in the cache
        ld h,DF_CY-512
        ld a,(DFD+3)
        ld c,a
        ld a,090h               ; (LMMM)
        jr dj_lm
dj2:
        ld a,67
        ld (ed_job),a
        ld a,(DFR+DFL_JW)
        or a
        jr nz,dj2a
        ld a,68                 ; (none wanted: no picture)
        ld (ed_job),a
        ret
dj2a:
        call dj_nofs
        ld l,e
        ld h,d
        ld a,(DFR+DFL_JS)
        ld e,a
        ld d,DF_CY-512
        ld a,(DFR+DFL_JW)
        ld c,a
        ld a,090h
        jr dj_lm
dj3:
        ld a,68
        ld (ed_job),a
        call dj_nofs
        ld a,(DFR+DFL_JS)
        ld l,a
        ld h,DF_PY-512
        ld a,(DFR+DFL_JW)
        ld c,a
        ld a,098h               ; (LMMM TIMP)
dj_lm:                          ; page 2 to page 2: L = SX, H = SY - 512, E = DX, D = DY - 512, C = NX, A = the
        ld (cmd_p+14),a         ; command; DF_H lines
        ld a,l
        ld (cmd_p),a
        ld a,h
        ld (cmd_p+2),a
        ld a,e
        ld (cmd_p+4),a
        ld a,d
        ld (cmd_p+6),a
        ld a,2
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
        ld a,DF_H
        ld (cmd_p+10),a
        ld hl,cmd_p
        jp vdp_cmd_go
dj_nofs:                        ; E = the job's box's x in the scratch, D = its line - 512
        ld hl,(DFR+DFL_JX)
        ld de,(DFD+5)
        or a
        sbc hl,de
        ld a,l
        add a,DF_SX
        ld e,a
        ld a,(DFD+7)
        ld b,a
        ld a,(DFR+DFL_JY)
        sub b
        add a,DF_SY-512
        ld d,a
        ret
dj_ucopy:                       ; gc_* for the union and the scratch: A = the direction, C = the page
        ld (gc_dir),a
        ld a,c
        ld (gc_pg),a
        ld hl,(DFD+5)
        ld (gc_x),hl
        ld a,(DFD+7)
        ld (gc_y),a
        ld a,(DFD+8)
        ld (gc_w),a
        ld a,(DFD+9)
        ld (gc_h),a
        ld a,DF_SX
        ld (gc_ox),a
        ld hl,DF_SY
        ld (gc_oy),hl
        ret
dj4:                            ; the scratch onto the page being built (none when the build is parked before
        ld a,(DFD+9)            ; the union's lines: its bands to come copy them from the page shown)
        ld c,a
        ld a,(DFD+7)
        call bp_skip
        jr c,dj4s
        xor a
        ld c,1
        call dj_ucopy
        call vm_copy
        ret nc
dj4s:
        ld a,69
        ld (ed_job),a
        ret
dj5:                            ; then onto the page shown
        xor a
        ld c,0
        call dj_ucopy
        call vm_copy
        ret nc
        ld a,70
        ld (ed_job),a
        ret
dj_lv:
        sub 8
        jp lv_step
dj6:                            ; drawn: the job's box (none: FFFFh), its end
        ld hl,DFR+DFL_JX
        ld de,DFD
        ld bc,4
        ldir
        ld a,(DFR+DFL_JF)
        rrca
        ld hl,DFR+DFL_JS
        or (hl)
        ld (DFD+4),a
        ld a,(DFR+DFL_JW)
        ld (DF_ANY),a
        or a
        jr nz,dj6a
        dec a
        ld (DFD),a
        ld (DFD+1),a
dj6a:
        xor a
        ld (ed_job),a
        jp bp_out
