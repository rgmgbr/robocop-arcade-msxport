; msx/far23.asm: the twenty-third far bank (FAR23_BANK: tools/mkrom.py's twenty-third --far; F10b, 2026-11-22), mapped
; at A000h while its code runs: map 5's fixed fighters, the wall turret $1F and the floor spike $17 (the brief's FAR23).
; - Their pictures are cells of the map (tools/levelprops.py fighter_cells): one solid of kind 5 holds them all; each
;   cell names its fighter (k2 40h + i) and its place j in the fighter's column, and takes, in the map's words, the
;   fighter's state in FF_MP (msx/ramx.asm sd_hook: s <= j the map's own tile, else its run's s - j - 1), and on the
;   pages the state in FF_SH (msx/solids.asm sdf_tile). A state wanted that differs from FF_SH takes FF_MP at once
;   and the solids' job copies the cells that change (in one picture: the burst of the animated scenery's, kind 5),
;   or, when the fighter's column lies off every page, FF_SH too (the scroll draws it from the map's words).
; - Their logic runs from msx/solids.asm x_sd_tick (after the enemies, as task_18's solids), reached through
;   msx/isr.asm fx_far; nothing here maps A000h nor plays from the sound's bank itself: the MSX Pico+ rule
;   (B800h-BFFFh) holds for code anywhere in this bank. It lies after the blobs (tools/mkrom.py).
; - pj_fire: a projectile at a speed of its own (proj_spawn $6FB2: the muzzle record's speed through proj_speed_by_dip
;   $768A, but for type 7): msx/bullets.asm eb_fire gives every type EB_SPD (22's); this rescales the record it makes.
        include "main_labels.inc"
        org FAR_AT
j_ff_init23: jp x_ff_init       ; (msx/sdinit_far.asm x_sd_init's end) the map's fighters
j_ff_tick23: jp x_ff_tick       ; (msx/solids.asm x_sd_tick) their tick and their pictures' requests
j_pj_fire23: jp x_pj_fire       ; A = the direction, C = the type, HL = x, DE = y, B = the speed (before the Difficulty)
j_ff_hook23: jp x_ff_hook       ; (F10b2: msx/scroll.asm sdh_ff, through fx_far) C = 40h + a fighter, DE -> its cell's words
j_ff_job23: jp x_ff_job         ; (F10b4: msx/solids.asm sdf_go, through fx_far) the fighters' solid's job
j_sh01_23: jp x_sh01           ; (F10c: msx/obj01.asm o1_shoot) type $01's shot
j_sh02_23: jp x_sh02           ; (F10c: msx/enemies.asm gm_shoot) the gunman's shot
j_m5q23:   jp x_m5q            ; (F10c2: msx/far10.asm x_q_turn10, M5_CAP 2) a trooper into the street slot
        if RBV
j_rb_new23: jp x_rb_new        ; (F10f2: msx/far6.asm x_ty_queue, queue 4) a dome robot's record into a free block
j_rb_tick23: jp x_rb_tick      ; (msx/drumvdp.asm bk_tick_d, map 5) the robots' ticks in their blocks
j_o1c23:   jp x_o1c            ; (msx/far6.asm tr_1c's o1c_tick) a robot's tick, in the working block
j_rb_step23: jp x_rb_step     ; (F10f4: msx/liftvdp.asm lv_step, ed_job RB_JOB) the robots' job's next command
j_rb_load23: jp x_rb_load     ; (F10f4: msx/pvload_far.asm x_w2pv19, every map's start) map 5: their pictures
j_rf_hand23: jp x_rf_hand     ; (F10f4c: msx/b5rob.inc rf_hand, the fight's set-up's last step) the slab job stopped
j_rf_load23: jp x_rf_load     ; (F10f4c: msx/b5rob.inc rf_load, a job's start) the robots' pictures into their homes
j_rf_dfix23: jp x_rf_dfix     ; (RD5c: msx/boss5.asm b5_dfix, the job's step 3) item D's boxes in every union repaired
        endif

        include "ff_tab.inc"    ; (tools/mkrom.py ff_table: by map 2-7, the fighters' records)

FR_TYPE:   equ 0                ; a record (tools/mkrom.py FF_ROM): its type ($1F, $17),
FR_VAR:    equ 1                ;   variant,
FR_X:      equ 2                ;   x, y (words: the spawn list's, trigger + offset),
FR_Y:      equ 4
FR_TX:     equ 6                ;   its trigger's x, y (words),
FR_TY:     equ 8
FR_E:      equ 10               ;   its energy by the Difficulty,
FR_COL:    equ 11               ;   its column (x - 7 - 256) / 16,
FR_ROW:    equ 12               ;   its column's top row
FR_LEN:    equ 13
FS_F:      equ 0                ; its logic (FF_S): bits 0-1 the turret's state (+$38), bit 2 spawned, bit 3 dead, bits
FS_T:      equ 1                ;   4-5 its ticks (+$3A) & 3, bit 6 this punch has hit it; the turret's +$1C, the spike's
FS_C:      equ 2                ;   step ticks (+$1C); the turret's shots to fire (+$3C), the spike's step (+$19); the
FS_FR:     equ 3                ;   picture wanted (its frame while drawn, 0 none); its energy
FS_E:      equ 4
        if FR_LEN-FF_ROM
        error "msx/far23.asm: FR_LEN is not tools/mkrom.py's FF_ROM"
        endif

x_ff_hook:                      ; (F10b2: msx/ramx.asm sd_hook, through msx/scroll.asm sdh_ff's fx_far; the fixed code
        ex de,hl                ; had no room) C = 40h + a fixed fighter, DE -> its cell's words (the map's own tile,
        ld a,c                  ; its run's first, its place j in its column; in the blob at 8000h): DE = its tile by
        and 03Fh                ; its state s in the map's words (FF_MP): s <= j the map's own, else the run's first
        add a,a                 ; + s - j - 1; NZ
        add a,FF_MP&255
        ld e,a
        ld d,FF_MP/256
        ld a,(de)
        inc hl
        inc hl
        inc hl
        inc hl
        sub (hl)
        dec hl
        dec hl
        dec hl
        dec hl
        jr z,fhk_t
        jr nc,fhk_run
        xor a
        jr fhk_t
fhk_run:
        dec a
        inc hl
        inc hl
fhk_t:
        add a,(hl)
        ld e,a
        inc hl
        ld a,(hl)
        adc a,0
        ld d,a
        or h                    ; (HL in the blob at 8000h: NZ)
        ret

x_ff_job:                       ; (F10b4: msx/solids.asm sdf_go, through fx_far, at the fighters' solid's job's start: cr_jc
        ld a,(show_pending)     ; 0, cr_js 1, the VDP idle; FAR6's 46-cell walk until F10b4) the cells that change of the
        or a                    ; fighters whose FF_MP differs from FF_SH, in one picture as FAR6's burst (F7t1c): nothing
        jr nz,ffj_wait          ; while a picture waits; a dry pass (sd_meet once a cell: none may lie under a box the VDP
        inc a                   ; drew), then each cell's copies (the page being built, then the shown one or the ring),
        call ffj_walk           ; each issued as the last ends. Z, NC: the job done (cr_jk 0), or waiting (sd_wv: feed_step's
        jr nz,ffj_wait          ; fs0 tries again at the next VBL; cr_jc and cr_js kept). FAR6's job temporaries (sd_tbc,
        ld a,2                  ; sd_thl, sd_k1s) and one word on the stack hold the walk
        call ffj_walk
        xor a
        ld (sd_rb),a
        ld a,(FF_K)
        add a,(H_BLK+SDO_SH)&255
        ld l,a
        adc a,(H_BLK+SDO_SH)/256
        sub l
        ld h,a
        ld a,(cr_jst)           ; (the solid's state on the pages, as sdd1)
        ld (hl),a
        xor a
        ld (cr_jk),a
        ret
ffj_wait:                       ; (as sdf_wait)
        xor a
        ld (sd_rb),a
        ld (sd_mst),a
        ld a,(vbl_count)
        ld (sd_wv),a
        xor a
        ret

ffj_walk:                       ; A = the pass, 1 dry (NZ: a cell meets a box drawn) or 2 the copies: each fighter whose
        ld (sd_rb),a            ; FF_MP differs from FF_SH, its places j below the larger state (at most its cells, as
        call ff_map             ; ff_meet), each whose tile differs (sdf_mine's test)
        ret z
        ld b,(hl)
        inc hl
        ld (FF_REC),hl
        ld c,0
        ld (sd_tbc),bc          ; (B the fighters left, C the index)
        ld a,(st_map)
        add a,a
        add a,(ff_ctab-4)&255
        ld l,a
        adc a,(ff_ctab-4)/256
        sub l
        ld h,a
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld (sd_thl),hl          ; (its cells' tiles: tools/mkrom.py ff_ctab)
ffw_f:
        ld a,c
        add a,a
        add a,FF_MP&255
        ld l,a
        ld h,FF_MP/256
        ld a,(hl)
        inc l
        cp (hl)
        jp z,ffw_nf
        jr nc,ffw_mx
        ld a,(hl)
ffw_mx:
        ld e,a                  ; E = the larger state
        ld hl,(FF_REC)
        ld d,1                  ; D = its cells (tools/levelprops.py FIGHTER_CELLS: $1F 1, $17 5)
        ld a,(hl)
        cp 01Fh
        jr z,ffw_n1
        ld d,5
ffw_n1:
        ld a,d
        cp e
        jr nc,ffw_pl
        ld e,a
ffw_pl:
        push de                 ; (D the cells, E the places, while its places are walked)
        xor a
        ld (sd_k1s),a           ; (j)
ffw_j:
        add a,a
        add a,a
        ld e,a
        ld d,0
        ld hl,(sd_thl)
        add hl,de               ; HL -> place j's tiles
        ld a,(sd_tbc)
        add a,a
        add a,FF_MP&255
        ld e,a
        ld d,FF_MP/256
        ld a,(de)
        call ffj_tile
        push bc
        inc e
        ld a,(de)
        call ffj_tile
        pop hl
        or a
        sbc hl,bc
        jp z,ffw_nj             ; (the same tile on the pages: not copied)
        add hl,bc
        ld (cr_tile),hl
        ld hl,(FF_REC)
        ld de,FR_COL
        add hl,de
        ld a,(hl)               ; its column: the cell's strip (sdf_mine's: map x, 16, column)
        ld (cr_strip+3),a
        ld e,a
        ld d,0
        ex de,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld (cr_strip),hl
        ex de,hl
        ld a,16
        ld (cr_strip+2),a
        inc hl
        pop de
        push de
        ld a,d
        add a,(hl)              ; its top row + its cells - 1 - j
        dec a
        ld hl,sd_k1s
        sub (hl)
        ld (cr_row),a
        ld a,(st_flags)         ; (the vertical maps: its row drawn, dr0 to dr1; else its row's job draws it)
        rrca
        jr nc,ffw_rok
        ld a,(cr_row)
        ld hl,dr0
        cp (hl)
        jp c,ffw_nj
        ld hl,dr1
        cp (hl)
        jr z,ffw_rok
        jp nc,ffw_nj
ffw_rok:
        ld a,(sd_rb)
        dec a
        jr nz,ffw_cp
        ld a,mt10&255           ; the dry pass: under a box drawn by the VDP, or a job of theirs half done (msx/far10.asm
        call f10c               ; sd_meet): the job waits
        jr nz,ffw_met
        if RBV
        call rj_cmeet           ; (F10f4) under the dome robots' pictures (msx/rbjob.inc; f10e3.md 3: the cell gap)
        jr nz,ffw_met
        endif
        ld hl,(cr_strip)        ; (F10c4b) a play-field object's job under way over the cell (msx/field.asm fo_jmeet):
        ld a,(cr_row)           ; its scratch holds the cell's old tile already, and its copies would put that back
        add a,a                 ; over the new one (m5j on the HB-F1XDJ at 55.46 s: 2 px of the old tile beside the
        add a,a                 ; new). The job waits, as the grenades' and the explosion's do (msx/field.asm's rule)
        add a,a
        add a,a
        ld b,16
        ld e,b
        call fo_jmeet
        jr nz,ffw_met
        ld a,(sd_mo)            ; (F5x: the mover's box drawn alone over it: FAR6's mover's cache is not taken here, the
        or a                    ; job waits as before F5x)
        jp z,ffw_nj
ffw_met:
        pop de
        ret
ffw_cp:
        ld a,1                  ; the copies: side 1 (the page being built), then 0 (the shown one or the ring)
ffw_sd:
        ld (cr_js),a
        ld ix,cr_strip
        ld hl,sd_fw             ; (msx/ramx.asm x_sd_fw maps FAR6 after fo_where: fx_keep maps this bank back)
        call fx_keep            ; Z: that page shows it, DE = its x there, fo_pg the page
        jr nz,ffw_ns
        ld (cr_cb+4),de         ; DX (sdf_free's command)
        ld a,(cr_row)
        add a,a
        add a,a
        add a,a
        add a,a
        ld (cr_cb+6),a          ; DY = 16 row, on its page
        ld a,(fo_pg)
        ld (cr_cb+7),a
        ld de,(cr_tile)
        call tc_get             ; A = its slot in the tile cache
        ld e,a
        and 15
        rlca
        rlca
        rlca
        rlca
        ld (cr_cb),a            ; SX = 16 (slot mod 16)
        ld a,e
        and 0F0h
        ld (cr_cb+2),a          ; SY = 512 + 16 (slot / 16)
        ld a,2
        ld (cr_cb+3),a
        ld hl,16
        ld (cr_cb+8),hl
        ld (cr_cb+10),hl
        xor a
        ld (cr_cb+1),a
        ld (cr_cb+12),a
        ld (cr_cb+13),a
        ld a,0D0h
        ld (cr_cb+14),a
        ld hl,cr_cb
        call vdp_cmd_go
ffw_w:
        call vdp_busy           ; (the next command once this one ends)
        rrca
        jr c,ffw_w
ffw_ns:
        ld a,(cr_js)
        sub 1
        jr nc,ffw_sd
        jp ff_fop               ; (F10d4) the cell into the field caches that hold it, then on
ffw_nj:
        ld hl,sd_k1s
        inc (hl)
        pop de
        ld a,e
        cp (hl)
        ld a,(hl)
        push de
        jp nz,ffw_j
        pop de
ffw_nf:
        ld hl,(FF_REC)
        ld de,FR_LEN
        add hl,de
        ld (FF_REC),hl
        ld hl,(sd_thl)
        ld de,FF_CSTEP
        add hl,de
        ld (sd_thl),hl
        ld bc,(sd_tbc)
        inc c
        dec b
        ld (sd_tbc),bc
        jp nz,ffw_f
        xor a
        ret

ffj_tile:                       ; A = a state s, HL -> place j's words (sd_k1s j): BC = its tile, s <= j the map's own,
        push hl                 ; else the run's first + s - j - 1 (x_ff_hook's rule; A spent, DE, HL kept)
        ld b,a
        ld a,(sd_k1s)
        ld c,a
        ld a,b
        sub c
        jr z,fjt_own
        jr c,fjt_own
        dec a
        inc hl
        inc hl
        add a,(hl)
        ld c,a
        inc hl
        ld a,(hl)
        adc a,0
        ld b,a
        pop hl
        ret
fjt_own:
        ld c,(hl)
        inc hl
        ld b,(hl)
        pop hl
        ret

ff_map:                         ; HL -> the map's table (count, records), Z: none (A, DE spent)
        ld a,(st_map)
        sub 2
        jr c,ffm_no
        add a,a
        ld e,a
        ld d,0
        ld hl,ff_tab
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        or h
        ret
ffm_no:
        xor a
        ret

x_ff_init:                      ; (x_sd_init's end, the solids set up) each fighter not spawned, its picture state
        if RBV
        call rb_init            ; (F10f2) map 5: the dome robots' blocks free
        endif
        call ff_map             ; the arcade's first frame (the turret's 1: drawn from its spawn, off the view's right
        ret z                   ; edge; the spike's 0: hidden), on the pages and in the map's words; the solid of
        ld b,(hl)               ; kind 5 found
        inc hl
        ld (FF_LOR),hl          ; (PACE2) x_ff_tick's first fighter: the map's first
        if M6_ON
        ld de,FF_MP             ; (M6b3) the stream: each record waiting (FF_ST 0), its picture its first frame (the
        push hl                 ; turret's 1, the spike's 0) in FF_MP and FF_SH; its logic (FS_*) set at its spawn
        ld hl,FF_ST             ; (fsw_s0) as main's here; every slot free
ffi1:
        ld (hl),0
        inc hl
        ex (sp),hl
        ld a,(hl)               ; FR_TYPE
        cp 01Fh
        ld a,1
        jr z,ffi2
        xor a
ffi2:
        ld (de),a
        inc de
        ld (de),a
        inc de
        push de
        ld de,FR_LEN
        add hl,de
        pop de
        ex (sp),hl
        djnz ffi1
        pop hl
        ld hl,FF_OWN
        ld b,FF_SLOTS
ffi6:
        ld (hl),0FFh
        inc hl
        djnz ffi6
        xor a
        ld (FF_LIVE),a
        ld (FF_PEAK),a
        ld (FF_OVF),a
        else
        ld ix,FF_S
        ld de,FF_MP
ffi1:
        push bc
        xor a
        ld (ix+FS_F),a
        ld (ix+FS_T),a
        ld (ix+FS_C),a
        ld a,(hl)               ; FR_TYPE
        cp 01Fh
        ld a,1
        jr z,ffi2
        xor a
ffi2:
        ld (ix+FS_FR),a
        ld (de),a               ; (FF_MP, then FF_SH: F10b2's interleaved pair)
        inc de
        ld (de),a
        inc de
        push de
        ld de,FR_E
        add hl,de
        ld a,(hl)
        ld (ix+FS_E),a
        ld de,FR_LEN-FR_E
        add hl,de
        ld de,FF_LEN
        add ix,de
        pop de
        pop bc
        djnz ffi1
        endif
        xor a
        ld (FF_JOB),a
        ld (FF_COOL),a
        ld (FF_LON),a           ; (PACE2) none skipped yet (x_ff_tick's head), and
        ld hl,FF_S
        ld (FF_LOX),hl
        inc a
        ld (FF_DIRTY),a         ;   ff_pic's compare due
        ld a,(cr_jk+1)          ; the solid of kind 5
        ld b,a
        ld c,0
        ld hl,PAL_RAM+SDR_OBJ+SO_KIND
        ld de,SO_LEN
ffi3:
        ld a,(hl)
        cp 5
        jr z,ffi4
        add hl,de
        inc c
        djnz ffi3
ffi4:
        ld a,c
        ld (FF_K),a
        ret

x_ff_tick:                      ; (x_sd_tick) each fighter's tick while task_19 runs the objects (en_wait: not while
        call ff_map             ; he draws his gun), then the pictures
        ret z
        ld a,(FF_COOL)
        or a
        jr z,fft0
        dec a
        ld (FF_COOL),a
fft0:
        call en_wait
        if M6_ON
        jp nz,ff_pic            ; (M6b3: the stream's walk lies between)
        else
        jr nz,ff_pic
        endif
        push hl
        call fa_tick            ; (F10c) the flames' ages (maps 5 and 7: their flamethrowers)
        pop hl
        if M6_ON
        ld b,(hl)               ; (M6b3) the stream: every record in its order, the first waiting one past the view's
        inc hl                  ; edge holding the rest (ff_right); a live one's logic in its slot
        ld de,FF_ST
fsw_1:                          ; HL -> a record, DE -> its status, B the records left
        push bc
        push de
        ld (FF_REC),hl
        ld a,(de)
        inc a
        jp z,fsw_n              ; (gone: nothing)
        dec a
        jr z,fsw_w
        call ff_slot            ; IX -> its slot
        bit 3,(ix+FS_F)
        jr z,fsw_go
        ld a,e                  ; dead: its slot freed once its picture settled, its FS_FR in FF_MP and FF_SH (a job
        sub FF_ST&255           ; of ours cannot change it then; FF_ST's and FF_MP's bytes lie in one page each)
        add a,a
        add a,FF_MP&255
        ld l,a
        ld h,FF_MP/256
        ld a,(ix+FS_FR)
        cp (hl)
        jp nz,fsw_n
        inc l
        cp (hl)
        jp nz,fsw_n
        ld a,(de)
        ld c,a
        ld a,0FFh
        ld (de),a               ; (its record gone)
        ld b,0
        ld hl,FF_OWN-1
        add hl,bc
        ld (hl),a               ; (its slot free)
        ld hl,FF_LIVE
        dec (hl)
        jr fsw_n
fsw_w:                          ; waiting: task_07's spawn (ff_spawn) in a free slot (C its number; FFh none, IX ->
        call ff_fslot           ; FF_NS: the test alone)
        ld (ix+FS_F),0
        call ff_spawn
        bit 2,(ix+FS_F)
        jr nz,fsw_sp
        call ff_right           ; its trigger past the view's edge (right; M6b3: above on the vertical maps): the
        jr nc,fsw_n             ; rest wait too (the map's records come in their triggers' order), their tests not made
        pop de
        pop bc
        jr ff_pic
fsw_sp:
        ld a,c
        inc a
        jr nz,fsw_s0
        ld hl,FF_OVF            ; (no slot free: it waits, counted)
        inc (hl)
        jr fsw_n
fsw_s0:
        pop de                  ; its status: 1 + its slot
        push de
        ld (de),a
        ld a,e
        sub FF_ST&255
        ld hl,FF_OWN
        ld b,0
        add hl,bc
        ld (hl),a               ; the slot's record
        ld hl,(FF_REC)          ; its logic as main's x_ff_init sets it: FS_F spawned (ff_spawn), FS_T and FS_C 0,
        ld (ix+FS_T),b          ; FS_FR its first frame (the turret's 1, the spike's 0: its FF_MP's), FS_E its energy
        ld (ix+FS_C),b
        ld a,(hl)
        cp 01Fh
        ld a,1
        jr z,fsw_s1
        xor a
fsw_s1:
        ld (ix+FS_FR),a
        ld de,FR_E
        add hl,de
        ld a,(hl)
        ld (ix+FS_E),a
        ld hl,FF_LIVE           ; the slots taken, their most
        inc (hl)
        ld a,(hl)
        inc hl
        cp (hl)
        jr c,fsw_go
        ld (hl),a
fsw_go:
        ld hl,(FF_REC)
        ld a,(hl)
        cp 01Fh
        jr nz,fsw_s
        call ff_turret
        jr fsw_x
fsw_s:
        call ff_spike
fsw_x:
        bit 3,(ix+FS_F)         ; (killed this tick)
        call z,ff_gone
fsw_n:
        ld hl,(FF_REC)
        ld de,FR_LEN
        add hl,de
        pop de
        inc de
        pop bc
        dec b                   ; (the walk is longer than djnz reaches)
        jp nz,fsw_1
        jr ff_pic
        else
        ld a,(FF_LON)           ; (PACE2) the leading dead fighters are skipped: dead stays dead till x_ff_init, and
        ld c,a                  ; a dead fighter's tick does nothing. FF_LON of them, FF_LOR and FF_LOX the next one's
        ld a,(hl)               ; record and logic
        sub c
        jr z,ff_pic
        ld b,a
        ld hl,(FF_LOR)
        ld ix,(FF_LOX)
fft_h:
        bit 3,(ix+FS_F)         ; (the head dead now: skipped from now on)
        jr z,fft1
        ld de,FR_LEN
        add hl,de
        ld (FF_LOR),hl
        ld de,FF_LEN
        add ix,de
        ld (FF_LOX),ix
        ld a,(FF_LON)
        inc a
        ld (FF_LON),a
        djnz fft_h
        jr ff_pic
fft1:
        push bc
        ld (FF_REC),hl
        bit 3,(ix+FS_F)         ; (dead: nothing)
        jr nz,fft_n
        bit 2,(ix+FS_F)
        jr nz,fft_go
        call ff_spawn
        bit 2,(ix+FS_F)
        jr nz,fft_go
        call ff_right           ; (F10b2) its trigger right of the view: the rest wait too (the map's records come in
        jr nc,fft_n             ; their triggers' order), their tests not made
        pop bc
        jr ff_pic
fft_go:
        ld hl,(FF_REC)
        ld a,(hl)
        cp 01Fh
        jr nz,fft_s
        call ff_turret
        jr fft_x
fft_s:
        call ff_spike
fft_x:
        bit 3,(ix+FS_F)         ; (killed this tick)
        call z,ff_gone
fft_n:
        ld hl,(FF_REC)
        ld de,FR_LEN
        add hl,de
        ld de,FF_LEN
        add ix,de
        pop bc
        djnz fft1
        endif
                                ; (falls into ff_pic)
ff_pic:                         ; the pictures: a job of ours ended (no job under way): the pages show FF_MP; then
        ld a,(cr_jk)            ; each picture wanted that differs from the pages' into FF_MP, and the solids' job
        or a                    ; asked for those whose column a page may show (msx/far10.asm xan_far's rule), else
        ret nz                  ; into FF_SH at once
        call ff_map
        ret z
        ld b,(hl)
        inc hl
        ld a,(FF_JOB)
        or a
        jr z,ffp1
        xor a
        ld (FF_JOB),a
        push hl
        push bc
        ld hl,FF_MP             ; (each FF_MP into its FF_SH)
ffp0:
        ld a,(hl)
        inc l
        ld (hl),a
        inc l
        djnz ffp0
        pop bc
        pop hl
ffp1:                           ; (F10b3) the fast path, a fighter whose picture is the pages': ~90 T (was ~225, map
        ld a,(FF_DIRTY)         ; 5's 13 fighters every tick). (PACE2) Not at all while no FS_FR was written since a
        or a                    ; compare that left none waiting (ffc_m): then every FS_FR equals its FF_SH, the job
        ret z                   ; having copied FF_MP there
        xor a
        ld (FF_DIRTY),a
        ld c,a
        push hl                 ; (the map's first record)
        ld de,FF_MP+1           ; DE -> its FF_SH (FF_MP's pairs lie in one page: msx/ram.inc)
        if M6_ON
        ld hl,FF_ST             ; (M6b3) FF_SP -> its status: a live one's picture wanted is its slot's FS_FR (HL ->
        ld (FF_SP),hl           ; it for ffp_ch); a waiting or gone one's is its FF_SH (its first frame; its last,
ffp2:                           ; settled)
        ld hl,(FF_SP)
        ld a,(hl)
        inc hl
        ld (FF_SP),hl
        dec a
        cp FF_SLOTS
        jr nc,ffp_nx
        inc a
        call ff_slot
        push ix
        pop hl
        inc hl
        inc hl
        inc hl                  ; (FS_FR)
        ld a,(de)
        cp (hl)
        jr nz,ffp_ch
ffp_nx:
        inc e
        inc e
        djnz ffp2
        pop hl
        jr ffp_rq
        if FS_FR-3
        error "msx/far23.asm: ff_pic's stream takes FS_FR 3"
        endif
        else
        ld hl,FF_S+FS_FR        ; HL -> its picture wanted
ffp2:
        ld a,(de)
        cp (hl)
        jr nz,ffp_ch
ffp_nx:
        inc e
        inc e
        ld a,FF_LEN
        add a,l
        ld l,a
        adc a,h
        sub l
        ld h,a
        djnz ffp2
        pop hl
        jr ffp_rq
        endif
ffp_ch:                         ; a picture wanted that differs from the pages': its record (by its index), then
        push bc                 ; off every page FF_MP and FF_SH take it at once, else FF_MP when none of its cells
        push de                 ; that change meets a box the VDP drew (ff_meet), and the job is asked
        push hl
        ld b,(hl)               ; B = the state wanted
        ld a,e
        sub (FF_MP+1)&255
        rrca                    ; A = its index
        ld hl,6
        add hl,sp
        ld e,(hl)
        inc hl
        ld d,(hl)
        ex de,hl                ; HL -> the first record
        ld de,FR_LEN
        inc a
ffc1:
        dec a
        jr z,ffc2
        add hl,de
        jr ffc1
ffc2:
        ld (FF_REC),hl
        ld de,FR_COL
        add hl,de
        ld e,(hl)               ; its column
        call ff_far
        pop hl
        pop de
        jr nz,ffc_off
        push de
        push hl
        push bc
        dec e                   ; (DE -> its FF_MP)
        ld hl,(FF_REC)
        call ff_meet
        pop bc
        pop hl
        pop de
        jr nz,ffc_m             ; (met: it waits, alone)
        dec e
        ld a,b
        ld (de),a               ; FF_MP: the map's words take it at once, the job copies its cells
        inc e
        pop bc
        ld c,1
        jr ffp_nx
ffc_off:
        ld a,b
        ld (de),a               ; off every page: the pages' state and the map's words take it at once
        dec e
        ld (de),a
        inc e
ffc_n:
        pop bc
        jr ffp_nx
ffc_m:
        ld a,1                  ; (PACE2) it waits: the compare again next time
        ld (FF_DIRTY),a
        jr ffc_n
ffp_rq:
        ld a,c
        or a
        ret z
        ld (FF_JOB),a           ; the solids' job for the fighters' solid (msx/solids.asm sd_show's request; its
        ld (cr_jst),a           ; state stays 1, as x_sd_init set it)
        ld (cr_js),a
        ld a,(FF_K)
        inc a
        ld (cr_jk),a
        xor a
        ld (cr_jc),a
        ret

ff_fop:                         ; (F10d4, from ffw_walk after a cell's copies, its stack as at ffw_nj) the cell (cr_strip: its
        ld a,(st_flags)         ; map x; cr_row, cr_tile) into each field object's cache whose rectangle holds part of it,
        rrca                    ; in a strip captured already (msx/field.asm: a strip's background is captured once). Else
        jp c,ffw_nj             ; the object's next picture put the cell's old state back (map 5's boss arena: a fighter's
        xor a                   ; 2 px at x 14-15 under a gunman's rectangle). Not drawn again here: a redraw would cover
ffo_k:                          ; the boss where its rectangle lies under him (lab a). The vertical maps are left as they were.
        ld (cr_cb+12),a         ; k (R#44: HMMM does not read it)
        ld e,a
        ld d,0
        ld hl,fo_cap
        add hl,de
        ld a,(hl)
        or a
        jp z,ffo_nx
        ld b,a                  ; B = its strips captured
        ld hl,fo_mx
        add hl,de
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld c,a                  ; C = its map x's low byte
        ex de,hl
        ld hl,(cr_strip)
        or a
        sbc hl,de
        ld de,16
        add hl,de               ; HL = the cell's x - its x + 16: 1 to FO_W + 15 when they meet
        ld a,h
        or a
        jp nz,ffo_nx
        ld a,l
        or a
        jp z,ffo_nx
        cp FO_W+16
        jp nc,ffo_nx
        sub 16
        ld h,a                  ; H = dx (-15 to FO_W - 1)
        ld a,c
        and 15
        add a,h                 ; (dx + its x mod 16) / 16: the strip
        rrca
        rrca
        rrca
        rrca
        and 15
        jr z,ffo_s1
ffo_s0:
        srl b
        dec a
        jr nz,ffo_s0
ffo_s1:
        bit 0,b
        jp z,ffo_nx             ; (not captured: its capture will take the pages, the cell on them)
        ld a,h
        or a
        jp m,ffo_xn
        ld l,0                  ; L = the cell's first column taken, E = its column in the rectangle, A = the width
        ld e,a
        ld a,FO_W
        sub h
        cp 16
        jr c,ffo_w
        ld a,16
        jr ffo_w
ffo_xn:
        neg
        ld l,a
        ld e,0
        ld a,16
        sub l
ffo_w:
        ld (cr_cb+8),a          ; NX
        ld a,l
        ld (cr_cb),a            ; (SX: the slot's x added below)
        ld a,(cr_cb+12)
        ld b,a
        inc b
        ld a,e
        jr ffo_d1
ffo_d0:
        add a,FO_W
ffo_d1:
        djnz ffo_d0
        ld (cr_cb+4),a          ; DX = FO_W k + its column
        ld a,(cr_cb+12)
        ld e,a
        ld d,0
        ld hl,fo_py
        add hl,de
        ld a,(cr_row)
        add a,a
        add a,a
        add a,a
        add a,a
        sub (hl)                ; the cell's page line less the rectangle's
        jr c,ffo_yn
        cp FO_H
        jp nc,ffo_nx
        ld e,a                  ; E = its line in the rectangle, D = the cell's first line taken, A = the height
        ld d,0
        ld a,FO_H
        sub e
        cp 16
        jr c,ffo_h
        ld a,16
        jr ffo_h
ffo_yn:
        cp 241
        jp c,ffo_nx
        neg
        ld d,a
        ld e,0
        ld a,16
        sub d
ffo_h:
        ld (cr_cb+10),a         ; NY
        ld hl,(fc_y)
        ld a,e
        add a,l
        ld l,a
        adc a,h
        sub l
        ld h,a
        ld (cr_cb+6),hl         ; DY = the caches' line + its line
        push de
        ld de,(cr_tile)
        call tc_get             ; A = its slot (the copies just took it)
        pop de
        ld c,a
        and 0F0h
        add a,d
        ld (cr_cb+2),a          ; SY = 512 + 16 (slot / 16) + its first line
        ld a,2
        ld (cr_cb+3),a
        ld a,c
        and 15
        rlca
        rlca
        rlca
        rlca
        ld hl,cr_cb
        add a,(hl)
        ld (hl),a               ; SX = 16 (slot mod 16) + its first column
        xor a
        ld (cr_cb+1),a
        ld (cr_cb+5),a
        ld (cr_cb+9),a
        ld (cr_cb+11),a
        ld (cr_cb+13),a
        ld a,0D0h
        ld (cr_cb+14),a
        call vdp_cmd_go
ffo_bz:
        call vdp_busy
        rrca
        jr c,ffo_bz
ffo_nx:
        ld a,(cr_cb+12)
        inc a
        cp FO_N
        jp c,ffo_k
        jp ffw_nj

ff_meet:                        ; (F10b3) HL -> a record, B = the state wanted, DE -> its FF_MP (FF_SH next): NZ when
        inc de                  ; a cell that changes (place j below the larger of the two states: the turret's one, a
        ld a,(de)               ; spike's up to 5) meets a box the VDP drew (msx/far10.asm sd_meet, through f10c: a
        cp b                    ; grenade's, the mover's, an explosion's, a projectile's), Z when none does (BC, DE,
        jr nc,fme1              ; HL spent; IX kept). The job's dry pass held every fighter's cells till such a box
        ld a,b                  ; had gone, and walked the solids' cells again each VBL meanwhile (a4/b1: a grenade
fme1:                           ; on a spike's column held the job 3.2 s on the Expert; map 5's ticks)
        ld b,a                  ; B = the places that change
        ld c,1                  ; C = its cells (tools/levelprops.py FIGHTER_CELLS: $1F 1, $17 5)
        ld a,(hl)
        cp 01Fh
        jr z,fme2
        ld c,5
fme2:
        ld a,b
        cp c
        jr c,fme3
        ld b,c
fme3:
        ld a,b
        or a
        ret z
        ld de,FR_COL
        add hl,de
        ld a,(hl)               ; its column: the cells' strip (sdf_mine's: map x, 16, column)
        ld (cr_strip+3),a
        ld e,a
        ld d,0
        ex de,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld (cr_strip),hl
        ex de,hl
        ld a,16
        ld (cr_strip+2),a
        inc hl
        ld a,(hl)               ; its top row + its cells - 1: place 0's row
        add a,c
        dec a
fme4:
        ld (cr_row),a
        push bc
        push ix
        ld a,mt10&255
        call f10c
        pop ix
        pop bc
        ret nz
        ld a,(cr_row)
        dec a
        djnz fme4
        xor a
        ret

ff_far:                         ; E = a column: NZ when it lies over 17 columns left of the screen or over 33 right of
        ld a,(st_flags)         ; its left edge (msx/far10.asm xan_far: out of every page), Z otherwise and on the
        rrca                    ; vertical maps (A, D spent)
        jr c,ffr_on
        ld a,(cam_x+1)
        rlca
        rlca
        rlca
        rlca
        and 0F0h
        ld d,a
        ld a,(cam_x)
        rrca
        rrca
        rrca
        rrca
        and 0Fh
        or d
        ld d,a                  ; D = cam_x / 16
        ld a,e
        add a,17
        cp d
        jr c,ffr_off
        ld a,d
        add a,33
        cp e
        jr c,ffr_off
ffr_on:
        xor a
        ret
ffr_off:
        or 1
        ret

ff_sxa:                         ; HL += A, signed (DE kept)
        push de
        ld e,a
        rla
        sbc a,a
        ld d,a
        add hl,de
        pop de
        ret
ff_rec:                         ; HL -> the fighter's record (FF_REC)
        ld hl,(FF_REC)
        ret
ff_xy:                          ; HL = its x, DE = its y
        ld hl,(FF_REC)
        inc hl
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        push de
        ld e,(hl)
        inc hl
        ld d,(hl)
        pop hl
        ret

ff_spawn:                       ; task_07's rule (msx/enemies.asm spawner): spawned when its trigger lies in the view,
        ld hl,(FF_REC)          ; x in [the camera, + 256] (the arcade's camera x: cam_x + 256), y in [cam_y, cam_y +
        ld de,FR_TX             ; 256] (the map's records come in their triggers' order: one out of the view holds
        add hl,de               ; none of these)
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        push hl
        ex de,hl
        ld de,(cam_x)
        or a
        sbc hl,de
        dec h                   ; (less 256)
        pop de
        ret c
        ld a,h
        dec a
        jr nz,ffs1
        ld a,l                  ; (256 itself)
        or a
        ret nz
        jr ffs2
ffs1:
        inc a
        ret nz
ffs2:
        ex de,hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        ex de,hl
        ld de,(cam_y)
        or a
        sbc hl,de
        ret c
        ld a,h
        dec a
        jr nz,ffs3
        ld a,l
        or a
        ret nz
        jr ffs4
ffs3:
        inc a
        ret nz
ffs4:
        set 2,(ix+FS_F)
        ret

ff_right:                       ; (F10b2) C: the fighter's trigger lies right of the view, past the arcade's camera x
        ld a,(st_flags)         ; + 256 (cam_x + 512); NC otherwise and on the vertical maps (BC, DE, HL spent)
        rrca
        if M6_ON
        jr c,ff_above           ; (M6b3) the vertical maps: its trigger above the view
        else
        ccf
        ret nc
        endif
        ld hl,(FF_REC)
        ld de,FR_TX
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld hl,(cam_x)
        ld bc,513
        add hl,bc
        or a
        sbc hl,de
        ret

        if M6_ON
ff_above:                       ; (M6b3) task_07's walk on a vertical map (map 6): C when the fighter's trigger lies
        ld hl,(FF_REC)          ; above the view (y < cam_y, ff_spawn's top). Map 6's records 14-39 come in falling
        ld de,FR_TY             ; trigger y, and 0-13 (y 1055 on) never lie above it (cam_y 1024 at most): one above
        add hl,de               ; the view holds the rest, as on main's horizontal maps (BC, DE, HL spent)
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld hl,(cam_y)
        ex de,hl
        or a
        sbc hl,de
        ret

ff_slot:                        ; (M6b3) A = 1 + a slot: IX -> its logic (A spent; BC, DE, HL kept)
        push de
        dec a
        ld e,a
        add a,a
        add a,a
        add a,e
        ld e,a
        ld d,0
        ld ix,FF_S
        add ix,de
        pop de
        ret
        if FF_LEN-5
        error "msx/far23.asm: ff_slot takes FF_LEN 5"
        endif

ff_fslot:                       ; (M6b3) a free slot: C its number, IX -> it; none: C FFh, IX -> FF_NS (A, HL spent;
        ld hl,FF_OWN            ; DE kept)
        ld c,0
ffs_1:
        ld a,(hl)
        inc a
        jr z,ffs_2
        inc hl
        inc c
        ld a,c
        cp FF_SLOTS
        jr c,ffs_1
        ld c,0FFh
        ld ix,FF_NS
        ret
ffs_2:
        ld a,c
        inc a
        jr ff_slot
        endif

ff_gone:                        ; (F10b2) obj_after's removal ($76AE; obj_margins $78EA, read in REA: $1F x 128, y 256,
        call ff_xy              ; $17 x 128, y 128): gone at x <= camera - 128 or x > camera + 384 (the arcade's camera
        push de                 ; x: cam_x + 256), y <= cam_y - my or y > cam_y + 256 + my: dead (bit 3) with nothing
        ld de,(cam_x)           ; more, its picture left as it is (128 px or more off the view)
        or a
        sbc hl,de
        ld de,-129
        add hl,de               ; x - cam_x - 129: 0 .. 511 kept
        pop de
        ld a,h
        cp 2
        jr nc,ffg_out
        ld hl,(cam_y)
        ex de,hl
        or a
        sbc hl,de               ; y - cam_y
        ld bc,255               ; the turret's y + 255: 0 .. 767 kept
        ld e,3
        push hl                 ; (its type)
        ld hl,(FF_REC)
        ld a,(hl)
        pop hl
        cp 01Fh
        jr z,ffg_y
        ld bc,127               ; the spike's y + 127: 0 .. 511 kept
        dec e
ffg_y:
        add hl,bc
        ld a,h
        cp e
        ret c
ffg_out:
        set 3,(ix+FS_F)
        ret

; --- the wall turret (obj_1f $12A36, REA): each tick +$3A + 1 (its tick count; bits 4-5 of FS_F hold it & 3), then by
; its state (+$38): 0 ($12A7A) +$1C 120, state 1; 1 ($12A88) +$1C - 1: at 0 state 2 and the aim, else the aim when +$3A
; & 3 is 0; the aim: his direction from it in 16 (dir16_up $11A46, 0 up) gives its frame (turret_frames $12ADA: 4 5 6
; 7 7 7 6 5 4 3 2 1 1 1 2 3), +$3C 3; 2 ($12AFA) when +$3A & 3 is 0, a shot (obj_muzzle by its frame, turret_muzzles
; $6E92: dx, dy, speed 16, direction 7-1; proj_spawn: type 5, its sound $28) and +$3C - 1: at 0 state 0; 3 (dead)
; hidden. walk1: a burst 123-124 ticks after its spawn, its shots 4 ticks apart (records 36, 41, 43). It never touches
; him (+$27 bit 0 alone: a target of his shots and his punch); energy 2 (class 1); 400 points.
ff_turret:
        ld a,(ix+FS_F)          ; +$3A + 1
        ld b,a
        add a,010h
        xor b
        and 030h
        xor b
        ld (ix+FS_F),a
        and 3
        jr z,ftu_0
        dec a
        jr z,ftu_1
        dec a
        jr z,ftu_2
        ret
ftu_0:
        ld (ix+FS_T),120
        inc (ix+FS_F)           ; (state 1)
        jr ftu_hit
ftu_1:
        dec (ix+FS_T)
        jr nz,ftu_1a
        inc (ix+FS_F)           ; (state 2) and the aim
        jr ftu_aim
ftu_1a:
        ld a,(ix+FS_F)
        and 030h
        jr nz,ftu_hit
ftu_aim:
        call ff_xy
        call ff_dir16
        ld e,a
        ld d,0
        ld hl,tu_frames
        add hl,de
        ld a,(hl)
        ld (ix+FS_FR),a
        ld hl,FF_DIRTY          ; (PACE2) every FS_FR write sets FF_DIRTY (ff_pic's compare); H is not 0
        ld (hl),h
        ld (ix+FS_C),3
        jr ftu_hit
ftu_2:
        ld a,(ix+FS_F)
        and 030h
        jr nz,ftu_hit
        call ff_xy              ; its muzzle by its frame
        push de
        ld a,(ix+FS_FR)
        dec a
        ld c,a
        add a,a
        add a,c
        ld c,a
        ld b,0
        push hl
        ld hl,tu_muz
        add hl,bc
        ld b,h
        ld c,l                  ; BC -> dx, dy, the direction
        pop hl
        ld a,(bc)
        call ff_sxa             ; HL = x + dx
        ex (sp),hl
        inc bc
        ld a,(bc)
        call ff_sxa             ; HL = y + dy
        ex de,hl
        inc bc
        ld a,(bc)               ; A = the direction
        pop hl
        ld bc,16*256+5          ; (speed 16, type 5)
        push ix
        call x_pj_fire
        pop ix
        dec (ix+FS_C)
        jr nz,ftu_hit
        ld a,(ix+FS_F)          ; (state 0)
        and 0FCh
        ld (ix+FS_F),a
ftu_hit:                        ; his shots and his punch on its box (0, -8, 8, 8 by every frame: $D334's for $1F)
        call ff_xy
        ld bc,-8
        ex de,hl
        add hl,bc
        ex de,hl
        ld bc,8*256+8
        call ff_box
        call ff_near            ; (PACE2) one near test (ff_shots' and ff_punch's: bx_b and cam_x stay till both are
        jp nc,ff_unp            ; done); off the screen only ff_punch's side effect is left
        call ff_shots
        jr z,fth1
        call ff_dmg             ; (A: 1 for weapons 0 and 1, 4 weapon 2, 12 weapon 3)
        bit 3,(ix+FS_F)
        ret nz
fth1:
        call ff_punch
        ret z
        ld a,4
        jp ff_dmg

tu_frames:                      ; turret_frames ($12ADA) by direction 0-15 (0 up, 4 right)
        db 4,5,6,7,7,7,6,5,4,3,2,1,1,1,2,3
tu_muz:                         ; turret_muzzles ($6E92) by frame 1-7: dx, dy, the direction (speed 16 each)
        db -6,-4,7, -4,-2,6, -2,-2,5, 2,0,4, 2,-3,3, 5,-2,2, 8,-4,1

; --- the floor spike (obj_17 $8DCE, REA): frozen unless obj_in_view_low ($939A: cam_x - 16 < x <= cam_x + 272, cam_y
; - 16 < y <= cam_y + 336); +$1C counts down: at 0 the next step (+$19, 0-9) and +$1C its time (spike_times $8E86: the
; variant's wait, v1 90, v2 60, v3 30, then 2 a step), sound $29 as it leaves step 0; its frame spike_frames[step]
; ($8ED2: 0 1 2 3 4 5 4 3 2 1), drawn (+$29) and a target that touches him (+$27 3) in steps 1-9. walk1: v1, v2, v3
; rise at ticks 126, 132, 138 (their first ticks in view), then every 118, 88 and 58 ticks. Armoured ($4B74: weapon 3
; and his punch only); touch -10 (no knock-back); energy 1 (class 0); 1,000 points; boxes (0, -8f, 8, 8f) in frame f.
ff_spike:
        call ff_xy              ; obj_in_view_low
        push de
        ld de,(cam_x)
        or a
        sbc hl,de
        dec h                   ; x less the arcade's camera x (cam_x + 256) in -15 .. 272
        ld de,16
        add hl,de
        dec hl                  ; x - cam_x + 15 in 0 .. 287
        ld de,288
        or a
        sbc hl,de
        pop hl
        ret nc
        ld de,(cam_y)
        or a
        sbc hl,de
        ld de,15
        add hl,de               ; y - cam_y + 15 in 0 .. 351
        ld de,352
        or a
        sbc hl,de
        ret nc
        ld a,(ix+FS_T)
        or a
        jr z,fsp_step
        dec (ix+FS_T)
        jr fsp_box
fsp_step:
        ld a,(ix+FS_C)          ; the next step
        inc a
        cp 10
        jr c,fsp1
        xor a
fsp1:
        ld (ix+FS_C),a
        ld e,a
        ld d,0
        ld hl,sp_frames
        add hl,de
        ld b,(hl)
        ld (ix+FS_FR),b
        ld hl,FF_DIRTY          ; (PACE2: as ftu_aim)
        ld (hl),h
        ld c,2
        or a
        jr nz,fsp2
        call ff_rec             ; step 0: the variant's wait
        inc hl
        ld e,(hl)
        ld d,0
        ld hl,sp_wait-1
        add hl,de
        ld c,(hl)
fsp2:
        ld (ix+FS_T),c
        dec a
        jr nz,fsp_box
        ld a,029h               ; (step 1: sound $29)
        call sfx
fsp_box:
        ld a,(ix+FS_FR)         ; drawn: its box (0, -8f, 8, 8f)
        or a
        ret z
        add a,a
        add a,a
        add a,a
        ld c,a                  ; C = 8f
        call ff_xy
        ld a,e
        sub c
        ld e,a
        ld a,d
        sbc a,0
        ld d,a
        ld b,8
        call ff_box
        call ff_near            ; (PACE2: as ftu_hit)
        jr nc,fsb_f
        call ff_shots           ; armoured: weapon 3's shots alone damage it; 0 and 1's are spent on it ($1D)
        jr z,fsb1
        cp 12
        jr nz,fsb0
        call ff_dmg
        bit 3,(ix+FS_F)
        ret nz
        jr fsb1
fsb0:
        dec a
        ld a,01Dh
        call z,sfx
fsb1:
        call ff_punch
        jr z,fsb2
        ld a,4
        call ff_dmg
        bit 3,(ix+FS_F)
        ret nz
        jr fsb2
fsb_f:
        call ff_unp
fsb2:                          ; its touch (obj_step5): not during the gun's draw, nor his states 4 and 6; 24 ticks
        ld a,(FF_COOL)          ; between touches
        or a
        ret nz
        ld a,(r_seq)
        and 3
        ret nz
        ld a,(r_state)
        cp 4
        ret z
        cp 6
        ret z
        call robo_body
        call box_hit
        ret z
        ld a,24
        ld (FF_COOL),a
        ld a,10*DAMAGE_X        ; ($599C: 10)
        jp robo_loss

sp_wait:                        ; spike_times ($8E86) step 0 by variant 1-3 (the step's +$1C: its ticks less 1)
        db 90,60,30
sp_frames:                      ; spike_frames ($8ED2) by step 0-9
        db 0,1,2,3,4,5,4,3,2,1

; --- hits
ff_box:                         ; HL = x, DE = y, B, C = half w, h: bx_b
        ld (bx_b),hl
        ld (bx_b+2),de
        ld a,b
        ld (bx_b+4),a
        ld a,c
        ld (bx_b+5),a
        ret
ff_near:                        ; (F10b2) C when bx_b's x lies within 48 px of the screen (cam_x + 208 to + 559: msx/
        ld hl,(bx_b)            ; magnet.asm mg_near's rule): his shots (alive from the camera + 8 to + 263, boxes 24
        ld de,(cam_x)           ; px at most) and his fist reach no box farther
        or a
        sbc hl,de
        ld de,-(256-48)
        add hl,de
        ld de,352
        or a
        sbc hl,de
        ret
ff_shots:                       ; bx_b set, near (ff_near's C: the callers test it, PACE2): the first of his shots on it
                                ; spent (msx/enemies.asm shot_hit, through slot 7 for weapon 2's once-a-slot bits, as
                                ; msx/boss4.asm sh_box): NZ and A its damage (1 weapons 0 and 1, 4 weapon 2, 12 weapon
                                ; 3), Z none (F10b2: none off the screen)
                                ; (F10b5) shot_hit only when a shot's x lies within its half width + 33 px of the
        ld a,(bx_b+4)           ; box's: a shot's boxes reach 24 px from its x at most (shot_boxes, shot_boxes2,
        add a,33                ; weapon 3's 24), and shot_hit changes nothing without a hit
        ld c,a
        ld hl,shots
        ld b,NSHOTS
ffh_s:
        ld a,(hl)
        inc a
        jr z,ffh_n              ; (free)
        push hl
        inc hl
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld hl,(bx_b)
        or a
        sbc hl,de
        call abs_hl
        ld a,h
        or a
        jr nz,ffh_f
        ld a,l
        cp c
        jr nc,ffh_f
        pop hl
        jr ffh1
ffh_f:
        pop hl
ffh_n:
        ld de,SHOT_LEN
        add hl,de
        djnz ffh_s
        xor a
        ret
ffh1:
        ld a,(cur_slot)
        push af
        ld a,7
        ld (cur_slot),a
        push ix
        call shot_hit
        pop ix
        pop bc
        push af
        ld a,b
        ld (cur_slot),a
        pop af
        ret
ff_punch:                       ; bx_b set: NZ when his punch strikes it now (once a punch: FS_F bit 6); when his fist
        ld a,(r_f236)           ; meets it and he is not punching, his attack punches (close_any: msx/solids.asm
        bit 1,a                 ; sd_punch's rule)
        jr nz,fpu1
        res 6,(ix+FS_F)
fpu1:
        ld a,(r_state)          ; (his states 2 on, or aiming up: no fist)
        cp 2
        jr nc,fpu_no
        ld a,(r_aim)
        or a
        jr z,fpu_no
        ld hl,(bx_b)            ; (F10b2) its box 64 px or more from him across (off the screen: ff_unp, PACE2): his
                                ; fist (19 px ahead, half width 11) cannot meet it (half width 8): the boxes not built
        ld de,(rx)
        or a
        sbc hl,de
        call abs_hl
        ld a,h
        or a
        jr nz,fpu_no
        ld a,l
        cp 64
        jr nc,fpu_no
        call fist_box
        call box_hit
        jr z,fpu_no
        ld a,(r_f236)
        bit 1,a
        jr nz,fpu2
        ld a,1
        ld (close_any),a
fpu_no:
        xor a
        ret
fpu2:
        bit 6,(ix+FS_F)
        jr nz,fpu_no
        set 6,(ix+FS_F)
        or 1
        ret
ff_unp:                         ; (PACE2) ff_punch on a box off the screen (ff_near NC): its one side effect, Z
        ld a,(r_f236)
        bit 1,a
        jr nz,fpu_no
        res 6,(ix+FS_F)
        jr fpu_no
ff_dmg:                         ; A = the damage: its energy less it; at 0 dead (state 3, hidden: the map's own
        ld c,a                  ; tile), its points, its explosion (msx/boom.asm, the crates' request) with $25
        ld a,(ix+FS_E)
        sub c
        jr z,fdm1
        jr c,fdm1
        ld (ix+FS_E),a
        ret
fdm1:
        ld (ix+FS_E),0
        ld a,(ix+FS_F)
        or 00Bh                 ; (dead, state 3)
        ld (ix+FS_F),a
        ld b,(ix+FS_FR)         ; (B: the frame it had: the spike's explosion at its middle)
        ld (ix+FS_FR),0
        ld hl,FF_DIRTY          ; (PACE2: as ftu_aim)
        ld (hl),h
        call ff_rec
        ld a,(hl)
        ld de,0400h
        cp 01Fh
        jr z,fdm2
        ld de,1000h
fdm2:
        push bc
        call score_de
        ld a,025h
        call sfx
        pop bc
        call ff_rec             ; the explosion 24 px under its box's centre (the crates'): the turret's y - 8, the
        ld a,(hl)               ; spike's y - 8f
        ld c,8
        cp 01Fh
        jr z,fdm3
        ld a,b
        add a,a
        add a,a
        add a,a
        ld c,a
fdm3:
        call ff_xy
        ld a,e
        sub c
        ld e,a
        ld a,d
        sbc a,0
        ld d,a
        ex de,hl
        ld bc,24
        add hl,bc
        ex de,hl
        push hl                 ; (msx/solids.asm sd_bmreq: the first of BM_Q0 and BM_Q1 free; none free, none)
        ld hl,(BM_Q0)
        ld a,h
        or l
        ld hl,BM_Q0
        jr z,fdm4
        ld hl,(BM_Q1)
        ld a,h
        or l
        ld hl,BM_Q1
        jr z,fdm4
        pop hl
        ret
fdm4:
        pop bc
        ld (hl),c
        inc hl
        ld (hl),b
        inc hl
        ld (hl),e
        ret

; --- dir16_up ($11A46; msx/far10.asm of_dir16's, there on the working slot): HL = its x, DE = its y: A = his way
; from it in 16 (0 up, 4 right, 8 down, 12 left) by |dy| x 256 / |dx| against 50, 171, 383, 1287
ff_dir16:
        push hl
        ld hl,(ry)
        or a
        sbc hl,de
        ld a,h
        pop de                  ; DE = its x
        push af                 ; (S: he is above)
        call abs_hl
        push hl                 ; |dy|
        ld hl,(rx)
        or a
        sbc hl,de
        ld a,h
        pop de                  ; DE = |dy|
        push af                 ; (S: he is left)
        call abs_hl
        ld b,h
        ld c,l                  ; BC = |dx|
        ld a,4
        inc d
        dec d
        jr nz,fdr_k             ; (|dy| 256 or more, or |dx| 0: k 4)
        ld a,b
        or c
        ld a,4
        jr z,fdr_k
        ld a,b                  ; (F10b5) |dx| under 256: the quotient with an 8-bit remainder (exhaustively the old
        or a                    ; division's k: SP/f10b5/k16)
        jr nz,fdr_w
        ld a,e
        cp c
        jr nc,fdr_h             ; (|dy| >= |dx|: Q >= 256, k 2 or more)
        ld b,8                  ; Q < 256: its 8 bits from the remainder |dy|, inverted into L
fdq1:
        add a,a
        jr c,fdq2
        cp c
        jr c,fdq3
fdq2:
        sub c
        or a
fdq3:
        rl l
        djnz fdq1
        ld a,l
        cpl                     ; A = Q
        ld b,0
        cp 50
        jr c,fdq4
        inc b
        cp 171
        jr c,fdq4
        inc b
fdq4:
        ld a,b
        jr fdr_k
fdr_h:                          ; HL = Q (256 or more), the remainder in A
        ld h,e
        ld l,0
        xor a
        ld b,16
fdh1:
        add hl,hl
        rla
        jr c,fdh2
        cp c
        jr c,fdh3
fdh2:
        sub c
        inc l
fdh3:
        djnz fdh1
        ld a,2
        jr fdr_383
fdr_w:                          ; |dx| 256 or more: the long division
        ld h,e                  ; HL = |dy| x 256; Q = HL / BC
        ld l,0
        ld de,0
        ld a,16
fdr1:
        add hl,hl
        rl e
        rl d
        ex de,hl
        or a
        sbc hl,bc
        jr nc,fdr2
        add hl,bc
        ex de,hl
        jr fdr3
fdr2:
        ex de,hl
        inc l
fdr3:
        dec a
        jr nz,fdr1              ; (HL = the quotient)
        ld a,0
        ld de,50
        call fdr_lt
        ld de,171
        call fdr_lt
fdr_383:
        ld de,383
        call fdr_lt
        ld de,1287
        call fdr_lt
fdr_k:
        ld c,a                  ; C = k (0 level, 4 straight up or down)
        pop af                  ; (left?)
        ld b,4
        jp p,fdr4
        ld b,12
fdr4:
        pop af                  ; (above?)
        ld a,b
        jp m,fdr_up
        cp 4                    ; below: right 4 + k, left 12 - k
        ld a,b
        jr nz,fdr5
        add a,c
        ret
fdr5:
        sub c
        ret
fdr_up:
        cp 4                    ; above: right 4 - k, left 12 + k (16: 0)
        jr nz,fdr6
        sub c
        ret
fdr6:
        add a,c
        and 15
        ret
fdr_lt:                         ; HL = the quotient, A = k: k + 1 when HL >= DE (HL kept)
        push hl
        or a
        sbc hl,de
        pop hl
        ret c
        inc a
        ret

; --- a projectile at its own speed
x_pj_fire:                      ; A = the direction, C = the type, HL = x, DE = y, B = the speed: eb_fire's record (the
        push af                 ; first free one: none, none), then its speed: B through proj_speed_by_dip ($768A:
        push hl                 ; Hard + a quarter, Hardest + a half, asr.b each; not for type 7) x the direction's
        ld ix,eb_tab            ; unit ($70D2), 8.8
        ld hl,EB_LEN
        ex de,hl
        ld a,EB_N
pjf1:
        inc (ix+0)
        dec (ix+0)
        jr z,pjf2
        add ix,de
        dec a
        jr nz,pjf1
        pop hl
        pop af
        ret
pjf2:
        ex de,hl
        pop hl
        pop af
        push ix
        push bc
        call eb_fire
        pop bc
        pop ix
        ld a,(ix+0)
        cp c
        ret nz                  ; (not made)
        cp 6
        call z,fa_zero          ; (F10c) a flame: its age 0
        ld e,b
        ld a,c
        cp 7
        jr z,pjf3
        if DIFF == 2
        srl b
        srl b
        ld a,e
        add a,b
        ld e,a
        endif
        if DIFF == 3
        srl b
        ld a,e
        add a,b
        ld e,a
        endif
pjf3:
        ld d,0                  ; DE = the speed
        ld a,(ix+1)
        add a,a
        ld c,a
        ld b,0
        ld hl,pj_units
        add hl,bc
        ld a,(hl)
        inc hl
        push hl
        call pj_mul
        ld (ix+8),l
        ld (ix+9),h
        pop hl
        ld a,(hl)
        call pj_mul
        ld (ix+10),l
        ld (ix+11),h
        ret
pj_mul:                         ; HL = A (signed) x DE (DE kept)
        or a
        push af
        jp p,pjm1
        neg
pjm1:
        ld hl,0
        ld b,8
pjm2:
        add hl,hl
        rla
        jr nc,pjm3
        add hl,de
pjm3:
        djnz pjm2
        pop af
        ret p
        ld a,h
        cpl
        ld h,a
        ld a,l
        cpl
        ld l,a
        inc hl
        ret
pj_units:                       ; $70D2's units by direction (msx/bullets.asm eb_vel's)
        db 48,0, 45,24, 34,45, 24,59, 0,64, -19,59, -34,45, -45,24
        db -48,0, -45,-24, -34,-45, -19,-59, 0,-64, 19,-59, 34,-45, 45,-24

; --- (F10c) the enemies' shots by +$1E and frame (obj_muzzle $6BB6, REA read_bytes; the fixed code's o1_shoot and
; gm_shoot until F10c), and the flamethrower (+$1E 6, maps 5 and 7: obj_01_fire's one projectile of type +$1E). Its
; flame is projectile type 6: its muzzle records $6EAE -> $6EB6 (type $01: frames 1-8, speed 32) and $6ED6 (type $02:
; frames 1-2, speed 22); his loss 10 and sound $11 by type (msx/bullets.asm eb_damage, proj_sounds); the HuC6280's box
; (0, 0, 16, 16) in every direction (msx/bullets.asm eb_box6); task_17 ($7192) counts its +$20 each tick and removes it
; past 15 (fa_tick: 15 moves), and never stops it on the ground (map 5's flames end above the street: I). walk1: 2 at
; speed 32 from the $01s' frame 6 ((826, 479) -> (770, 431)), 11 at 22 from the $02 v2s' frames 1 and 2 ((991, 319) ->
; (959, 343) and (991, 349)). Its picture (task_14's $3893E[6] = $389AA by direction and age: 48 x 16 to 48 x 48,
; palette 4) is not drawn yet: the bullet's sprite shows it (docs: the big projectiles' VDP picture, map 4's fireball's).
x_sh01:                         ; type $01: its frame's muzzle (5 kneeling, 6-8 aiming; none in the others)
        ld a,(en_frame)
        sub 5
        cp 4
        ret nc
        ld e,a
        add a,a
        add a,e
        ld e,a
        ld d,0
        ld a,(en_f1e)
        ld hl,s1_m6
        cp 6
        jr z,xs1f
        ld hl,s1_m2
        cp 2
        jr z,xs1a
        ld hl,s1_m1
xs1a:
        add hl,de
        jp en_muzzle            ; (type +$1E at 22: msx/enemies.asm)
xs1f:
        add hl,de
        ld b,32
        jr sh_flame
x_sh02:                         ; the gunman ($02): frame 1 or 2's muzzle ($6BB6's +$1E 1 for odd +$1E, 2 for even)
        ld a,(en_frame)
        dec a
        and 1
        ld e,a
        add a,a
        add a,e
        ld e,a
        ld d,0
        ld a,(en_f1e)
        ld hl,s2_m6
        cp 6
        jr z,xs2f
        ld hl,s2_m1
        dec a
        and 1
        jr z,xs2a
        ld hl,s2_m2
xs2a:
        add hl,de
        jp en_muzzle
xs2f:
        add hl,de
        ld b,22
sh_flame:                       ; HL -> dx, dy, the direction (en_muzzle's: dx and the direction mirrored when it faces
        ld d,b                  ; left), B = the speed: a flame (type 6) from there, at that speed (x_pj_fire)
        ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
        ld e,(hl)
        ld a,(en_face)
        or a
        jr z,shf1
        ld a,c
        neg
        ld c,a
        ld a,8
        sub e
        and 0Fh
        ld e,a
shf1:
        push de
        ld hl,(en_x)
        ld a,c
        call ff_sxa
        push hl
        ld hl,(en_y)
        ld a,b
        call ff_sxa
        ex de,hl
        pop hl
        pop bc
        ld a,c
        ld c,6
        jp x_pj_fire
fa_zero:                        ; IX -> a bullet: its age 0
        call fa_at
        ld (hl),0
        ret
fa_at:                          ; IX -> a bullet: HL -> its age (A spent)
        push ix
        pop hl
        ld a,l
        sub eb_tab&255
        rrca
        rrca
        rrca
        rrca
        and 0Fh
        add a,FF_AGE&255
        ld l,a
        ld h,FF_AGE/256
        ret
fa_tick:                        ; each flame's age + 1; past 15 gone ($71EE, before task_17's move: 15 moves)
        ld a,(r_seq)            ; (not while he draws his gun: task_17 waits, msx/bullets.asm eb_update)
        and 3
        ret nz
        ld ix,eb_tab
        ld b,EB_N
fat1:
        ld a,(ix+0)
        cp 6
        jr nz,fat2
        call fa_at
        inc (hl)
        ld a,(hl)
        cp 16
        jr c,fat2
fat_gone:
        ld (ix+0),0
fat2:
        ld de,EB_LEN
        add ix,de
        djnz fat1
        ret
s1_m1:                          ; $6BB6 for type $01 (dx, dy, the direction): +$1E 1 frames 5-8, speed 22
        db 19,256-20,0, 27,256-48,0, 15,256-25,2, 1,256-10,4
s1_m2:                          ; +$1E 2
        db 22,256-20,0, 30,256-48,0, 18,256-22,2, 1,256-13,4
s1_m6:                          ; +$1E 6 ($6EB6's frames 5-8; speed 32)
        db 19,256-20,0, 56,256-48,0, 24,256-18,2, 1,14,4
s2_m1:                          ; type $02: +$1E 1 frames 1, 2 (speed 22)
        db 15,7,2, 1,22,4
s2_m2:                          ; +$1E 2
        db 18,10,2, 0,19,4
s2_m6:                          ; +$1E 6 ($6ED6; speed 22)
        db 32,24,2, 0,30,4

; --- (F10c2) M5_CAP 2, the cap's option (b): two jet-pack troopers $08 at once in sprites (docs/dossiers/F10_map5.md
; 7.1). Map 5's troopers wait in the up-high queue (msx/far6.asm tr_08: queue 1) for the up-high slot, one at a time
; (option (a)). With (b), when the street slot is free and nothing of the street's waits (its queue, the sniper's
; call, a parked actor, the records beyond its queue: msx/far10.asm x_q_turn10 has taken those first), and the
; up-high slot is busy, the next waiting trooper comes in the street slot instead. Its camera word goes with it, so
; it comes where a waiting street enemy comes (msx/enemies.asm spt_rec: its place moved by the camera's move since its
; record came into view; map 5 drops none: msx/ram2.asm q_exp). A street enemy coming meanwhile waits in the street's
; queue for the trooper to leave. The sprite budget (msx/bud_far.asm) treats it as the street slot's enemy: behind
; the up-high slot's, its pairs cut where the characters pass 8 on a line.
x_m5q:                          ; carry: A = the record taken out of the up-high queue, DE = its camera word; NC: none
        ld a,(sp_q+SPQ_LEN)     ; (the up-high queue empty)
        or a
        ret z
        ld a,(sl_blk+SL_LEN)    ; (the up-high slot free: its own turn takes it)
        or a
        ret z
        ld hl,sp_q+SPQ_LEN
        dec (hl)
        inc hl
        ld a,(hl)               ; its head: the oldest entry
        ld c,a
        inc a
        and SP_WAIT-1
        ld (hl),a
        inc hl
        ld e,c
        ld d,0
        add hl,de
        ld b,(hl)               ; B = its record
        ld a,c
        ld c,1
        call spc_of             ; HL -> its camera word (DE spoilt)
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld a,b
        scf
        ret

        if RBV
; --- (F10f2) map 5's dome robots ($1C, obj_1c $12400; build/archive/m2/f10/f10f.md 1 and 4.1; tools/robot1c.py is
; the model): map 3's slabs' pattern (msx/far17.asm x_sb_new, x_sb_tick). The spawner's record (msx/far6.asm
; x_ty_queue, queue 4) goes into a free block of RB_BLK (en_type to en_land; its en_on in RB_ON, so that the field
; slots' loop never sees one). Each tick (msx/drumvdp.asm bk_tick_d, map 5, after en_update) each live block runs
; through the fixed code's en_step in the working block (saved in RB_SAV and put back), with cur_slot 7: the fixed
; fighters' bit in sh_hit (build/archive/m2/f10/f10f2.md: the ninth bit). Its tick, x_o1c (through msx/far6.asm
; tr_1c's o1c_tick), plays obj_1c's states on the block's fields:
;   en_act the state (+$38: 0 init, 2 open, 3 walk, 4 dead, 5 flame, 6 close), en_ph +$1C, en_anim +$1D, en_f1e the
;   flame's pose (+$1F), en_fire +$21, en_svx the random's seed (+$3C), en_ticks the walk's count (+$3E, 16-127),
;   en_burst the bombs left (+$40), en_frame the pose + 1 (+$12), en_face bit 0 the facing (+$19 bit 0, 1 left),
;   en_nshot the wall (+$2D: msx/far6.asm tm_wall, TF_WALL), en_vx the speed (+$A, +-2.0).
; RoboCop's x (rx) and the camera (cam_x + 256, the arcade's) are read as the arcade reads them; the even logic frame
; ($FF800A bit 0) is RB_TK's bit 0, a count of map 5's ticks (its phase is the port's own). The bombs: BM1 (msx/far27.asm); no
; pictures (F10f3): the robots are not drawn.
; RAM (map 5 has no lifts: the lifts' slots LF_RAM + 0-97 are free, as map 3's slabs use them; maps 6-7 keep up to 8
; robots alive: their RAM is still to be found): RB_N blocks; the save in map 5's row table's unused tail.
RB_N:      equ 2                ; the blocks (walk1: two alive at once on map 5)
RB_BLK:    equ LF_RAM           ; RB_N x (SL_LEN - 1): en_type to en_land
RB_ON:     equ RB_BLK+RB_N*(SL_LEN-1)  ; RB_N: each block's en_on (0: free)
RB_TK:     equ RB_ON+RB_N       ; the ticks on map 5 (bit 0: the arcade's $FF800A's)
        if M6_ON
RB_SAV:    equ 0C8C0h           ; SL_LEN: the working block while the blocks run (M6b3: out of map 6's row table, in
        if SL_LEN > 64          ;   maps 2-7's free C760h-C8FFh after the fighters' stream: msx/ram.inc FF_ST)
        error "msx/far23.asm: RB_SAV past C8FFh"
        endif
        else
RB_SAV:    equ MAPRAM+32        ; SL_LEN: the working block while the blocks run
        endif
RB_M:      equ 0774Bh           ; robot_random's modulus
        if RB_TK+1 > LVD
        error "msx/far23.asm: the robots' RAM reaches LVD"
        endif

rb_init:                        ; (x_ff_init, a map's start) map 5: every block free, the count 0
        ld a,(st_map)
        cp 5
        ret nz
        ld hl,RB_ON
        ld b,RB_N+1
        xor a
rbi1:
        ld (hl),a
        inc hl
        djnz rbi1
        jp rj_init              ; (F10f4) none drawn

rb_on:                          ; A = a block: HL -> its en_on (DE spent)
        ld e,a
        ld d,0
        ld hl,RB_ON
        add hl,de
        ret

rb_blk:                         ; A = a block: HL -> its en_type (A, DE spent)
        ld hl,RB_BLK
        ld de,SL_LEN-1
        or a
        ret z
rbb1:
        add hl,de
        dec a
        jr nz,rbb1
        ret

; --- a robot's record (the spawner: sp_idx its index + 1, IX -> its record, the working block free): spawned into a
; free block (none free: passed over), in state 0 (robot_init at its first tick)
x_rb_new:
        push ix
        push iy
        ld b,0
rbn1:
        ld a,b
        call rb_on
        ld a,(hl)
        or a
        jr z,rbn2
        inc b
        ld a,b
        cp RB_N
        jr c,rbn1
        jr rbn_out
rbn2:
        push bc
        ld a,(sp_idx)
        dec a
        ld hl,en_spawn
        call fx_keep
        xor a
        ld (en_act),a
        pop bc
        push bc
        ld a,b
        call rb_blk
        ex de,hl
        ld hl,en_type
        ld bc,SL_LEN-1
        ldir
        pop bc
        ld a,b
        call rb_on
        ld a,(en_on)
        ld (hl),a
        xor a                   ; (the working block free again)
        ld (en_on),a
        call rj_hold            ; (F10f4) the drawing job's scratch held
rbn_out:
        pop iy
        pop ix
        ret

; --- each tick (bk_tick_d, map 5): each live block's step in the working block (x_sb_tick's way)
x_rb_tick:
        if RBV
        call rb_drain           ; (RD2) the last tick's list drained (msx/isr.asm): RB_SAV, its home, is the blocks' now
        endif
        ld hl,RB_TK
        inc (hl)
        ld hl,RB_ON
        ld b,RB_N
        xor a
rbt0:
        or (hl)
        inc hl
        djnz rbt0
        or a
        jp z,rj_want            ; (F10f4: none live: their pictures still taken off)
        push ix
        push iy
        ld hl,en_on
        ld de,RB_SAV
        ld bc,SL_LEN
        ldir
        ld a,(cur_slot)
        push af
        xor a
rbt1:
        push af
        call rb_on
        ld a,(hl)
        or a
        jr z,rbt3
        ld (en_on),a
        pop af
        push af
        call rb_blk
        ld de,en_type
        ld bc,SL_LEN-1
        ldir
        ld a,7                  ; (sh_hit's bit 7, the fixed fighters': f10f2.md)
        ld (cur_slot),a
        ld a,(en_flash)         ; a hit's flash ticks
        or a
        jr z,rbt2
        dec a
        ld (en_flash),a
rbt2:
        xor a
        ld (en_close),a
        call en_wait            ; (while he draws his gun: none runs, as task_19)
        jr nz,rbt2a
        xor a
        ld (en_hid),a
        ld hl,en_step
        call fx_keep
rbt2a:
        ld a,(en_close)         ; (his punch's reach: the next tick's close_any)
        ld hl,gr_close
        or (hl)
        ld (hl),a
        pop af
        push af
        call rb_blk
        ex de,hl
        ld hl,en_type
        ld bc,SL_LEN-1
        ldir
        pop af
        push af
        call rb_on
        ld a,(en_on)
        ld (hl),a
rbt3:
        pop af
        inc a
        cp RB_N
        jr c,rbt1
        pop af
        ld (cur_slot),a
        ld hl,RB_SAV
        ld de,en_on
        ld bc,SL_LEN
        ldir
        pop iy
        pop ix
        jp rj_want              ; (F10f4) their pictures (msx/rbjob.inc)

; --- obj_1c $12400, a tick (o1c_tick: en_step's type tick; the robot in the working block): dying (+$16) state 4,
; nothing (hidden while td_08's explosion shows); else robot_states $12446 by +$38, then robot_random
x_o1c:
        ld a,(en_dead)
        or a
        jr z,o1c0
        ld a,4
        ld (en_act),a
        ld a,1
        ld (en_hid),a
        ret
o1c0:
        ld a,(en_act)
        cp 3
        jr z,o1c_walk
        cp 2
        jp z,o1c_open
        cp 5
        jp z,o1c_flame
        cp 6
        jp z,o1c_close
        or a
        ret nz
; 0 robot_init $12462: facing RoboCop's side (left when his x is below its x), +$3E 96, +$3C $205, state 3
        ld hl,(rx)
        ld de,(en_x)
        or a
        sbc hl,de
        ld a,0
        rla
        ld (en_face),a
        ld a,96
        ld (en_ticks),a
        ld hl,00205h
        ld (en_svx),hl
        ld a,3
        ld (en_act),a
        ld a,1                  ; (the pose 0)
        ld (en_frame),a
        ld hl,0
        ld (en_vx),hl
        jp o1c_fin
; 3 robot_walk $12708: turned at a wall (+$2D) or where no ground lies 16 px ahead (y + 1); +-2.0; +$3E - 2: at 0
; (or below 2 before) it opens; else on an even logic frame the pose toggles 0/1 ($127CE) and robot_face_in ($124A4)
; faces it into the view
o1c_walk:
        ld a,(en_nshot)
        or a
        jr nz,o1cw_t
        ld hl,(en_x)
        ld de,16
        ld a,(en_face)
        rra
        jr nc,o1cw1
        ld de,-16
o1cw1:
        add hl,de
        ld a,h                  ; (F10f3: the arcade's ground block map has a 7th block past the picture, x 1792-2047,
        cp 7                    ; block 01 as at x 256-511: the street, which the picture's 96 columns (to x 1791) lack;
        jr nz,o1cw1a            ; the same cells, x - 1536 = H 1: the robots walked on to x 1909 in walk1. Past 2047: none)
        ld h,1
o1cw1a:
        ld de,(en_y)
        inc de
        call gnd_probe
        or a
        jr nz,o1cw2
o1cw_t:
        xor a
        ld (en_nshot),a
        ld a,(en_face)
        xor 1
        ld (en_face),a
o1cw2:
        ld hl,00200h
        ld a,(en_face)
        rra
        jr nc,o1cw3
        ld hl,-00200h
o1cw3:
        ld (en_vx),hl
        ld a,(en_ticks)
        ld b,a
        sub 2
        ld (en_ticks),a
        jr z,o1cw_o
        ld a,b
        cp 2
        jr c,o1cw_o
        ld a,(RB_TK)
        rra
        jr c,o1c_fin            ; (an odd logic frame)
        ld a,(en_frame)         ; the pose 0/1
        xor 3
        ld (en_frame),a
        ld hl,(cam_x)           ; left past the camera + 240, right before the camera + 16 (the camera: cam_x + 256)
        ld de,256+240
        add hl,de
        ld de,(en_x)
        or a
        sbc hl,de
        jr nc,o1cw4
        ld a,1
        ld (en_face),a
        jr o1c_fin
o1cw4:
        ld hl,(cam_x)
        ld de,256+16
        add hl,de
        ex de,hl
        ld hl,(en_x)
        or a
        sbc hl,de
        jr nc,o1c_fin
        xor a
        ld (en_face),a
        jr o1c_fin
o1cw_o:
        ld a,2                  ; state 2: +$40 1, +$1C 0, +$1D 3, vx 0
        ld (en_act),a
        ld a,1
        ld (en_burst),a
        ld a,3
        ld (en_anim),a
        xor a
        ld (en_ph),a
        ld h,a
        ld l,a
        ld (en_vx),hl
; robot_random $124D6, every tick but in state 4: +$3C = $774B mod ((+$3C x $403) mod $774B)
o1c_fin:
        ld hl,(en_svx)
        ld b,h
        ld c,l
        ld a,10
o1cr1:
        add hl,hl
        call o1c_red
        dec a
        jr nz,o1cr1
        ld a,3
o1cr2:
        add hl,bc
        call o1c_red
        dec a
        jr nz,o1cr2
        ld a,h
        or l
        ret z                   ; (0: the seed kept; the 68000 would take its divide-by-zero trap: not modelled)
        ex de,hl
        ld hl,0
        ld bc,RB_M
        ld a,16
o1cr3:
        sla c
        rl b
        adc hl,hl
        or a
        sbc hl,de
        jr nc,o1cr4
        add hl,de
o1cr4:
        dec a
        jr nz,o1cr3
        ld (en_svx),hl
        ret
o1c_red:                        ; HL below 2 x RB_M: HL mod RB_M (DE spent)
        ld de,RB_M
        or a
        sbc hl,de
        ret nc
        add hl,de
        ret
; 2 robot_open $1251E: a step every 3 ticks through robot_open_poses; past the eighth, state 5 (robot_bomb and sound
; $14: msx/far27.asm dbm_new, BM1), the pose kept
o1c_open:
        ld hl,en_anim
        dec (hl)
        jr nz,o1co1
        ld (hl),3
        ld hl,en_ph
        inc (hl)
        ld a,(hl)
        cp 8
        jr c,o1co1
        ld (hl),7
        ld a,5                  ; +$1D 2, +$1C 7, +$1F 0, +$21 0
        ld (en_act),a
        ld a,2
        ld (en_anim),a
        xor a
        ld (en_f1e),a
        ld (en_fire),a
        ld a,FAR27_BANK         ; (BM1) robot_bomb and sound $14 (msx/far27.asm dbm_new)
        ld hl,dbm_new27
        call fx_far
        jp o1c_fin
o1co1:
        ld a,(en_ph)
        call o1c_pose
        jp o1c_fin
; 5 robot_flame $12618: +$21 up every 2 ticks; the flame's pose 9 + +$21 while below 4, then state 6
o1c_flame:
        ld hl,en_anim
        dec (hl)
        jr nz,o1cf1
        ld (hl),2
        ld hl,en_fire
        inc (hl)
o1cf1:
        ld a,(en_fire)
        cp 4
        jr nc,o1cf2
        add a,9
        ld (en_f1e),a
        jp o1c_fin
o1cf2:
        ld a,6
        ld (en_act),a
        ld a,3
        ld (en_anim),a
        xor a
        ld (en_f1e),a
        ld (en_fire),a
        jp o1c_fin
; 6 robot_close $12666: the opening backwards; at its end the second bomb's opening (+$40 was 1), else the walk:
; +$3E the random's low 7 bits (16 at least), the facing its bit 2
o1c_close:
        ld hl,en_anim
        dec (hl)
        jr nz,o1cc2
        ld (hl),3
        ld hl,en_ph
        ld a,(hl)
        dec (hl)
        or a
        jr nz,o1cc2
        ld (hl),a               ; (+$1C 0)
        inc a                   ; (the pose 0)
        ld (en_frame),a
        ld hl,en_burst
        ld a,(hl)
        dec (hl)
        or a
        jr z,o1cc1
        ld a,2                  ; open again, +$1D 3
        ld (en_act),a
        jp o1c_fin
o1cc1:
        ld a,(en_svx)
        and 07Fh
        cp 16
        jr nc,o1cc1a
        ld a,16
o1cc1a:
        ld (en_ticks),a
        and 4
        rrca
        rrca
        ld (en_face),a
        ld a,3
        ld (en_act),a
        xor a
        ld (en_anim),a
        jp o1c_fin
o1cc2:
        ld a,(en_ph)
        call o1c_pose
        jp o1c_fin
o1c_pose:                       ; A = +$1C: the pose robot_open_poses[A] ($12588) as en_frame
        ld e,a
        ld d,0
        ld hl,o1c_op
        add hl,de
        ld a,(hl)
        inc a
        ld (en_frame),a
        ret
o1c_op:
        db 2, 3, 4, 5, 6, 7, 7, 8
        include "rbjob.inc"     ; (F10f4) their drawing job
        endif
