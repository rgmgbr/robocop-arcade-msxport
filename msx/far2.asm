; msx/far2.asm: the second far bank (FAR2_BANK: tools/mkrom.py's second --far), mapped at A000h while
; its code runs, as msx/far.asm: the game's flow around the stage (docs/PORT_PLAN.md, "The game's
; flow"): PLAYER 1 READY? and the shutter's opening, the stage's end and the game over, then back to
; the title (msx/far3.asm's front) through restart (msx/game.asm). Its jump table first, in msx/equ.inc's order
; (mkrom checks it). The code that calls the sound's init (fx_restart) stays under B800h: with bank 3Fh
; at 9000h the MSX Pico+ answers B800h-BFFFh with the SCC's registers.
        include "main_labels.inc"
        org FAR_AT
        if CHEAT
j_cheat_keys: jp x_cheat_keys   ; (a cheat build: tools/mkrom.py --cheat)
        else
x_unused:    ret                 ; (FAR_AT: msx/far3.asm's front)
             nop
             nop
        endif
j_st_open:   jp x_st_open
j_flow_go:   jp x_flow_go
j_st_prep:   jp x_st_prep
j_demo_in:   jp x_demo_in
j_ed_clr:    jp x_ed_clr
j_scr_init:  jp screen_init
j_spr_init:  jp sprites_init
j_isr_copy:  jp x_isr_copy
j_game_init: jp x_game_init
j_pg_aim:    jp pg_aim_x
j_pg_ground: jp pg_ground_x
j_pg_air:    jp pg_air_x
j_camv_dec:  jp x_camv_decide
j_camv_app:  jp x_camv_apply
j_v_rows:    jp x_vrows
j_camv_rdy:  jp x_camv_ready
j_lift_tick: jp x_lift_tick
j_lift_go:   jp x_lift_go
j_kb_hit:    jp x_kb_hit         ; (msx/knock.asm, here since F4b-2: FAR's room went to the bike)
j_kb_tick:   jp x_kb_tick
j_cad_far:   jp x_cad_set        ; (P7: main's picture ticks, at the bank's end)
        include "camlocks.inc"  ; (the camera's locks by map: tools/mkrom.py)

        include "gameinit_far.asm"
        include "pground_far.asm"
        include "vscroll_far.asm"
        include "lift_far.asm"
        include "lifts.inc"     ; (the lifts by map: tools/mkrom.py)

; --- the stage's clear (msx/ed209.asm's phase 3, through msx/robocop.asm clear_far2), from the silence
; after ED-209 has gone: RoboCop's state 5 (he holsters his gun), the sounds, the shutter
x_ed_clr:                       ; on the arcade's time, whatever the ticks (an MSX2 runs some 20 a second
        ld a,(vbl_count)        ; here): clr_vt the VBLs since the silence, the events of ecl_tab in
        ld hl,clr_vl             ; turn (clr_ev the next)
        ld b,(hl)
        ld (hl),a
        sub b
        ld e,a
        ld d,0
        ld hl,(clr_vt)
        add hl,de
        ld (clr_vt),hl
        ld a,(r_state)          ; his holster's step (msx/robocop.asm st_end): a frame every 8 VBLs
        cp 5                    ; from VBL 7 (the arcade's 2784), $47 from VBL 127 on
        jr nz,ecl_ev
        ld de,7
        or a
        sbc hl,de
        jr c,ecl_ev
        srl h
        rr l
        srl h
        rr l
        srl h
        rr l
        ld a,h
        or a
        ld a,15
        jr nz,ecl_w
        ld a,l
        cp 15
        jr c,ecl_w
        ld a,15
ecl_w:
        ld (r_walk),a
ecl_ev:
        ld a,(clr_ev)
        ld l,a
        add a,a
        add a,l
        ld e,a
        ld d,0
        ld hl,ecl_tab
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        push hl
        ld hl,(clr_vt)
        or a
        sbc hl,de
        pop hl
        ret c                   ; (not yet)
        ld a,(hl)
        or a
        jr nz,ecl_s
        ld a,(r_state)          ; his state 5 from the ground only: in the air or knocked back he lands
        or a                    ; first
        ret nz
        call st_end_go
        jr ecl_n
ecl_s:
        cp 0FFh
        jr z,ecl_end
        call sfx
ecl_n:
        ld hl,clr_ev
        inc (hl)
        jr ecl_ev
ecl_end:
        ld a,FL_CLEAR
        ld (flow),a
        ld a,4
        ld (ED_PH),a
        ret
ecl_tab:                        ; the clear's events: the VBL after the silence (the arcade's frame 2777,
        dw 4                    ; control frames), then 0 his state 5, FFh the shutter, else a sound
        db 0                    ; (task_02; MAME, build/mame/player: his state 2781, the holster's
        dw 84                   ; frames from 2784, $4A 2861, $4C 2909, $3B 3001, the shutter 3331)
        db 04Ah
        dw 132
        db 04Ch
        dw 224
        db 03Bh
        dw 554
        db 0FFh

; --- back to the title (the stage's end, the game over): the chips silent, the line interrupt off, the
; display off, IM 1 (the BIOS's interrupt routine, as at power-on, while restart sets things up again)
fx_restart:
        xor a                   ; (the front's mode: the attract)
fx_restart_m:                   ; (A = the front's mode)
        ld (fx_tmode),a
        di
        ld a,SND_BANK
        call map8
        call snd_init
        ld a,SPR_BANK           ; (the SCC's registers away from B800h-BFFFh: the MSX Pico+)
        call map8
        ld a,006h               ; R#0: G4, no line interrupt
        out (VDP_CTRL),a
        ld a,080h+0
        out (VDP_CTRL),a
        ld a,022h               ; R#1: the display off, the VBL interrupt
        out (VDP_CTRL),a
        ld a,080h+1
        out (VDP_CTRL),a
        ld a,1                  ; S#1 read (a line interrupt pending: acknowledged; then S1_GAP turns, the
        out (VDP_CTRL),a        ; Hotbit's 21/29 us), S#0 too
        ld a,08Fh
        out (VDP_CTRL),a
        in a,(VDP_CTRL)
        ld b,S1_GAP
fxr1:
        djnz fxr1
        xor a
        out (VDP_CTRL),a
        ld a,08Fh
        out (VDP_CTRL),a
        in a,(VDP_CTRL)
        im 1
        ld a,(fx_tmode)
        add a,a
        ld b,a
        ld a,(cpu_r8)
        or b
        jp restart

; --- the stage's end and the game over (the main loop, flow set): never returns
x_flow_go:
        ld a,(flow)
        cp FL_OVER
        jp z,fg_over
        cp FL_DEMOGO
        jr nz,fgd1
        call fx_nospr           ; a press in the demo: a game at once (the front skips the attract)
        ld a,MQ_STOP
        ld (mus_q),a
        ld a,1
        jp fx_restart_m
fgd1:
        cp FL_DEMOEND           ; the demo over (its 1,024 ticks): as the arcade's ($36C6: sound $01 and
        jp z,fx_restart         ; the attract again at $1BC, MAME's frame 4321), black at once (fx_restart
fgd2:                           ; blanks the display and silences the sound), the attract from its start
        ld b,30                 ; the stage cleared (ED-209 gone): the jingle's end first, 30 VBLs at
fgd3:                           ; most (its PCM has the effects' one slot: at 60 Hz it still has 10
        ld a,(pcm_on)           ; VBLs to play at the arcade's shutter, where the arcade's own, the
        or a                    ; YM3812's, plays under the shutter's sound)
        jr z,fgd4
        push bc
        call fx_vbl
        pop bc
        djnz fgd3
fgd4:
        call fx_nospr           ; the shutter's closing with its sound ($30, the arcade's control frame
        ld a,030h               ; 3331), then black; the clear's points, then the next round
        call sfx
        call fx_close
        ld b,30
        call fx_waitn
        call stage_award
fg_next:                        ; the next round (round_table): a bonus round, the ending or a map not
        ld hl,st_round          ; converted yet passed over for now (the title after the last); a map
        inc (hl)                ; through restart, the score, lives and round carried (st_carry)
        ld a,(hl)
        cp 11
        jp nc,fx_restart
        call round_map
        cp 8
        jr nc,fg_next
        ld e,a                  ; (st_tab's columns 0: not converted yet)
        ld d,0
        ld hl,st_tab-ST_LEN
        ld b,ST_LEN
fgn1:
        add hl,de
        djnz fgn1
        ld a,(hl)
        or a
        jr z,fg_next
        ld hl,score
        ld de,st_carry
        ld bc,4
        ldir
        ld a,(lives)
        ld (de),a
        inc de
        ld a,(st_round)
        ld (de),a
        ld a,2                  ; (the front's mode 2: the next round)
        jp fx_restart_m

stage_award:                    ; the clear's points ($3BCC: maps 1-6 10,000, 20,000, 40,000, 30,000,
        ld a,(st_map)           ; 50,000, 60,000; map 7 none) into the score's 100,000s and 10,000s
        ld e,a                  ; (its second BCD byte; the highest digits first)
        ld d,0
        ld hl,award_tab-1
        add hl,de
        ld a,(hl)
        ld hl,score+1
        add a,(hl)
        daa
        ld (hl),a
        dec hl
        ld a,(hl)
        adc a,0
        daa
        ld (hl),a
        ret
award_tab:
        db 01h, 02h, 04h, 03h, 05h, 06h, 00h
fg_over:                        ; no life left. The arcade (one life, continues with coins) then shows
        ld a,4                  ; CONTINUE?, INSERT COIN and a count over the scene, and with no coin
        ld (mus_q),a            ; its attract; without coins here: his last frame held 2 s, the stage's
        ld b,120                ; shutter closing, the arcade's GAME OVER record (palette 0: green with
        call fx_waitn           ; its shadow) centred on black for 4 s, then the title
        call fx_nospr
        ld a,030h
        call sfx
        call fx_close           ; (the continue's tune, $3C, from the death's end: tune 4, 3 s)
        xor a                   ; the display unscrolled on page 0 (the VBL writes these: V9938 R#2
        ld (cur_b),a            ; and R#18, V9958 R#26 and R#27)
        ld a,(is9958)
        or a
        jr nz,z2fgo1
        ld a,01Fh
z2fgo1:
        ld (cur_a),a
        ld b,2
        call fx_waitn
        ld hl,tx_gameover
        ld de,VIEW_Y
        xor a
        call txt_draw
        ld b,240
        call fx_waitn
        jp fx_restart

; --- PLAYER 1 READY? and the shutter's opening. The arcade (build/mame/startfx, its frames from
; power-on with the coin at 200 and the start at 260): READY? shown 777-849, black, the stage's clock
; started with its sound $30 at 859 (time_init, $26E6), the shutter's lines 861-919, stage 1's tune
; at 922. x_st_prep (msx/game.asm, before isr_install: the display off, the BIOS's interrupt; the
; stage drawn in page 0, the V9938's next page not yet built): the picture kept in page 1, page 0
; black with the texts; the split's routine turns the display on once installed.
x_st_prep:
        ld a,(st_carry+5)       ; (the next round: the lives carried)
        or a
        ld a,(st_carry+4)
        jr nz,stp0
        ld a,LIVES
stp0:
        ld (lives),a
        xor a                   ; (the clock still: time_init has set it running)
        ld (t_run),a
        ld a,(is9958)           ; the VBL's registers before the first tick: V9938 R#2 page 0 and R#18 0
        or a                    ; (camera 0); V9958 R#26 and R#27 0 (cur_a, cur_b as zeroed)
        jr nz,sto1
        ld a,01Fh
        ld (cur_a),a
sto1:
        ld hl,VIEW_Y            ; the picture (page 0's lines VIEW_Y on: the play field and the strip)
        ld de,256+VIEW_Y        ; into page 1, the shutter's source; page 0's black
        ld b,212
        call fx_hmmm
        ld de,VIEW_Y
        ld bc,212*256+011h
        call fx_hmmv
        call vdp_wait
        ld a,(demo)             ; (the demo: no READY?)
        or a
        ret nz
        ld hl,tx_player1
        ld de,VIEW_Y
        xor a
        call txt_draw
        ld hl,tx_ready
        ld de,VIEW_Y
        xor a
        jp txt_draw
x_st_open:                      ; (after isr_install: READY? on screen)
        ld a,(demo)             ; (the arcade's demo: $30 23 frames after its start, no READY?)
        or a
        ld b,23
        jr nz,sto_d
        ld b,73
        call fx_waitn
        ld de,VIEW_Y+90         ; the texts away (lines 90-113)
        ld bc,24*256+011h
        call fx_hmmv
        ld b,9
sto_d:
        call fx_waitn
        ld a,030h
        call sfx
        ld a,(demo)             ; (the clock runs; the arcade's demo keeps it at 3:00: MAME's frames
        xor 1                   ; 2280-4310)
        ld (t_run),a
        ld b,2
        call fx_waitn
        call fx_open
        ld b,3
        call fx_waitn
        ld a,(st_tune)          ; the map's tune (stage 1's $33, the MSX's 1; the demo's too)
        ld (mus_q),a
        ld hl,demo_script       ; (the demo's inputs from its first tick)
        ld (fx_line),hl
        xor a
        ld (fx_wait),a
        ld (fx_tmode),a
        ld a,(is9958)           ; V9958: the ring's columns 16-17 (page 1, x 0-31) drawn again
        or a
        ret z
        ld c,16
so1:
        push bc
        ld a,c
        call v58_target
        pop bc
        push bc
        ld a,c
        call col_now
        pop bc
        inc c
        ld a,c
        cp 18
        jr c,so1
        ret

; --- the attract's demo (the arcade's frames 2193-4321: stage 1 with its recorded inputs, its music):
; the tick's inputs from demo_script, the arcade's own stream ($372B8, read by its $196C; ticks, the
; inputs as joy: right 8, left 4, up 1, down 2, attack 10h, jump 20h; 0 ends) for its 1,024 ticks
; ($FFB538). As the arcade's: the clock stays at 3:00 (x_st_open) and nothing scores (score_add).
; RoboCop takes no loss (robo_loss: the port's enemies are not all the arcade's, his path would
; differ). A real attack or jump: a game at once.
x_demo_in:
        ld a,(joy_new)
        and 030h
        jr z,din1
        ld a,FL_DEMOGO
        ld (flow),a
        ret
din1:
        ld hl,(fx_line)
        ld a,(fx_wait)
        or a
        jr nz,din2
        ld a,(hl)
        or a
        jr z,din_end
        inc hl
        ld b,(hl)
        inc hl
        ld (fx_line),hl
        ld hl,fx_src
        ld (hl),b
din2:
        dec a
        ld (fx_wait),a
        ld a,(fx_src)
        ld b,a
        ld a,(fx_tmode)         ; (the script's last tick: its new presses)
        cpl
        and b
        ld (joy_new),a
        ld a,b
        ld (joy),a
        ld (fx_tmode),a
        ret
din_end:
        ld a,FL_DEMOEND
        ld (flow),a
        ret

; --- the shutter (MAME, frame by frame): its opening reveals every other line from the screen's
; centre out, 4 a side the first frame and 2 more each frame after, then after a frame the lines in
; between the same way; its closing takes the lines in between away from the edges in, 2 a side a
; frame, then the others the same way. Here the centre is the 212 lines' (105.5); a line A above it
; and 211 - A below. The opening copies page 1's lines (x_st_open's copy) into page 0; the closing
; fills both pages' (the V9938's two, the V9958's ring) with black.
fx_open:
        ld c,105
        call fo_phase
        call fx_vbl
        ld c,104
fo_phase:                       ; C = the set's line above the centre (then 2 less each)
        ld a,c
        ld (fx_line),a
        ld a,4
        ld (fx_wait),a
fop1:
        call fx_vbl
        ld a,(fx_wait)
        ld b,a
fop2:
        ld a,(fx_line)
        cp 212
        ret nc                  ; (past line 0)
        push bc
        push af
        call fo_cp
        pop af
        cpl
        sub 44                  ; (211 - A)
        call fo_cp
        pop bc
        ld a,(fx_line)
        sub 2
        ld (fx_line),a
        djnz fop2
        ld a,2
        ld (fx_wait),a
        jr fop1
fo_cp:                          ; A = a line: page 1's into page 0
        ld e,a
        ld d,0
        ld hl,VIEW_Y
        add hl,de
        ex de,hl
        ld hl,256
        add hl,de
        ld b,1
        jp fx_hmmm

fx_close:
        ld c,104
        call fc_phase
        ld c,105
fc_phase:                       ; C = the set's line above the centre (the last to go; from C mod 2 up)
        ld a,c
        ld (fx_src),a
        and 1
        ld (fx_line),a
fcp1:
        call fx_vbl
        ld b,2
fcp2:
        push bc
        ld a,(fx_line)
        push af
        call fc_line
        pop af
        cpl
        sub 44
        call fc_line
        pop bc
        ld a,(fx_src)
        ld c,a
        ld a,(fx_line)
        cp c
        ret z
        add a,2
        ld (fx_line),a
        djnz fcp2
        jr fcp1
fc_line:                        ; A = a line: black in pages 0 and 1
        ld e,a
        ld d,0
        ld hl,VIEW_Y
        add hl,de
        ex de,hl
        push de
        ld bc,1*256+011h
        call fx_hmmv
        pop de
        inc d
        ld bc,1*256+011h
        jp fx_hmmv

fx_nospr:                       ; no sprite shown: both sets' first attribute y 216 (the tick has stopped)
        ld hl,02E00h            ; (1EE00h)
        call fns1
        ld hl,02A00h            ; (1EA00h)
fns1:                           ; (vram_ati: the split's interrupt not held, F4b-1)
        ld a,7
        call vram_ati
        ld a,216
        out (VDP_DATA),a
        ret

; --- helpers
fx_vbl:                         ; the next VBL (the interrupt routine counts them); the V9938's bands
        ld a,(vbl_count)        ; of a long command go on meanwhile (vdp_busy)
        ld c,a
fv1:
        push bc
        call vdp_busy
        pop bc
        ld a,(vbl_count)
        cp c
        jr z,fv1
        ret
fx_waitn:                       ; B VBLs (0: 256)
        push bc
        call fx_vbl
        pop bc
        djnz fx_waitn
        ret

fx_hmmv:                        ; HMMV 256 x B lines of the byte C at page line DE (both pixels C's)
        push bc
        push de
        call fx_clr
        pop de
        pop bc
        ld (fx_cmd+6),de        ; DY
        ld a,b
        ld (fx_cmd+10),a        ; NY
        ld a,c
        ld (fx_cmd+12),a        ; CLR
        ld a,0C0h
        jr fx_go
fx_hmmm:                        ; HMMM 256 x B lines from page line HL to page line DE
        push bc
        push de
        push hl
        call fx_clr
        pop hl
        ld (fx_cmd+2),hl        ; SY
        pop de
        ld (fx_cmd+6),de        ; DY
        pop bc
        ld a,b
        ld (fx_cmd+10),a        ; NY
        ld a,0D0h
fx_go:
        ld (fx_cmd+14),a
        ld a,1
        ld (fx_cmd+9),a         ; NX = 256
        ld hl,fx_cmd
        jp vdp_cmd
fx_clr:
        ld hl,fx_cmd
        ld b,15
fcl1:
        ld (hl),0
        inc hl
        djnz fcl1
        ret

; HL -> a text record (front.inc, tools/msxfront.py: x / 2, its line, its width in bytes, 8 rows);
; DE = the page line of its line 0 (0-1023); A = 0 written as it is, 1 its 0 nibbles keep the picture
; (each row read into TXT_BUF, merged, written back: the game over's text over the scene; the buffer
; is the map's RAM, the stage over by then, or the title's)
txt_draw:
        ld (fx_tmode),a
        ld c,(hl)               ; C = x / 2
        inc hl
        ld a,(hl)
        inc hl
        ld b,(hl)               ; B = the width
        inc hl
        push hl
        ld l,a
        ld h,0
        add hl,de
        ex de,hl                ; DE = the page line
        pop hl
        ld a,8
td1:
        push af
        push bc
        push de
        push hl
        call td_row
        pop hl
        pop de
        pop bc
        ld a,l
        add a,b
        ld l,a
        jr nc,td2
        inc h
td2:
        inc de
        pop af
        dec a
        jr nz,td1
        ret
td_row:                         ; DE = the page line, C = x / 2, B = the width, HL -> the row's bytes
        push hl
        call line_addr          ; A, HL: the VRAM address
        ld (fx_addr),hl
        ld (fx_addr+2),a
        ld a,(fx_tmode)
        or a
        jr z,tdr_w
        push bc
        ld a,(fx_addr+2)
        di
        out (VDP_CTRL),a        ; the reading address (the interrupts off for each pair only: msx/vdp.asm
        ld a,08Eh               ; vram_ati)
        out (VDP_CTRL),a
        ei
        ld a,l
        di
        out (VDP_CTRL),a
        ld a,h
        and 03Fh
        out (VDP_CTRL),a
        ei
        ld hl,TXT_BUF
        ld c,VDP_DATA
        inir
        pop bc
        pop hl                  ; HL -> the text, DE -> the buffer
        push bc
        ld de,TXT_BUF
tm1:
        ld a,(hl)
        or a
        jr z,tm4                ; (both pixels the picture's)
        ld c,a
        push bc
        ld a,(de)
        ld b,a
        ld a,c
        and 0F0h
        jr nz,tm2
        ld a,b
        and 0F0h
        or c
        ld c,a
tm2:
        ld a,c
        and 00Fh
        jr nz,tm3
        ld a,b
        and 00Fh
        or c
        ld c,a
tm3:
        ld a,c
        ld (de),a
        pop bc
tm4:
        inc hl
        inc de
        djnz tm1
        pop bc
        ld hl,TXT_BUF
        push hl
tdr_w:
        ld hl,(fx_addr)
        ld a,(fx_addr+2)
        call vram_ati
        pop hl
        ld c,VDP_DATA
        otir
        ret
line_addr:                      ; DE = a page line (0-1023), C = x / 2 -> A = A16-A14, HL = A13-A0
        ld a,e                  ; (BC, DE kept)
        and 07Fh
        srl a                   ; (E bit 0 into the carry)
        ld h,a
        ld a,0
        rra
        or c
        ld l,a
        ld a,d
        add a,a
        bit 7,e
        ret z
        inc a
        ret

        include "flow.inc"
        include "demo.inc"
        include "scrinit_far.asm"
        include "sprinit_far.asm"
        include "isrfar.asm"
        include "knock.asm"

        if CHEAT
; --- a cheat build (tools/mkrom.py --cheat, robocop2's CHEAT for play tests): once a tick (msx/input.asm
; read_input through cheat_far), keyboard row 7: F5 the map's end at once (the music stopped, FL_CLEAR:
; x_flow_go's shutter, the clear's points and the next round, as at a stage's clear; the title after
; the last map), F4 the energy full. F5 acts once a press: armed (ck_arm) once seen up, from the
; round's start on (restart zeroes the RAM), so a key still held through the shutter skips one map.
; In a game only (st_map set): the front reads the inputs too (msx/far3.asm fr_wait), and there F5
; would stop the title's tune and carry FL_CLEAR into the game.
x_cheat_keys:
        ld a,(st_map)
        or a
        ret z
        ld a,7
        call kb_row             ; (0: pressed) bit 0 F4, bit 1 F5
        bit 0,a
        jr nz,xck1
        ld c,a
        ld a,ENERGY
        ld (r_energy),a
        ld a,c
xck1:
        ld hl,ck_arm
        bit 1,a
        jr z,xck2
        ld (hl),1               ; (F5 up: armed)
        ret
xck2:
        ld a,(hl)
        or a
        ret z
        ld (hl),0
        ld a,(demo)             ; (none in the attract's demo, nor once an end is asked: a game over
        ld c,a                  ; stays one)
        ld a,(flow)
        or c
        ret nz
        ld a,MQ_STOP            ; (the music and the effects silent at once, as at a map's end: msx/frame.asm
        ld (mus_q),a            ; map_end; then the shutter's sound $30 is never refused for a voice)
        ld a,1
        call sfx
        ld a,FL_CLEAR
        ld (flow),a
        ret
        endif

; --- P7 (docs/FULL_PORT_PLAN.md 8.4, robocop2's D2): a picture's ticks, from main's wait_tick: A = the
; VBLs the last picture took (2 on; a tick is 2 VBLs at 50 and 60 Hz, the odd one lost as ever). tk_left
; = 1 under 4 VBLs; 2 from 4 (after a picture of 2-3 ticks, from CAD_DOWN); CAD_MAX (3) from CAD_ADAPT
; VBLs at 60 Hz and a VBL less at 50 Hz (the same 133-140 ms), but CAD_ONE (2) in map 1 (robocop2's
; level-1 rule); tools/mkrom.py --cad MAX,ADAPT,DOWN,ONE. The burst's latches cleared: the muzzle flash
; held for its picture (r_flh, msx/robosprites.asm), the enemies' hit flashes (DR_FLASH, ORed by
; msx/budget.asm en_prep). CAD 1,8,5,1 runs a tick a picture through this code (the control build).
x_cad_set:
        ld c,a
        ld b,1
        ld hl,tk_n
        ld a,(hl)
        ld (hl),0
        cp 2
        ld a,c
        jr c,cs_one
        cp CAD_DOWN             ; (the last picture ran 2-3 ticks)
        jr cs_two
cs_one:
        cp 4                    ; (it ran 1)
cs_two:
        jr c,cs_set
        if CAD_MAX > 1
        inc b
        if CAD_MAX > 2
        if CAD_ONE < 3
        ld a,(st_one)           ; (map 1)
        or a
        jr nz,cs_set
        endif
        ld e,CAD_ADAPT
        ld a,(RG9SAV)           ; (bit 1: a 50 Hz VDP, as msx/hud.asm t_second)
        and 2
        jr z,cs_60
        dec e
cs_60:
        ld a,c
        cp e
        jr c,cs_set
        inc b
        endif
        endif
cs_set:
        ld a,b
        ld (tk_left),a
        xor a
        ld (r_flh),a
        ld (db_blk+DR_FLASH),a
        ld (db_blk+DB_LEN+DR_FLASH),a
        ret
