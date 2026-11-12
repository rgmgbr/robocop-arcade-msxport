; msx/gameinit_far.asm (included by msx/far2.asm right after its jump table: run from FAR2_BANK at
; A000h): the game's set-up after the front, and the once-a-game routines it calls. They moved here
; from the fixed code (game.asm's init, tiles.asm, robocop.asm, scroll.asm, hud.asm, props.asm,
; isr.asm, field.asm, vdp.asm) for its room: step F1 of docs/FULL_PORT_PLAN.md. Everything this calls
; maps only 8000h (map_load and fo_init too, since they moved), or this bank again: nothing pulls
; A000h from under it. Kept first in the bank: while snd_init has bank 3Fh at 8000h, the MSX Pico+
; answers B800h-BFFFh with the SCC's registers, so the code that runs then must sit below B800h.

x_game_init:                    ; (msx/game.asm, after the front; the display off, IM 1) the game's
        ld a,(st_carry+5)       ; set-up, then READY? and the shutter's opening (st_open): the round
        or a                    ; (the next one, carried by restart; else the first), its map's values
        jr nz,gi_r              ; (st_*)
        inc a
gi_r:
        ld (st_round),a
        call round_map
        call stage_set
        call screen_init
        call tc_init            ; (the tile cache: tiles come in as the scroll wants them)
        call map_load
        ld a,RAM2_BANK          ; the code run from RAM (msx/ram2.asm)
        call map8
        ld hl,08000h
        ld de,RAM2_AT
        ld bc,RAM2_END-RAM2_AT
        ldir
        call cr_init
        ld a,(st_one)           ; (the crates: map 1's stacks; none in the other maps)
        or a
        jr nz,gi_cr
        ld hl,cr_st
        ld b,4                  ; (the arrays' 4 stacks)
gi_c1:
        ld (hl),a
        inc hl
        djnz gi_c1
        ld hl,cr_sh
        ld b,4                  ; (the arrays' 4 stacks)
gi_c2:
        ld (hl),a
        inc hl
        djnz gi_c2
gi_cr:
        call sprites_init       ; (the sprite tables: msx/sprinit_far.asm)
        ld hl,cmd_tile0
        ld de,cmd_t
        ld bc,15
        ldir
        ld hl,0
        ld (cam_x),hl
        xor a
        ld (show_pending),a
        ld (flip_wait),a
        ld (cam_rem),a
        ld (cam_step),a
        ld (pal_pending),a
        ld a,GRADE0             ; the palette screen_init wrote
        ld (grade),a
        ld a,CJ_END
        ld (cj_row),a
        call robo_init
        ld a,(is9958)
        or a
        jr z,gi38
        call v58_start
        jr gi_go
gi38:
        call v38_start
gi_go:
        call hud_init
        call an_init
        call fo_init            ; (the play-field objects: their atlas into VRAM)
        ld hl,ED_PH             ; (ED-209 not yet, nor the crates' explosion: msx/ed209.asm, msx/boom.asm;
        ld de,ED_PH+1           ; their bytes, ERAM_END to RAM2_AT, held power-on RAM's FFh)
        ld bc,RAM2_AT-ERAM_END-1
        ld (hl),0
        ldir
        ld a,SND_BANK           ; the sound: the chips silent (msx/sound.asm), stage 1's tune ($33)
        call map8
        call snd_init
        ld a,SPR_BANK           ; (the SCC off again: with 3Fh at 9000h the MSX Pico+ answers B800h-BFFFh
        call map8               ; with the SCC's registers; test41 did not start on the SX-2)
        if $ > 0B800h
        error "msx/gameinit_far.asm: snd_init's call past B7FFh (the MSX Pico+'s SCC window)"
        endif
        call x_st_prep          ; the picture into page 1, page 0 black with PLAYER 1 READY? (the
        call isr_install        ; display still off: the split turns it on, msx/isrfar.asm)
        ld a,(cpu_r8)           ; (the R800's split routine, isr8_rom, has no display-off band to end:
        or a                    ; the display on here; up to test64 the turbo R's game ran unseen, the
        ld bc,06201h            ; screen black after the intro)
        call nz,wrreg
        jp x_st_open            ; READY?'s time, the shutter's opening, the tune

cmd_tile0:                      ; HMMM 16x16 (SX, SY, DX, DY filled in): cmd_t's start (msx/vdp.asm)
        db 0,0,0,0, 0,0,0,0, 16,0, 16,0, 0, 0, 0D0h

; --- the rounds (round_table $3EE2): A = a round (1-10): A = its map (FFh a bonus round, 8 the ending)
round_map:
        ld e,a
        ld d,0
        ld hl,round_tab-1
        add hl,de
        ld a,(hl)
        ret
round_tab:
        db 1, 2, 0FFh, 4, 3, 0FFh, 5, 6, 7, 8

; --- the map's values (msx/ram.inc st_cols to st_one) from its st_tab entry: A = the map (1-7)
stage_set:
        ld (st_map),a
        dec a
        ld l,a
        ld h,0
        ld e,l
        ld d,h
        add hl,hl               ; x 14 (ST_LEN)
        add hl,de
        add hl,hl
        add hl,de
        add hl,hl
        ld de,st_tab
        add hl,de
        ld de,st_cols
        ld bc,ST_LEN
        ldir
        ld a,(st_map)           ; its tile strips' table (E1, docs/ROM_BUDGET.md: strips.inc)
        dec a
        add a,a
        ld l,a
        ld h,0
        ld de,st_stab
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        or h
        ret z                   ; (none: a map not converted, its round passed over)
        ld de,st_strips
        ld bc,64
        ldir
        ret
st_tab:                         ; by map: columns (0: not converted yet, its round passed over); a row's
        db MAP_COLS             ; bytes in MAPRAM; the camera's last x; the spawner's end; the tiles', the
        dw MAP_COLS*2, MAP_COLS*16-256, 256+16*MAP_COLS       ; map's, the spawn list's banks; the
        db 0, MAP_BANK, SPN_BANK, SPAWN_N, 1, 3, 1    ; records; the tune; the minutes; map 1 (the
ST_LEN:     equ 14                                    ; first: spare)
        include "stages.inc"    ; (maps 2-7: tools/mkrom.py --map)
        include "strips.inc"    ; (each map's tile strips: tools/mkrom.py, E1)

; --- the tile cache (msx/tiles.asm)
tc_init:                        ; no tile in any slot
        ld hl,tc_slot
        ld de,tc_slot+1
        ld bc,TC_TILES-1
        ld (hl),0FFh
        ldir
        ld hl,tc_tile
        ld de,tc_tile+1
        ld bc,2*TC_SLOTS-1
        ld (hl),0FFh
        ldir
        ld hl,tc_ref
        ld de,tc_ref+1
        ld bc,TC_SLOTS-1
        ld (hl),0
        ldir
        xor a
        ld (tc_hand),a
        ret

; --- the map (msx/vdp.asm): the stage's map into MAPRAM, from its bank at 8000h (the blob fits one
; bank: stage 1's 96 columns of 16 words, 3 KiB), then the V9958's own cells
map_load:
        if MAP_COLS*32 > 8192
        error "msx/gameinit_far.asm: the map over one bank (map_load reads it at 8000h)"
        endif
        ld a,(st_mbank)
        call map8
        ld hl,(st_cols2)        ; (16 rows of 2 x columns bytes)
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld b,h
        ld c,l
        ld hl,08000h
        ld de,MAPRAM
        ldir
        ld a,(st_one)           ; the V9958's own cells (tools/msxlevel.py's .v58: stage 1's police car 8
        or a                    ; pixels on, its light clear of the 8 masked pixels): map 1's
        ret z
        ld a,(is9958)
        or a
        ret z
        ld hl,map58
        ld b,(hl)
        inc hl
        ld a,b
        or a
        ret z
ml1:
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        push hl
        ld hl,MAPRAM
        add hl,de
        ex de,hl                ; DE -> the cell in MAPRAM
        pop hl
        ld a,(hl)
        ld (de),a
        inc hl
        inc de
        ld a,(hl)
        ld (de),a
        inc hl
        djnz ml1
        ret

; --- RoboCop (msx/robocop.asm)
robo_init:                      ; (init, once) his starting values: init has zeroed the RAM first
                               ; (C000h-F37Fh), so only those that are not 0
        ld hl,384               ; logged at control (docs/ARCADE_ANALYSIS.md)
        ld (rx),hl
        ld hl,FLOOR_Y
        ld (ry),hl
        ld a,ENERGY
        ld (r_energy),a
        ld a,0FFh
        if TAGSPR
        ld (tag_e),a            ; (a test build's tag shows it at the first tick)
        endif
        ld (shots),a            ; (the shots free)
        ld (shots+SHOT_LEN),a
        ld (shots+2*SHOT_LEN),a
        ld a,2
        ld (r_aim),a
        ld a,8
        ld (r_dir),a
        ld a,(st_one)           ; (the other maps: his gun out from the start, as the arcade's RoboCop
        or a                    ; comes from map 1 with it; its draw's end: msx/shots.asm)
        ret nz
        inc a
        ld (r_gun),a
        ld a,4
        ld (r_walk),a
        ret

; --- the play field's first screen (msx/scroll.asm): V9958, the ring
v58_start:
        ld bc,03F02h            ; R#2: page 1 (an odd page, for SP2)
        call wrreg
        ld bc,00319h            ; R#25: SP2 + MSK
        call wrreg
        xor a
        ld (col_lo),a
        ld c,0
v58s1:
        push bc
        ld a,c
        call v58_target
        ld a,c
        call col_now
        pop bc
        inc c
        ld a,c
        cp 18
        jr c,v58s1
        ld a,17
        ld (col_hi),a
        ret

; V9938: two pages, R#18 and the page builds
v38_start:
        xor a
        ld (d_page),a
        ld hl,0
        ld (d_base),hl
        ld (cj_page),a
        ld c,0
v38s1:
        push bc
        ld a,c
        rlca
        rlca
        rlca
        rlca
        ld (cj_x),a
        ld a,c
        call col_now
        pop bc
        inc c
        ld a,c
        cp 16
        jr c,v38s1
        ld a,1
        ld (b_dir),a
        ld hl,16
        ld (b_base),hl
        ld a,1
        ld (b_state),a
        ret

; --- the HUD (msx/hud.asm)
hud_init:                       ; the strip black (colour 1) in pages 0 and 1, the time, the score,
        ld hl,cmd_hudv          ; then every cell drawn
        call vdp_cmd
        ld hl,cmd_hudv+15
        call vdp_cmd
        call vdp_wait
        call time_init
        ld hl,st_carry          ; the score: the next round's, carried (st_carry 0 in a new game)
        ld de,score
        ld bc,4
        ldir
        xor a
        ld (b_on),a
        ld (b_demo),a
        ld a,64
        ld (b_hp),a
        ld a,8
        ld (b_step),a
        ld a,010h
        ld (k4_old),a
        ld hl,h_shown
        ld b,32
hi1:
        ld (hl),0FFh
        inc hl
        djnz hi1
        ld a,0FFh
        ld (h_e),a              ; (a value no tick reads: the first row is made)
        jp hud_update
cmd_hudv:                       ; HMMV 256 x HUD_STRIP of colour 1 at the strip, page 0 then page 1
        db 0,0,0,0, 0,0,HUD_Y,0, 0,1, HUD_STRIP,0, 011h, 0, 0C0h
        db 0,0,0,0, 0,0,HUD_Y,1, 0,1, HUD_STRIP,0, 011h, 0, 0C0h

; --- the props' animated cell (msx/props.asm)
an_init:
        ld a,AN_TICKS
        ld (an_tick),a
        xor a
        ld (an_phase),a
        if AN_ON
        ld hl,an_data38         ; each VDP's bytes (the V9958's car 8 pixels on)
        ld a,AN_B0_38
        ld c,a
        ld a,(is9958)
        or a
        jr z,ani1
        ld hl,an_data58
        ld c,AN_B0_58
ani1:
        ld (an_dat),hl
        ld a,c
        ld (an_b0),a
        endif
        ret

; --- the play-field objects' atlas (msx/field.asm): into VRAM from the blob FLD, 128 bytes a line,
; a bank of 64 lines at 8000h at a time (this code runs at A000h)
fo_init:
        if FIELD_LINES > 128
        error "msx/gameinit_far.asm: the field's atlas over two banks"
        endif
        ld a,FLD_BANK
        call map8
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
        bit 5,h                 ; (HL at A000h: the bank's 64 lines sent, the next bank at 8000h)
        jr z,foi0
        ld a,FLD_BANK+1
        call map8
        ld hl,08000h
foi0:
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

; --- the interrupts (msx/isr.asm)
isr_install:                    ; IM 2: the split's line interrupt and the VBL, both ours (the BIOS's
        ld hl,IM2_TAB           ; interrupt routine no longer runs: no H.TIMI, NEWKEY, JIFFY)
        ld de,IM2_TAB+1
        ld bc,256
        ld (hl),IM2_VEC
        ldir
        call x_isr_copy         ; the CPU's routine into RAM (msx/isrfar.asm, this bank)
        ld hl,ISR_RAM           ; (the split's routine's first bytes: msx/sound.asm puts them back when
        ld de,isr_head          ; the line interrupt is the split's again)
        ld bc,3
        ldir
        ld a,(is9958)           ; the split's writes: the strip's scroll and mask, R#16 = 8, then the
        or a                    ; HUD's colours 8-15 (tools/msxhud.py)
        ld hl,split_38
        jr z,isi1
        ld hl,split_58
isi1:
        ld de,split_list
        ld bc,8
        ldir
        ld hl,hud_pal
        ld bc,16
        ldir
        di
        ld a,IM2_TAB/256
        ld i,a
        im 2
        ld a,(cpu_r8)
        or a
        ld a,SPLIT_R19Z
        jr z,isi2
        ld a,SPLIT_R19E
isi2:
        out (VDP_CTRL),a
        ld a,080h+19
        out (VDP_CTRL),a        ; R#19: FH at the end of display line 197 (the R800's: 195)
        ld a,016h
        out (VDP_CTRL),a
        ld a,080h+0
        out (VDP_CTRL),a        ; R#0: G4, IE1 (the line interrupt)
        ei
        ret
split_38:                       ; V9938: R#18 0 (three times, the V9958's list being longer), R#16 = 8
        db 0,080h+18, 0,080h+18, 0,080h+18, 8,080h+16
split_58:                       ; V9958: R#26 0, R#27 0 (page 0 from x 0), R#25 SP2 and MSK (its left
        db 0,080h+26, 0,080h+27, 3,080h+25, 8,080h+16   ; 8 px masked as the play field's: hud_cell)
