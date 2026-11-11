; msx/far2.asm: the second far bank (FAR2_BANK: tools/mkrom.py's second --far), mapped at A000h while
; its code runs, as msx/far.asm: the game's flow around the stage (docs/PORT_PLAN.md, "The game's
; flow"): the title, PLAYER 1 READY? and the shutter's opening, the stage's end and the game over,
; then back to the title through restart (msx/game.asm). Its jump table first, in msx/equ.inc's order
; (mkrom checks it). The code that calls the sound's init (fx_restart) stays under B800h: with bank 3Fh
; at 9000h the MSX Pico+ answers B800h-BFFFh with the SCC's registers.
        include "main_labels.inc"
        org FAR_AT
j_front:     jp x_front
j_st_open:   jp x_st_open
j_flow_go:   jp x_flow_go
j_st_prep:   jp x_st_prep

; --- back to the title (the stage's end, the game over): the chips silent, the line interrupt off, the
; display off, IM 1 (the BIOS's interrupt routine, as at power-on, while restart sets things up again)
fx_restart:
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
        ld a,1                  ; S#1 read (a line interrupt pending: acknowledged), S#0 too
        out (VDP_CTRL),a
        ld a,08Fh
        out (VDP_CTRL),a
        in a,(VDP_CTRL)
        xor a
        out (VDP_CTRL),a
        ld a,08Fh
        out (VDP_CTRL),a
        in a,(VDP_CTRL)
        im 1
        ld a,(cpu_r8)
        jp restart

; --- the stage's end and the game over (the main loop, flow set): never returns
x_flow_go:
        ld a,(flow)
        cp FL_OVER
        jr z,fg_over
        call fx_nospr           ; the stage cleared (ED-209 gone, its jingle played): the shutter's
        ld a,030h               ; closing with its sound ($30, the arcade's control frame 3331), then
        call sfx                ; black; stage 2 is not ported: the title again
        call fx_close
        ld b,30
        call fx_waitn
        jp fx_restart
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
        ld a,LIVES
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
        ld hl,tx_player1
        ld de,VIEW_Y
        xor a
        call txt_draw
        ld hl,tx_ready
        ld de,VIEW_Y
        xor a
        jp txt_draw
x_st_open:                      ; (after isr_install: READY? on screen)
        ld b,73
        call fx_waitn
        ld de,VIEW_Y+90         ; the texts away (lines 90-113)
        ld bc,24*256+011h
        call fx_hmmv
        ld b,9
        call fx_waitn
        ld a,030h
        call sfx
        ld a,1                  ; (the clock runs)
        ld (t_run),a
        ld b,2
        call fx_waitn
        call fx_open
        ld b,3
        call fx_waitn
        ld a,1                  ; stage 1's tune ($33)
        ld (mus_q),a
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
        ld hl,03A00h            ; (1FA00h)
        call fns1
        ld hl,02A00h            ; (1EA00h)
fns1:
        di
        ld a,7
        call vram_at
        ld a,216
        out (VDP_DATA),a
        ei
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
        out (VDP_CTRL),a        ; the reading address
        ld a,08Eh
        out (VDP_CTRL),a
        ld a,l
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
        di
        call vram_at
        ei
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

; --- the title (restart, before the stage's set-up: the RAM zeroed, IM 1): SCREEN 5, the arcade's
; title screen (its attract's frame 1840: tools/msxfront.py) with PUSH START BUTTON! (the arcade's
; record with a credit, row 21) blinking; attack or jump starts. Returns with the display off, IM 1
; and the variables it used zeroed.
x_front:
        di
        ld a,SND_BANK           ; the sound's state and chips (the intro story's tune; under B800h here:
        call map8               ; the MSX Pico+ rule)
        call snd_init
        ld a,SPR_BANK
        call map8
        ld a,03Fh               ; (the front's routine writes R#2 from FR_R2 at each VBL: page 1 first)
        ld (FR_R2),a
        ld hl,fr_regs
fr1:
        ld a,(hl)
        cp 0FFh
        jr z,fr2
        out (VDP_CTRL),a
        inc hl
        ld a,(hl)
        out (VDP_CTRL),a
        inc hl
        jr fr1
fr2:
        ld a,(RG9SAV)
        or 080h                 ; 212 lines, the machine's own 50/60 Hz
        out (VDP_CTRL),a
        ld a,080h+9
        out (VDP_CTRL),a
        xor a
        out (VDP_CTRL),a
        ld a,080h+16
        out (VDP_CTRL),a        ; R#16 = 0
        ld b,32
fr3:
        xor a                   ; (the palette black)
        out (VDP_PAL),a
        djnz fr3
        ei
        ld de,0                 ; pages 0 and 1 black
        ld bc,0*256+000h        ; (256 lines)
        call fx_hmmv
        ld de,256
        ld bc,0*256+000h
        call fx_hmmv
        call vdp_wait
        call fr_title           ; (the title into page 0, the port's credit under it)
        ld hl,tx_port1
        ld de,0
        ld a,1
        call txt_draw
        ld hl,tx_port2
        ld de,0
        ld a,1
        call txt_draw
        call fr_spic            ; (the story's pictures into pages 2 and 3)
        call fr_isr             ; the VBL's routine (its count, the music's player)
        ld bc,06201h
        call wrreg              ; the display on
fr_cycle:                       ; the attract (the arcade's from its frame 706): PRIME DIRECTIVES typed on
        ld hl,pd_pal            ; page 1, its cursor blinking, then the title on page 0 about 9 s with
        call fs_pal             ; PUSH START BUTTON! blinking; again. Attack or jump starts at any time
        ld hl,pd_glyph
        ld (STY_GT),hl
        ld a,1
        ld (STY_PAGE),a
        ld hl,pd_text
        call pd_type
        jr nz,fr_go
        ld b,13
fc_blink:
        push bc
        call fs_curoff
        ld b,4
        call fr_wait
        jr nz,fc_go1
        call fs_curon
        ld b,4
        call fr_wait
fc_go1:
        pop bc
        jr nz,fr_go
        djnz fc_blink
        ld hl,title_pal
        call fs_pal
        ld a,01Fh               ; (the title's page)
        ld (FR_R2),a
        ld de,256               ; (page 1 black again meanwhile)
        ld bc,212*256+000h
        call fx_hmmv
        ld hl,540               ; (9 s at 60 Hz)
        ld (STY_T0),hl
fr_loop:
        ld a,(vbl_count)
        and 31
        jr nz,fr_in
        ld a,(vbl_count)        ; PUSH START BUTTON!: shown 32 VBLs, away 32
        and 32
        jr nz,fr_off
        ld hl,tx_push
        ld de,0
        ld a,1
        call txt_draw
        jr fr_in
fr_off:
        ld de,204
        ld bc,8*256+000h
        call fx_hmmv
fr_in:
        ld b,1
        call fr_wait
        jr nz,fr_go
        ld hl,(STY_T0)
        dec hl
        ld (STY_T0),hl
        ld a,h
        or l
        jr nz,fr_loop
        call fx_vbl             ; (the next VBL: black, page 1)
        ld hl,pd_pal
        call fs_pal
        ld a,03Fh
        ld (FR_R2),a
        jp fr_cycle
fr_go:
        call fr_story           ; the arcade's intro story
        di                      ; the start: the display off, IM 1, the inputs as at power-on
        ld bc,02201h
        call wrreg
        di
        im 1
        xor a
        ld (joy),a
        ld (joy_old),a
        ld (joy_new),a
        ld (fire_held),a
        ld (fire_held+1),a
        ei
        ret
fr_regs:                        ; R#n value pairs (the port's order: value, 80h + n)
        db 022h,081h            ; display off, the VBL interrupt
        db 006h,080h            ; G4 (SCREEN 5), no line interrupt
        db 01Fh,082h            ; page 0
        db 000h,087h            ; border colour 0
        db 00Ah,088h            ; no sprites
        db 000h,092h            ; R#18 0
        db 000h,097h            ; R#23 0
        db 000h,099h            ; V9958: R#25 (no SP2, no mask), R#26, R#27 0 (after a game: the ring's;
        db 000h,09Ah            ;  a V9938 has no such registers)
        db 000h,09Bh
        db 0FFh
fr_title:                       ; the picture (blob TITLE, 27,136 bytes) into page 0 from line 0
        di
        xor a
        ld h,a
        ld l,a
        call vram_at
        ei
        ld a,TITLE_BANK
        ld e,4                  ; (banks)
z2ft1:
        push af
        call map8
        ld hl,08000h
        ld d,32                 ; (256-byte blocks a bank)
        ld a,e
        dec a
        jr nz,z2ft2
        ld d,10                 ; (the last bank's 2,560)
z2ft2:
        ld bc,VDP_DATA          ; (B = 0: 256 bytes an OTIR)
ft3:
        otir
        dec d
        jr nz,ft3
        pop af
        inc a
        dec e
        jr nz,z2ft1
        ret
fr_spic:                        ; the story's pictures (blob STORY: VRAM lines 512-703, then 768-959)
        di
        ld a,4                  ; (10000h: line 512)
        ld hl,0
        call vram_at
        ei
        ld a,STORY_BANK
        call fsp0
        di
        ld a,6                  ; (18000h: line 768)
        ld hl,0
        call vram_at
        ei
        ld a,STORY_BANK+3
fsp0:
        ld e,3
fsp1:
        push af
        call map8
        ld hl,08000h
        ld d,32
        ld bc,VDP_DATA
fsp2:
        otir
        dec d
        jr nz,fsp2
        pop af
        inc a
        dec e
        jr nz,fsp1
        ret

; --- the intro story (after the start; msx/front.inc's st_*, tools/msxfront.py: MAME frame by frame):
; four scenes, each its palette, its picture sliding in (a step every 2 VBLs at least: its commands
; drawn in the page not shown, which the VBL then shows), its text typed a character a VBL behind the
; cursor, 15 VBLs, a VBL's flash, black; then the riot's text, its cursor blinking. The arcade's frames
; from the start: 28 black, the scenes' black after their flash 10, 16, 13, 11.
fr_story:
        ld hl,st_glyph
        ld (STY_GT),hl
        call fs_dark
        ld b,11                 ; (the arcade: the story's tune $32 11 frames after the start, the first
        call fx_waitn           ; picture 28)
        ld a,3                  ; (tune 3: tools/msxmusic.py MUSIC)
        ld (mus_q),a
        ld b,17
        call fx_waitn
        xor a
        ld (STY_N),a
z2fs1:
        ld a,(STY_N)
        add a,a
        add a,a
        ld e,a
        ld d,0
        ld hl,st_scenes
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)               ; DE -> its steps
        inc hl
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        push hl                 ; (its text)
        push de
        ld a,(STY_N)
        rrca
        rrca
        rrca                    ; (x 32)
        ld e,a
        ld d,0
        ld hl,st_pal
        add hl,de
        call fs_pal
        pop hl
        call fs_slide
        pop hl
        call fs_type
        call fs_curoff
        ld b,15
        call fx_waitn
        call fs_flash
        call fs_dark
        ld a,(STY_N)
        ld e,a
        ld d,0
        ld hl,fs_gaps
        add hl,de
        ld b,(hl)
        call fx_waitn
        ld hl,STY_N
        inc (hl)
        ld a,(hl)
        cp 4
        jr c,z2fs1
        ld a,MQ_STOP            ; (the arcade stops the tune before the riot's text)
        ld (mus_q),a
        ld hl,st_pal+3*32       ; the riot's text in the last scene's white
        call fs_pal
        ld hl,st_riot
        call fs_type
        ld b,8                  ; (its cursor: 2 VBLs on, 2 off)
fs2:
        push bc
        call fs_curoff
        ld b,2
        call fx_waitn
        call fs_curon
        ld b,2
        call fx_waitn
        pop bc
        djnz fs2
        ret
fs_gaps:
        db 10,16,13,11

fs_slide:                       ; HL -> the steps (a count, its 15-byte commands), FFh
        ld a,(hl)
        cp 0FFh
        ret z
        inc hl
        ld b,a
        ld a,(vbl_count)
        ld (STY_T0),a
        inc b
        jr fsl2
fsl1:
        push bc
        push hl
        call vdp_cmd
        pop hl
        ld bc,15
        add hl,bc
        pop bc
fsl2:
        djnz fsl1
        push hl
        call vdp_wait
        ld a,(STY_STEP)          ; (the page this step drew: page 0 the even steps')
        ld (STY_PAGE),a
        rrca
        rrca
        rrca
        or 01Fh
        ld (FR_R2),a            ; (shown at the next VBL)
        ld a,(STY_STEP)
        xor 1
        ld (STY_STEP),a
fsl3:
        call fx_vbl
        ld a,(STY_T0)
        ld b,a
        ld a,(vbl_count)
        sub b
        cp 2
        jr c,fsl3
        pop hl
        jr fs_slide

fs_type:                        ; HL -> a text (FEh, its line, its column; glyphs; FFh): a glyph a VBL
        ld a,(hl)
        inc hl
        cp 0FFh
        ret z
        cp 0FEh
        jr nz,fty1
        push hl
        call fs_curoff
        pop hl
        ld a,(hl)
        ld (STY_Y),a
        inc hl
        ld a,(hl)
        ld (STY_X),a
        inc hl
        jr fs_type
fty1:
        push hl
        call fs_glyph
        ld hl,STY_X
        inc (hl)
        call fs_curon
        call fx_vbl
        pop hl
        jr fs_type
fs_curoff:                      ; the cursor's cell blank, or the cursor (glyph 1)
        xor a
        jr fs_glyph
fs_curon:
        ld a,1
fs_glyph:                       ; A = a glyph (of STY_GT's) at the cursor (STY_X, STY_Y) of the page
        ld l,a                  ; shown (STY_PAGE)
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,(STY_GT)
        add hl,de
        ld a,(STY_Y)
        ld e,a
        ld a,(STY_PAGE)
        ld d,a
        ld a,(STY_X)
        add a,a
        add a,a
        ld c,a
        ld b,8
fg1:
        push bc
        push hl
        call line_addr
        di
        call vram_at
        ei
        pop hl
        ld bc,4*256+VDP_DATA
        otir
        pop bc
        inc de
        djnz fg1
        ret

pd_type:                        ; HL -> a text as fs_type's, a glyph every 3 or 4 VBLs (3.5: the arcade's
        ld a,(hl)               ; directives), the inputs read: NZ when attack or jump starts
        inc hl
        cp 0FFh
        ret z
        cp 0FEh
        jr nz,pdt1
        push hl
        call fs_curoff
        pop hl
        ld a,(hl)
        ld (STY_Y),a
        inc hl
        ld a,(hl)
        ld (STY_X),a
        inc hl
        jr pd_type
pdt1:
        push hl
        call fs_glyph
        ld hl,STY_X
        inc (hl)
        call fs_curon
        ld a,(STY_X)            ; (3 VBLs on even columns, 4 on odd)
        and 1
        add a,3
        ld b,a
        call fr_wait
        pop hl
        ret nz
        jr pd_type
fr_wait:                        ; B VBLs (0: 256), the inputs read at each: NZ when attack or jump starts
        push bc
        call fx_vbl
        call read_input
        pop bc
        ld a,(joy_new)
        and 030h
        ret nz
        djnz fr_wait
        ret

fs_pal:                         ; HL -> 32 palette bytes
        di
        xor a
        out (VDP_CTRL),a
        ld a,080h+16
        out (VDP_CTRL),a
        ld bc,02000h+VDP_PAL
        otir
        ei
        ret
fs_flash:                       ; a VBL of (230, 230, 230) everywhere: all 16 entries (6, 6, 6)
        call fx_vbl
        di
        xor a
        out (VDP_CTRL),a
        ld a,080h+16
        out (VDP_CTRL),a
        ld b,16
ffl1:
        ld a,066h
        out (VDP_PAL),a
        ld a,006h
        out (VDP_PAL),a
        djnz ffl1
        ei
        ret
fs_dark:                        ; the next VBL black (the palette), pages 0-1 cleared, page 0 shown
        call fx_vbl
        di
        xor a
        out (VDP_CTRL),a
        ld a,080h+16
        out (VDP_CTRL),a
        xor a
        ld b,32
fdk1:
        out (VDP_PAL),a
        djnz fdk1
        ei
        ld (STY_STEP),a
        ld (STY_PAGE),a
        ld a,01Fh
        ld (FR_R2),a
        ld de,0
        ld bc,212*256+000h
        call fx_hmmv
        ld de,256
        ld bc,212*256+000h
        call fx_hmmv
        jp vdp_wait

fr_isr:                         ; IM 2 with the front's routine at ISR_RAM (the table as isr_install's)
        di
        ld hl,IM2_TAB
        ld de,IM2_TAB+1
        ld bc,256
        ld (hl),IM2_VEC
        ldir
        ld hl,fisr_rom
        ld de,ISR_RAM
        ld bc,FISR_LEN
        ldir
        ld a,IM2_TAB/256
        ld i,a
        im 2
        ei
        ret
fisr_rom:                       ; (run at ISR_RAM) the VBL: its count, the music (msx/isr.asm snd_isr)
        push af
        push bc
        push de
        push hl
        in a,(VDP_CTRL)         ; S#0 (R#15 is 0): acknowledges VBLANK
        rlca
        jr nc,fis1
        ld a,(FR_R2)            ; R#2: the page to show (the story's slides)
        out (VDP_CTRL),a
        ld a,080h+2
        out (VDP_CTRL),a
        ld hl,vbl_count
        inc (hl)
        call snd_isr
fis1:
        pop hl
        pop de
        pop bc
        pop af
        ei
        reti
FISR_LEN:  equ $-fisr_rom

        include "front.inc"
