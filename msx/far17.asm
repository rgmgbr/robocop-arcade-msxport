; msx/far17.asm: the seventeenth far bank (FAR17_BANK: tools/mkrom.py's seventeenth --far; map 3's own, F8b,
; 2026-11-22), mapped at A000h while its code runs. Its jump table first, in msx/equ.inc's order (mkrom checks it).
; Its callers, through msx/isr.asm fx_far: msx/pvload_far.asm x_w2pv19 (FAR19) at the map's start, the screen off and
; the VDP idle; msx/far6.asm x_ty_queue (the type bank) at a slab's record; msx/drumvdp.asm bk_tick_d (FAR5) each tick
; of map 3; msx/liftvdp.asm lv_step (FAR5) at each step of the slabs' job. Nothing here maps A000h itself; the fixed
; routines that leave another bank there are called through msx/isr.asm fx_keep. The code ends below B800h (the
; MSX Pico+ rule).
;
; --- Map 3's falling slabs, three at a time (type $12, obj_12 $1D744; docs/dossiers/F8_map3.md 4.3). The arcade
; spawns each of map 3's ten records (four groups: 703, 719, 735 at y 744; 407, 439 at 527; 951, 967 at 511; 1191,
; 1223, 1238 at 376, the members of a group under one trigger) as an object of its own, so a group's slabs roll at
; once, 15-32 px apart on the same lines. The street's one slot would drop or delay two of three, and three in sprites
; would be 9 a line beside his 5, so here:
; - Their logic is map 4's (msx/far10.asm x_o12 through the type bank's record tr_12s, queue 3: no queue), each in a
;   block of its own (the field slots' blocks, free in map 3, which has no gunman up high: fo_blk + 1 + 41 k, en_type
;   to en_land; its en_on in SB_ON, so that the field slots' loop never sees one), run each tick through the fixed
;   code's en_step as the slot H runs (msx/ramx.asm h_step: cur_slot 7, the working block saved and put back), after
;   en_update (from bk_tick_d: ED-209's phase 0 of the tick; cur_slot 4 + k, its own bit in sh_hit). His punch's reach (en_close) goes into gr_close, which
;   the next tick's en_update reads (one tick late).
; - Their pictures (tools/msxslab.py's slabpic.inc: 50 x 14, both facings) are drawn into the play field by the VDP,
;   behind RoboCop's sprites (the arcade's list 4 is in front: a written difference), with no cache of the page: a
;   job composes a band of whole cells from the map's tiles (HMMM from the tile cache, msx/tiles.asm tc_get, as
;   msx/pressvdp.asm does), puts every slab meeting it over them (LMMM TIMP: the slabs it moves at their new places,
;   the others where they are drawn), then copies the band onto the V9938's page being built (none while its build is
;   parked before those lines: bp_skip's test) and onto the page shown (vm_copy). Nothing drawn before is trusted, so
;   overlapping slabs and the stair flights in the tiles come out right. VRAM (page 3, the field caches' lines, free
;   in map 3): the pictures at x 0-49 of 864-877 (facing 0) and 878-891 (facing 1), the scratch at x 64-191 of
;   864-911 (8 cells by 48 lines).
; - The other VDP objects: their jobs wait while their union meets the slabs' region (LVD + 0-4: the fixed code's
;   df_meet reads it while LV_ANY is 1; map 3 has no lift), and a slabs' job never starts where their pictures lie
;   (msx/liftvdp.asm lv_obst on the job's box, LVD + 13-17). Its job is ed_job SB_JOB (msx/equ.inc), one command a
;   feeder call; it starts only when the scroll's work allows (bksc_h, as a mover's).
; RAM (map 3: the lifts' slots, LF_RAM + 0-97; no lift, press or magnet there): SBR below.
        include "main_labels.inc"
        org FAR_AT
j_sb_load17: jp x_sb_load       ; (x_w2pv19, every map's start) map 3: the slabs' pictures into page 3, none drawn
j_sb_new17:  jp x_sb_new        ; (msx/far6.asm x_ty_queue: queue 3) a slab's record into a free block
j_sb_tick17: jp x_sb_tick       ; (bk_tick_d, map 3) the slabs' ticks, then their job, if any
j_sb_step17: jp x_sb_step       ; (lv_step, ed_job SB_JOB) the job's next command

        include "slabpic.inc"
        include "gren_ram.inc"  ; (gn_copy's state: the copies' gc_*)

ed_job:    equ ED_PH+6          ; (msx/far5.asm's: the one VDP job)
SB_N:      equ 3                ; slabs at once (the arcade's groups: three at most)
SBR:       equ LF_RAM
SB_ON:     equ SBR              ; 3: each block's en_on (0: free)
SB_D:      equ SBR+3            ; 3 x 5, drawn: the picture's map x (word, FFFFh none), its top's map line (word), facing
SB_W:      equ SBR+18           ; 3 x 5, wanted this tick (the same)
SBJ:       equ SBR+33           ; the job:
SBJ_C0:    equ SBJ              ;   the band's first cell column,
SBJ_NC:    equ SBJ+1            ;   its cells across (1-8),
SBJ_Y0:    equ SBJ+2            ;   its first map line (word; the page line its low byte),
SBJ_NL:    equ SBJ+4            ;   its lines (1-48),
SBJ_ST:    equ SBJ+5            ;   the step: 0 the tiles, 1 the slabs, 2 the page being built, 3 the page shown, 4 the end,
SBJ_I:     equ SBJ+6            ;   the tiles' line in the band / the slab,
SBJ_J:     equ SBJ+7            ;   the tiles' column in the band,
SBJ_M:     equ SBJ+8            ;   the slabs it moves (bit k; bit 4 + k: k's picture taken off only),
SBJ_X0:    equ SBJ+9            ;   the copy's map x (word, even),
SBJ_W:     equ SBJ+11           ;   its width (even),
SBJ_PH:    equ SBJ+12           ;   a copy's first call done (1)
SBU:       equ SBJ+13           ; 8: a union being made: x0, x1, y0, y1 (words; x1, y1 past the last)
SB_SAV:    equ SBR+56           ; SL_LEN: the working block while the slabs run (to LF_RAM + 96)
        if SB_SAV+SL_LEN-LVD > 0
        error "msx/far17.asm: the slabs' RAM meets LVD"
        endif
SB_PY:     equ 864              ; the pictures: page 3, x 0-49 of 864-877 and 878-891
SB_SX:     equ 64               ; the scratch: x 64-191 of 864-911
SB_SY:     equ 864
SB_SC:     equ 8                ; its cells across
SB_SL:     equ 48               ; its lines
        if SBP_W-50 | SBP_H-14 | SBP_L+24 | SBP_T+13
        error "msx/far17.asm: slabpic.inc's picture is not the 50 x 14 from (x - 24, y - 13) the code is made for"
        endif
        if (SB_PY+2*SBP_H-1)/128 - SB_PY/128
        error "msx/far17.asm: the slabs' pictures cross a 16 KB block"
        endif
OFS_X:     equ en_x-en_type     ; a block's fields (en_type first)
OFS_Y:     equ en_y-en_type
OFS_F:     equ en_face-en_type
OFS_DEAD:  equ en_dead-en_type
OFS_HID:   equ en_hid-en_type

; --- the map's start (the screen off, the VDP idle): map 3's pictures into page 3, no slab, none drawn
x_sb_load:
        ld a,(st_map)
        cp 3
        ret nz
        ld hl,SBR
        ld b,SB_SAV-SBR
sbl0:
        ld (hl),0
        inc hl
        djnz sbl0
        call sb_dnone
        ld hl,sb_pic0           ; (sb_pic1 follows: 2 x 14 rows of 25 bytes, 128 bytes apart in VRAM)
        ld de,SB_PY*128-SB_PY*128/16384*16384
        ld b,2*SBP_H
sbl1:
        push bc
        ex de,hl
        ld a,SB_PY*128/16384
        call vram_ati
        ex de,hl
        ld bc,(SBP_W/2)*256+VDP_DATA
        otir
        push hl
        ld hl,128
        add hl,de
        ex de,hl
        pop hl
        pop bc
        djnz sbl1
        ret
sb_dnone:                       ; none drawn, none wanted
        ld hl,SB_D
        ld b,2*SB_N
sbd1:
        ld (hl),0FFh
        inc hl
        ld (hl),0FFh
        inc hl
        inc hl
        inc hl
        inc hl
        djnz sbd1
        ret

sb_blk:                         ; A = a slab: HL -> its block (en_type's place); DE spent
        ld hl,fo_blk+1
        ld de,SL_LEN
        or a
        ret z
sbb1:
        add hl,de
        dec a
        jr nz,sbb1
        ret
sb_on:                          ; A = a slab: HL -> its SB_ON byte
        ld hl,SB_ON
        add a,l
        ld l,a
        ret nc
        inc h
        ret

; --- a slab's record (the spawner, sp_idx its index + 1, the working block free): spawned into a free block (none
; free: passed over, as the arcade's object list never is short of slots: I)
x_sb_new:
        push ix
        push iy
        ld c,0
sbn1:
        ld a,c
        call sb_on
        ld a,(hl)
        or a
        jr z,sbn2
        inc c
        ld a,c
        cp SB_N
        jr c,sbn1
        jr sbn_out
sbn2:
        push bc
        ld a,(sp_idx)
        dec a
        ld hl,en_spawn
        call fx_keep
        pop bc
        ld a,c
        call sb_blk
        ex de,hl
        ld hl,en_type
        ld bc,SL_LEN-1
        ldir
        ld a,(en_on)
        ld b,a
        ld a,c
        call sb_on
        ld (hl),b
        xor a                   ; (the working block free again)
        ld (en_on),a
sbn_out:
        pop iy
        pop ix
        ret

; --- each tick (bk_tick_d, map 3): each slab's tick in the working block (msx/ramx.asm h_step's way), its wanted
; picture, then a job when one moved and the VDP's job is free
x_sb_tick:
        push ix
        push iy
        ld a,(SB_ON)
        ld hl,SB_ON+1
        or (hl)
        inc hl
        or (hl)
        jp z,sbt_w
        ld hl,en_on
        ld de,SB_SAV
        ld bc,SL_LEN
        ldir
        ld a,(cur_slot)
        push af
        xor a
sbt1:
        push af
        call sb_on
        ld a,(hl)
        or a
        jr z,sbt3
        ld (en_on),a
        pop af
        push af
        call sb_blk
        ld de,en_type
        ld bc,SL_LEN-1
        ldir
        pop af                  ; (cur_slot 4 + k: the field slots' numbers, free in map 3, so that each slab has its
        push af                 ; own bit in sh_hit, a shot's slots already hit; the hostage's is 7)
        add a,4
        ld (cur_slot),a
        ld a,(en_flash)         ; a hit's flash ticks
        or a
        jr z,sbt2
        dec a
        ld (en_flash),a
sbt2:
        xor a
        ld (en_close),a
        call en_wait            ; (while he draws his gun: none runs, as task_19)
        jr nz,sbt2a
        xor a
        ld (en_hid),a
        ld hl,en_step
        call fx_keep
sbt2a:
        ld a,(en_close)         ; (his punch's reach: the next tick's close_any)
        ld hl,gr_close
        or (hl)
        ld (hl),a
        pop af
        push af
        call sb_blk
        ex de,hl
        ld hl,en_type
        ld bc,SL_LEN-1
        ldir
        pop af
        push af
        call sb_on
        ld a,(en_on)
        ld (hl),a
sbt3:
        pop af
        inc a
        cp SB_N
        jr c,sbt1
        pop af
        ld (cur_slot),a
        ld hl,SB_SAV
        ld de,en_on
        ld bc,SL_LEN
        ldir
sbt_w:                          ; each slab's wanted picture: live, not dying, not hidden
        xor a
sbw1:
        push af
        ld e,a
        add a,a
        add a,a
        add a,e
        ld e,a
        ld d,0
        ld iy,SB_W
        add iy,de               ; IY -> its wanted entry
        ld a,(ed_job)           ; (F8b2) a slab the job under way moves keeps the job's wanted picture until the job's
        cp SB_JOB               ; end (sb_done makes it the one drawn): taken anew each tick, it recorded as drawn a
        jr nz,sbw1a             ; place the job never drew, and the next job left the picture drawn behind (the walks'
        pop af                  ; trails)
        push af
        call sb_bit
        ld hl,SBJ_M
        and (hl)
        jr nz,sbw2
sbw1a:
        ld (iy+0),0FFh
        ld (iy+1),0FFh
        pop af
        push af
        call sb_on
        ld a,(hl)
        or a
        jr z,sbw2
        pop af
        push af
        call sb_blk
        push hl
        pop ix                  ; IX -> its block
        ld a,(ix+OFS_DEAD)
        or (ix+OFS_HID)
        jr nz,sbw2
        ld l,(ix+OFS_X)
        ld h,(ix+OFS_X+1)
        ld de,SBP_L-256
        add hl,de
        ld (iy+0),l
        ld (iy+1),h
        ld l,(ix+OFS_Y)
        ld h,(ix+OFS_Y+1)
        ld de,SBP_T-256
        add hl,de
        ld (iy+2),l
        ld (iy+3),h
        ld a,(ix+OFS_F)
        and 1
        ld (iy+4),a
sbw2:
        pop af
        inc a
        cp SB_N
        jr c,sbw1
        ld a,(ed_job)
        or a
        call z,sb_job
        call sb_region
        pop iy
        pop ix
        ret

; --- the job's choice: the slabs whose wanted picture differs from the one drawn, the first one's old and new
; rectangles, then the others' while the union fits the scratch (8 cells, 48 lines; the first alone too big: its
; picture taken off this time, then drawn by the next job); cut to the map rows the ring holds and to the columns the
; page holds; none where another VDP picture lies (lv_obst) or while the scroll's work comes first (bksc_h)
SBV:       equ SB_SAV           ; (8: the union before a slab's, SB_SAV free outside the slabs' ticks)
sb_job:
        ld hl,0FFFFh
        ld (SBU),hl
        xor a
        ld (SBJ_M),a
        ld c,a
sbj1:
        push bc
        ld a,c
        call sb_ents            ; IX -> drawn, IY -> wanted
        call sb_same
        jr z,sbj_nx
        ld hl,SBU
        ld de,SBV
        ld bc,8
        ldir
        push ix
        pop hl
        call sb_uadd
        push iy
        pop hl
        call sb_uadd
        call sb_fits
        pop bc
        push bc
        jr nc,sbj3
        ld a,c
        call sb_bit
        ld hl,SBJ_M
        or (hl)
        ld (hl),a
        jr sbj_nx
sbj3:
        ld hl,SBV
        ld de,SBU
        ld bc,8
        ldir
        ld a,(SBJ_M)
        or a
        jr nz,sbj_nx            ; (others taken: this one waits)
        pop bc
        push bc
        ld a,c
        call sb_bit
        ld b,a
        ld a,(ix+0)
        and (ix+1)
        inc a
        jr z,sbj3w
        push bc
        push ix
        pop hl
        call sb_uadd
        pop bc
        ld a,b
        rlca
        rlca
        rlca
        rlca
        ld (SBJ_M),a
        jr sbj_nx
sbj3w:
        push bc
        push iy
        pop hl
        call sb_uadd
        pop bc
        ld a,b
        ld (SBJ_M),a
sbj_nx:
        pop bc
        inc c
        ld a,c
        cp SB_N
        jr c,sbj1
        ld a,(SBJ_M)
        or a
        ret z
        ld hl,(SBU)
        ld a,h
        and l
        inc a
        jp z,sb_done            ; (nothing drawn nor wanted: their state only)
        ld a,(st_flags)         ; the rows the ring holds (the maps of one page: all)
        rrca
        jr nc,sbj5
        ld a,(dr0)
        call sb_x16
        ex de,hl
        ld hl,(SBU+4)
        call sb_max
        ld (SBU+4),hl
        ld a,(dr1)
        inc a
        call sb_x16
        ex de,hl
        ld hl,(SBU+6)
        call sb_min
        ld (SBU+6),hl
sbj5:
        ld hl,(SBU+6)
        ld de,(SBU+4)
        or a
        sbc hl,de
        jp c,sb_done            ; (none of it in those rows: their state only)
        jp z,sb_done
        ld a,l
        ld (SBJ_NL),a
        ld (SBJ_Y0),de
        ld hl,(SBU)             ; the cells: x0 / 16 to (x1 - 1) / 16
        call sb_d16
        ld (SBJ_C0),a
        ld c,a
        ld hl,(SBU+2)
        dec hl
        call sb_d16
        sub c
        inc a
        ld (SBJ_NC),a
        call sb_held            ; the copy: the cells cut to the columns the page holds
        push hl
        ld a,(SBJ_C0)
        call sb_x16
        call sb_max
        ld (SBJ_X0),hl
        ld a,(SBJ_C0)
        ld hl,SBJ_NC
        add a,(hl)
        call sb_x16
        pop de
        call sb_min
        ld de,(SBJ_X0)
        or a
        sbc hl,de
        jp c,sb_done            ; (none of it in the page: their state only)
        jp z,sb_done
        ld a,l
        ld (SBJ_W),a
        ld hl,(SBJ_X0)          ; the job's box against the other VDP pictures (msx/liftvdp.asm lv_obst)
        ld (LVD+13),hl
        ld a,(SBJ_Y0)
        ld (LVD+15),a
        ld a,(SBJ_W)
        ld (LVD+16),a
        ld a,(SBJ_NL)
        ld (LVD+17),a
        ld a,FAR5_BANK
        ld hl,lvob5
        call fx_far
        ld a,(LVD+16)
        or a
        ret z                   ; (one lies there: the next tick)
        ld a,FAR5_BANK
        ld hl,bksc5
        call fx_far
        ret nz                  ; (the scroll's work first)
        xor a
        ld (SBJ_ST),a
        ld (SBJ_I),a
        ld (SBJ_J),a
        ld (SBJ_PH),a
        ld (gn_part),a
        ld (vm_vp),a
        inc a
        ld (LV_ANY),a
        ld a,SB_JOB
        ld (ed_job),a
        ret

sb_done:                        ; the job's slabs: drawn at their wanted places (bit k), or not drawn (bit 4 + k)
        ld c,0
sbe1:
        ld a,c
        call sb_ents
        ld a,c
        call sb_bit
        ld b,a
        ld a,(SBJ_M)
        and b
        jr z,sbe2
        push bc
        push iy
        pop hl
        push ix
        pop de
        ld bc,5
        ldir
        pop bc
sbe2:
        ld a,b
        rlca
        rlca
        rlca
        rlca
        ld b,a
        ld a,(SBJ_M)
        and b
        jr z,sbe3
        ld (ix+0),0FFh
        ld (ix+1),0FFh
sbe3:
        inc c
        ld a,c
        cp SB_N
        jr c,sbe1
        ret

; --- the slabs' region for the other VDP objects (the fixed code's df_meet, LV_ANY 1): the union of the pictures
; drawn and, while the job runs, its box (width and lines at most 255: the groups lie far apart, I)
sb_region:
        ld hl,0FFFFh
        ld (SBU),hl
        ld c,0
sbr1:
        ld a,c
        call sb_ents
        push ix
        pop hl
        push bc
        call sb_uadd
        pop bc
        inc c
        ld a,c
        cp SB_N
        jr c,sbr1
        ld a,(ed_job)
        cp SB_JOB
        jr nz,sbr2
        ld hl,(SBU)             ; (the job's box: x0, x0 + width, y0, y0 + lines)
        ld de,(SBJ_X0)
        ld a,h
        and l
        inc a
        jr nz,sbr1a
        ld h,d                  ; (nothing drawn: the box alone)
        ld l,e
        ld (SBU),hl
        ld (SBU+2),hl
        ld hl,(SBJ_Y0)
        ld (SBU+4),hl
        ld (SBU+6),hl
sbr1a:
        ld hl,(SBU)
        call sb_min
        ld (SBU),hl
        ld a,(SBJ_W)
        ld l,a
        ld h,0
        add hl,de
        ex de,hl
        ld hl,(SBU+2)
        call sb_max
        ld (SBU+2),hl
        ld de,(SBJ_Y0)
        ld hl,(SBU+4)
        call sb_min
        ld (SBU+4),hl
        ld a,(SBJ_NL)
        ld l,a
        ld h,0
        add hl,de
        ex de,hl
        ld hl,(SBU+6)
        call sb_max
        ld (SBU+6),hl
sbr2:
        ld hl,(SBU)
        ld a,h
        and l
        inc a
        jr nz,sbr3
        xor a                   ; (nothing: no region)
        ld (LVD+3),a
        ld (LV_ANY),a
        ret
sbr3:
        ld (LVD),hl
        ld a,(SBU+4)
        ld (LVD+2),a
        ld de,(SBU)
        ld hl,(SBU+2)
        call sb_cap
        ld (LVD+3),a
        ld de,(SBU+4)
        ld hl,(SBU+6)
        call sb_cap
        ld (LVD+4),a
        ld a,1
        ld (LV_ANY),a
        ret
sb_cap:                         ; A = HL - DE, 255 at most
        or a
        sbc hl,de
        ld a,h
        or a
        ld a,l
        ret z
        ld a,255
        ret

sb_ents:                        ; A = a slab: IX -> its drawn entry, IY -> its wanted one (C, B kept)
        ld e,a
        add a,a
        add a,a
        add a,e
        ld e,a
        ld d,0
        ld ix,SB_D
        add ix,de
        ld iy,SB_W
        add iy,de
        ret
sb_same:                        ; IX, IY -> two entries: Z when the same picture (both none, or the 5 bytes alike)
        ld a,(ix+0)
        and (ix+1)
        ld b,a
        ld a,(iy+0)
        and (iy+1)
        and b
        inc a
        ret z
        ld b,5
        push ix
        push iy
sbs1:
        ld a,(ix+0)
        cp (iy+0)
        jr nz,sbs2
        inc ix
        inc iy
        djnz sbs1
sbs2:
        pop iy
        pop ix
        ret
sb_uadd:                        ; HL -> an entry: its rectangle (50 x 14) into the union SBU (none: nothing; IX, IY kept)
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,d
        and e
        inc a
        ret z
        ld c,(hl)
        inc hl
        ld b,(hl)               ; DE = x0, BC = y0
        ld hl,(SBU)
        ld a,h
        and l
        inc a
        jr nz,sbu1
        ld (SBU),de             ; (the union empty: this rectangle)
        ld hl,SBP_W
        add hl,de
        ld (SBU+2),hl
        ld (SBU+4),bc
        ld hl,SBP_H
        add hl,bc
        ld (SBU+6),hl
        ret
sbu1:
        call sb_min
        ld (SBU),hl
        ld hl,SBP_W
        add hl,de
        ex de,hl
        ld hl,(SBU+2)
        call sb_max
        ld (SBU+2),hl
        ld d,b
        ld e,c
        ld hl,(SBU+4)
        call sb_min
        ld (SBU+4),hl
        ld hl,SBP_H
        add hl,de
        ex de,hl
        ld hl,(SBU+6)
        call sb_max
        ld (SBU+6),hl
        ret
sb_fits:                        ; C when the union fits the scratch: (x1 - 1) / 16 - x0 / 16 < SB_SC, y1 - y0 <= SB_SL
        ld hl,(SBU)
        call sb_d16
        ld c,a
        ld hl,(SBU+2)
        dec hl
        call sb_d16
        sub c
        cp SB_SC
        ret nc
        ld hl,(SBU+6)
        ld de,(SBU+4)
        or a
        sbc hl,de
        ld de,SB_SL+1
        or a
        sbc hl,de
        ret
sb_held:                        ; DE = the first map x the page holds, HL = past its last: the V9938's page shown;
        ld a,(is9958)           ; the V9958's columns drawn within [cx - 1, cx + 17] (msx/liftvdp.asm lv_page)
        or a
        jr nz,sbh58
        ld de,(d_base)
        ld hl,256
        add hl,de
        ret
sbh58:
        ld hl,(cam_x)
        call sb_d16
        ld c,a
        or a
        jr z,sbh1
        dec a
sbh1:
        ld b,a
        ld a,(col_lo)
        cp b
        jr nc,sbh2
        ld a,b
sbh2:
        call sb_x16
        push hl
        ld a,c
        add a,17
        ld b,a
        ld a,(col_hi)
        cp b
        jr c,sbh3
        ld a,b
sbh3:
        inc a
        call sb_x16
        pop de
        ret
sb_bit:                         ; A = a slab: A = 1 << it (B spent)
        ld b,a
        inc b
        ld a,80h
sbt_b:
        rlca
        djnz sbt_b
        ret
sb_x16:                         ; HL = A x 16
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ret
sb_d16:                         ; A = HL / 16 (HL < 4096)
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
sb_max:                         ; HL = max(HL, DE), signed (DE kept)
        push hl
        or a
        sbc hl,de
        pop hl
        ret p
        ld h,d
        ld l,e
        ret
sb_min:                         ; HL = min(HL, DE), signed (DE kept)
        push hl
        or a
        sbc hl,de
        pop hl
        ret m
        ld h,d
        ld l,e
        ret

; --- the job (lv_step, ed_job SB_JOB; the VDP idle): a command a call; a step that issues none goes on at once
x_sb_step:
        push ix
        push iy
        call sbs_one
        pop iy
        pop ix
        ret
sbs_one:
        ld a,(SBJ_ST)
        or a
        jr z,sbs_tile
        dec a
        jp z,sbs_slab
        dec a
        jp z,sbs_cp1
        dec a
        jp z,sbs_cp0
        call sb_done            ; 4: the end (its last copy done): (F8b2) the pictures' state first, then the job's end, so
        xor a                   ; that no VBL between them sees the new pictures with no job and the old state (the
        ld (ed_job),a           ; HB-F1XDJ's walk, tick 224: the slab 3 px off its drawn place in RAM)
        ld a,FAR5_BANK
        ld hl,bpout5
        call fx_far
        jp sb_region
sbs_next:
        ld hl,SBJ_ST
        inc (hl)
        xor a
        ld (SBJ_I),a
        ld (SBJ_J),a
        ld (SBJ_PH),a
        jr sbs_one

sbs_tile:                       ; 0: the band's cells from the tile cache, a cell's lines in the band a command
        ld a,(SBJ_I)
        ld hl,SBJ_NL
        cp (hl)
        jr nc,sbs_next
        ld e,a
        ld d,0
        ld hl,(SBJ_Y0)
        add hl,de               ; HL = the line's map line
        ld a,l
        and 15
        ld (SBJ+21),a           ; (its first line in the tile)
        ld b,a
        ld a,16
        sub b
        ld b,a
        ld a,(SBJ_NL)
        sub e
        cp b
        jr c,sbt_n
        ld a,b
sbt_n:
        ld (SBJ+22),a           ; (its lines)
        call sb_d16             ; A = the map row
        push af
        ld a,(SBJ_J)
        ld hl,SBJ_C0
        add a,(hl)
        add a,a
        ld c,a
        ld b,0
        pop af
        call map_word           ; DE = the cell's word
        ld a,d
        and 1
        ld d,a
        call tc_get             ; A = its slot
        ld c,a
        and 15                  ; SX = 16 (slot mod 16)
        rlca
        rlca
        rlca
        rlca
        ld (cmd_p),a
        ld a,c                  ; SY = 512 + 16 (slot / 16) + the first line
        and 0F0h
        ld hl,SBJ+21
        add a,(hl)
        ld (cmd_p+2),a
        ld a,2
        ld (cmd_p+3),a
        ld a,(SBJ_J)            ; DX = the scratch's x for the column, DY its line
        rlca
        rlca
        rlca
        rlca
        add a,SB_SX
        ld (cmd_p+4),a
        ld a,(SBJ_I)
        add a,SB_SY&255
        ld (cmd_p+6),a
        ld a,SB_SY/256
        ld (cmd_p+7),a
        ld a,16
        ld (cmd_p+8),a
        ld a,(SBJ+22)
        ld (cmd_p+10),a
        ld a,(SBJ_J)            ; (the next column; past the last, the next lines)
        inc a
        ld hl,SBJ_NC
        cp (hl)
        jr c,sbt_j
        ld a,(SBJ_I)
        ld hl,SBJ+22
        add a,(hl)
        ld (SBJ_I),a
        xor a
sbt_j:
        ld (SBJ_J),a
        ld a,0D0h               ; (HMMM)
        jp sb_go

sbs_slab:                       ; 1: each slab meeting the band over the tiles (LMMM TIMP): those the job moves at their
        ld a,(SBJ_I)            ; wanted places, the others where they are drawn
        cp SB_N
        jp nc,sbs_next
        inc a
        ld (SBJ_I),a
        dec a
        ld c,a
        call sb_ents
        ld a,c
        call sb_bit
        ld b,a
        ld hl,SBJ_M
        and (hl)
        jr z,sbl_d
        push iy
        pop ix
sbl_d:
        ld a,b
        rlca
        rlca
        rlca
        rlca
        and (hl)
        jr nz,sbs_slab          ; (its picture taken off: not drawn)
        ld e,(ix+0)
        ld d,(ix+1)
        ld a,d
        and e
        inc a
        jr z,sbs_slab
        ld a,(SBJ_C0)           ; x: [max(px, bx0), min(px + 50, bx1))
        call sb_x16
        ld (SBU),hl             ; (bx0)
        call sb_max
        ld (SBU+2),hl           ; (cx0)
        ld hl,SBP_W
        add hl,de
        ex de,hl
        ld a,(SBJ_C0)
        ld hl,SBJ_NC
        add a,(hl)
        call sb_x16
        call sb_min
        ld de,(SBU+2)
        or a
        sbc hl,de
        jr c,sbs_slab
        jr z,sbs_slab
        ld a,l
        ld (cmd_p+8),a          ; NX
        ld hl,(SBU+2)
        ld e,(ix+0)
        ld d,(ix+1)
        or a
        sbc hl,de
        ld a,l
        ld (cmd_p),a            ; SX = cx0 - px
        ld hl,(SBU+2)
        ld de,(SBU)
        or a
        sbc hl,de
        ld a,l
        add a,SB_SX
        ld (cmd_p+4),a          ; DX = the scratch's x + cx0 - bx0
        ld e,(ix+2)             ; y: [max(py, by0), min(py + 14, by1))
        ld d,(ix+3)
        ld hl,(SBJ_Y0)
        call sb_max
        ld (SBU+4),hl           ; (cy0)
        ld hl,SBP_H
        add hl,de
        ex de,hl
        ld a,(SBJ_NL)
        ld l,a
        ld h,0
        ld bc,(SBJ_Y0)
        add hl,bc
        call sb_min
        ld de,(SBU+4)
        or a
        sbc hl,de
        jp c,sbs_slab
        jp z,sbs_slab
        ld a,l
        ld (cmd_p+10),a         ; NY
        ld hl,(SBU+4)
        ld e,(ix+2)
        ld d,(ix+3)
        or a
        sbc hl,de
        ld a,l                  ; (cy0 - py)
        bit 0,(ix+4)
        jr z,sbl_f
        add a,SBP_H
sbl_f:
        add a,SB_PY&255
        ld (cmd_p+2),a          ; SY = the facing's picture's line
        ld a,SB_PY/256
        ld (cmd_p+3),a
        ld hl,(SBU+4)
        ld de,(SBJ_Y0)
        or a
        sbc hl,de
        ld a,l
        add a,SB_SY&255
        ld (cmd_p+6),a          ; DY = the scratch's line
        ld a,SB_SY/256
        ld (cmd_p+7),a
        ld a,098h               ; (LMMM, TIMP)
        jp sb_go

sbs_cp1:                        ; 2: the band onto the V9938's page being built (none while its build is parked before
        ld a,(SBJ_PH)           ; the band's lines: bp_skip's test; its bands to come copy them from the page shown)
        or a
        jr nz,sbc1x
        inc a
        ld (SBJ_PH),a
        ld a,(bp_pk)
        or a
        jr z,sbc1g
        ld a,(SBJ_Y0)
        ld e,a
        ld hl,SBJ_NL
        add a,(hl)
        jr nc,sbc1k
        jr nz,sbc1g
sbc1k:
        ld a,(bp_sv+6)
        ld hl,bp_sv+10
        add a,(hl)
        ld b,a
        ld a,e
        cp b
        jp nc,sbs_next
sbc1g:
        ld c,1
        call sb_gc
sbc1x:
        call sb_vmcp            ; (NC: a part issued, more to come; C: its last part issued: the next step at the
        ret nc                  ; next call, the VDP idle again)
        jr sbs_adv
sbs_cp0:                        ; 3: onto the page shown
        ld a,(SBJ_PH)
        or a
        jr nz,sbc0x
        inc a
        ld (SBJ_PH),a
        ld c,0
        call sb_gc
sbc0x:
        call sb_vmcp
        ret nc
sbs_adv:
        ld hl,SBJ_ST
        inc (hl)
        xor a
        ld (SBJ_PH),a
        ret
sb_vmcp:
        ld a,FAR5_BANK
        ld hl,vmcp5
        jp fx_far
sb_gc:                          ; C = the page (0 shown, 1 being built): gc_* for the band's copy
        xor a
        ld (gc_dir),a
        ld (gn_part),a
        ld (vm_vp),a
        ld a,c
        ld (gc_pg),a
        ld hl,(SBJ_X0)
        ld (gc_x),hl
        ld a,(SBJ_Y0)
        ld (gc_y),a
        ld a,(SBJ_W)
        ld (gc_w),a
        ld a,(SBJ_NL)
        ld (gc_h),a
        ld a,(SBJ_C0)
        call sb_x16
        ex de,hl
        ld hl,(SBJ_X0)
        or a
        sbc hl,de
        ld a,l
        add a,SB_SX
        ld (gc_ox),a
        ld hl,SB_SY
        ld (gc_oy),hl
        ret
sb_go:                          ; A = the command: cmd_p's other bytes, then issued
        ld (cmd_p+14),a
        xor a
        ld (cmd_p+1),a
        ld (cmd_p+5),a
        ld (cmd_p+9),a
        ld (cmd_p+11),a
        ld (cmd_p+12),a
        ld (cmd_p+13),a
        ld hl,cmd_p
        jp vdp_cmd_go
x_end17:
        if x_end17-0B800h > 0
        error "msx/far17.asm: the code reaches B800h (the MSX Pico+ rule)"
        endif
