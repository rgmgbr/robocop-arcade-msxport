; msx/far15.asm: the fifteenth far bank (FAR15_BANK: tools/mkrom.py names it after this file), mapped at A000h
; while its code runs: BEST PLAYERS live (step F13b; docs/dossiers/F9F13_bonus2_ending.md section 4.3, V there).
;
; The table: the arcade's ten records of 16 bytes ($FF8ED8; name 8, score 4 BCD, RD a word, the play time's
; minutes and seconds) at hs_tab (msx/ram.inc: the BIOS's KBUF, above restart's clear), the ROM's defaults ($F0A,
; blob BPD's BPD_DEF) copied there whenever its signature or sum is wrong: random power-on RAM, or a BIOS that wrote
; it. The arcade copies them at each boot ($EF2-$F04); here they last from power-on to power-off (a reset keeps them
; where the BIOS leaves the buffer alone).
; The play time ($1586-$15A4): msx/sound.asm x_pcm_vbl counts every VBL while hs_on is set, the arcade's frames
; (57.444853 Hz against the VBL's 59.9227 or 50.1589, in 8.16 fixed point since F13c) into seconds of 58 frames,
; BCD, minutes after 60; from the start (msx/far3.asm fr_go: bt_start) to the record (GAME OVER's end or the
; ending's). VBLs with the interrupts off (the map's loads: 56 at a game's start) are not counted.
; The record ($1DC2E): a score at least the tenth's takes the tenth's place (name 0, score, RD = the map,
; $FFB218, 8 after the ending: "AL", the time) and goes up while it is at least the one above ($1DC84-$1DCA6);
; then restart's front mode 4 (msx/far3.asm x_front): the name entry ($1DEBA, bt_entry) before the attract.
; A score under the tenth's: the attract at once (restart's mode 0, as before).
; Entry points (msx/equ.inc), each reached through kb_map (A = FAR15_BANK, HL = the entry):
;   bt_over   (msx/far2.asm fg_over, after GAME OVER's 4 s) never returns: the record, then restart
;   bt_end    (msx/far13.asm nd_after, F13a's ending after score code $37) the same, RD "AL"
;   bt_start  (msx/far3.asm fr_go) the play time from 0; back to FAR3
;   bt_rows   (msx/far3.asm bp_screen, BPD at 8000h) HL -> the table's rows as bp_type's text; back to FAR3
;   bt_entry  (msx/far3.asm x_front, the front's mode 4, its routine installed, page 1 black and shown, the
;             display still off) the name entry, then the palette black; back to FAR3
        include "main_labels.inc"
        org FAR_AT
j_bt_over:   jp x_bt_over
j_bt_end:    jp x_bt_end
j_bt_start:  jp x_bt_start
j_bt_rows:   jp x_bt_rows
j_bt_entry:  jp x_bt_entry
j_zx_unz:    jp x_zx_unz

BT_SIG:    equ 0B7A5h          ; hs_sig when the table is valid
BT_TUNE:   equ 10              ; the entry's tune $3D (msx/sound.asm's number: tools/msxmusic.py MUSIC_MAPS)
; --- RAM of the front's mode 4 (restart has cleared it: maps 2-7's code overlay's room, unused by the front)
BT_W:      equ 0C400h
bt_txt:    equ BT_W            ; the rows' text: 10 x at most 36 bytes, then FFh
bt_x:      equ BT_W+380        ; bt_text's cell
bt_y:      equ BT_W+381
bt_nmap:   equ BT_W+382        ; bt_mkrows: the names' glyph map (a word), the others' (a word), the columns' offset,
bt_omap:   equ BT_W+384        ;   the edited rank (FFh: none)
bt_cofs:   equ BT_W+386
bt_erank:  equ BT_W+387
be_cnt:    equ BT_W+388        ; the entry: the blink's count ($1E0EE's D5),
be_idx:    equ BT_W+389        ;   the stick's 8.8 index into bt_chars (a word, -$20(A6)),
be_tim:    equ BT_W+391        ;   TIME ($9FFF, -$20 a frame: a word, -4(A6)),
be_d3:     equ BT_W+393        ;   the letters left (D3),
be_cur:    equ BT_W+394        ;   -> the letter in the record (A1, a word),
be_cx:     equ BT_W+396        ;   its cell (A0),
be_y:      equ BT_W+397        ;   the row's line,
be_dig:    equ BT_W+398        ;   TIME's digit shown, the letter shown, the blink's phase shown,
be_shown:  equ BT_W+399
be_ph:     equ BT_W+400
be_acc:    equ BT_W+401        ;   the arcade's frames due x 256 (a word), vbl_count at the last look
be_vbl:    equ BT_W+403
bt_gn:     equ BT_W+404        ; bt_mkrows: this row's maps, the name's and the others' (words), the score's leading
bt_go:     equ BT_W+406        ;   digits left to skip
bt_skip:   equ BT_W+408
BT_ROWY:   equ 42              ; the rows' first line (the arcade's 56 + DY), 16 lines apart
BT_EDY:    equ 6               ; (F13c) the entry's rows that much lower (tools/msxfront.py EDY - DY): TIME at the
                               ; arcade's line 8 on our line 0, every row at the arcade's distance from it

; --- the record: GAME OVER's end (the map's RD) or the ending's ("AL"); then restart
x_bt_over:
        ld a,(st_map)           ; ($1DC5E: RD = $FFB218, the map)
        jr q15_bto0
x_bt_end:
        ld a,8                  ; (the ending: map 8, "AL" at $1DE5E)
q15_bto0:
        ld (hs_rd),a
        xor a
        ld (hs_on),a            ; (the play time stops: the record takes it)
        call bt_valid
        ld hl,hs_tab+9*16+8     ; ($1DC38: the score under the tenth's: no record)
        ld de,score
        call bt_cmp
        jr c,bto_no
        ld hl,hs_tab+9*16       ; the record over the tenth ($1DC46-$1DC70)
        ld b,8
q15_bto1:
        ld (hl),0
        inc hl
        djnz q15_bto1
        ex de,hl
        ld hl,score
        ld bc,4
        ldir
        xor a
        ld (de),a
        inc de
        ld a,(hs_rd)
        ld (de),a
        inc de
        ld a,(hs_min)
        ld (de),a
        inc de
        ld a,(hs_sec)
        ld (de),a
        ld a,9                  ; up while at least the one above ($1DC84-$1DCA6)
        ld (hs_rank),a
        ld hl,hs_tab+9*16
q15_bto2:
        ld a,(hs_rank)
        or a
        jr z,q15_bto4
        push hl
        ld de,8
        add hl,de
        ex de,hl                ; DE -> its score
        ld hl,-16
        add hl,de               ; HL -> the one above's
        call bt_cmp
        pop hl
        jr c,q15_bto4
        ld d,h
        ld e,l
        ld bc,-16
        add hl,bc               ; HL -> the one above, DE -> the record: swapped
        push hl
        ld b,16
q15_bto3:
        ld c,(hl)
        ld a,(de)
        ld (hl),a
        ld a,c
        ld (de),a
        inc hl
        inc de
        djnz q15_bto3
        pop hl
        ld hl,hs_rank
        dec (hl)
        ld hl,hs_tab
        ld a,(hs_rank)
        add a,a
        add a,a
        add a,a
        add a,a
        ld e,a
        ld d,0
        add hl,de
        jr q15_bto2
q15_bto4:
        call bt_seal
        ld a,4                  ; (the front's mode 4: the entry, then the attract)
        jr bt_restart
bto_no:
        xor a                   ; (the attract)
bt_restart:                     ; A = the front's mode: msx/far2.asm fx_restart_m's copy (snd_init under B800h:
        ld (fx_tmode),a         ; the MSX Pico+ rule)
        di
        ld a,SND_BANK
        call map8
        call snd_init
        ld a,SPR_BANK
        call map8
        ld a,006h               ; R#0: G4, no line interrupt
        out (VDP_CTRL),a
        ld a,080h+0
        out (VDP_CTRL),a
        ld a,022h               ; R#1: the display off, the VBL interrupt
        out (VDP_CTRL),a
        ld a,080h+1
        out (VDP_CTRL),a
        ld a,1                  ; S#1 read (then S1_GAP turns: the Hotbit's 21/29 us), S#0 too
        out (VDP_CTRL),a
        ld a,08Fh
        out (VDP_CTRL),a
        in a,(VDP_CTRL)
        ld b,S1_GAP
q15_btr1:
        djnz q15_btr1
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

bt_cmp:                         ; C: the 4 BCD bytes at DE under those at HL (the highest first: $1DC3E's cmp.l)
        ld b,4
q15_bcm1:
        ld a,(de)
        cp (hl)
        ret nz
        inc de
        inc hl
        djnz q15_bcm1
        ret

; --- the table checked: its signature and sum, else the ROM's defaults (BPD_DEF, its bank at 8000h meanwhile)
bt_valid:
        ld hl,(hs_sig)
        ld de,BT_SIG
        or a
        sbc hl,de
        jr nz,btv_def
        call bt_sumc
        ld de,(hs_sum)
        or a
        sbc hl,de
        ret z
btv_def:
        ld a,(sh_8)
        push af
        ld a,BPD_BANK
        call map8
        ld hl,BPD_DEF
        ld de,hs_tab
        ld bc,160
        ldir
        pop af
        call map8
        xor a
        ld (hs_on),a
bt_seal:                        ; the signature and the sum after a change
        call bt_sumc
        ld (hs_sum),hl
        ld hl,BT_SIG
        ld (hs_sig),hl
        ret
bt_sumc:                        ; HL = the table's 160 bytes summed
        ld hl,0
        ld de,hs_tab
        ld b,160
q15_hsc1:
        ld a,(de)
        add a,l
        ld l,a
        jr nc,q15_hsc2
        inc h
q15_hsc2:
        inc de
        djnz q15_hsc1
        ret

; --- a game's start (msx/far3.asm fr_go: the arcade's counter from its frame 122, the start's)
x_bt_start:
        call bt_valid
        xor a
        ld (hs_on),a
        ld hl,0
        ld (hs_acc),hl
        ld (hs_sec),hl          ; (hs_sec and hs_min)
        ld (hs_fr),a
        inc a
        ld (hs_on),a
        ld a,FAR3_BANK
        jp mapa

; --- the attract's rows (bp_screen, BPD at 8000h): as tools/msxfront.py made BPD_ROWS from the defaults, from RAM
x_bt_rows:
        call bt_valid
        ld hl,BPD_GW            ; (the names white, the rest green, the columns as the attract's)
        ld (bt_nmap),hl
        ld hl,BPD_GG
        ld (bt_omap),hl
        xor a
        ld (bt_cofs),a
        dec a
        ld (bt_erank),a
        call bt_mkrows
        ld hl,bt_txt
        ld a,FAR3_BANK
        jp mapa

bt_mkrows:                      ; bt_txt: the ten rows ($1DDC2's): FEh, the line, the column; the rank (right
        ld de,bt_txt            ; at column 2), a space, the name's 8 cells, the score right at column 20 (its
        ld hl,hs_tab            ; zeros but the last as spaces, $1DEA8), a space, RD (2 BCD digits, 8 "AL"), a
        ld c,0                  ; space, mm:ss; the columns + bt_cofs; FFh. C = the rank - 1
q15_bmr1:
        push hl
        ld a,0FEh
        ld (de),a
        inc de
        ld a,c
        add a,a
        add a,a
        add a,a
        add a,a
        add a,BT_ROWY
        ld b,a
        ld a,(bt_cofs)          ; (F13c: the entry's, bt_cofs 1, BT_EDY lower)
        or a
        ld a,b
        jr z,q15_bmr0
        add a,BT_EDY
q15_bmr0:
        ld (de),a
        inc de
        ld a,(bt_erank)         ; (the edited row: every cell in the entry's pens)
        cp c
        ld hl,(bt_nmap)
        ld (bt_gn),hl
        ld hl,(bt_omap)
        ld (bt_go),hl
        jr nz,q15_bmr2
        ld hl,BPD_GE
        ld (bt_gn),hl
        ld (bt_go),hl
q15_bmr2:
        ld a,c
        cp 9
        ld a,(bt_cofs)
        jr z,q15_bmr3
        inc a
q15_bmr3:
        inc a
        ld (de),a               ; (column 2 for 1-9, 1 for 10)
        inc de
        ld a,c
        cp 9
        jr nz,q15_bmr4
        ld a,'1'
        call bt_put_o
        ld a,'0'
        jr q15_bmr5
q15_bmr4:
        add a,'1'
q15_bmr5:
        call bt_put_o
        xor a
        call bt_put
        pop hl
        push hl
        ld b,8                  ; the name
q15_bmr6:
        ld a,(hl)
        call bt_put_n
        inc hl
        djnz q15_bmr6
        call bt_lead            ; the score: B = its digits shown (1-8), after 9 - B spaces
        ld a,9
        sub b
q15_bmr7:
        push af
        xor a
        call bt_put
        pop af
        dec a
        jr nz,q15_bmr7
        ld a,8                  ; (the digits from the first shown: 8 - B to skip)
        sub b
        ld (bt_skip),a
        ld b,4
q15_bmr8:
        ld a,(hl)
        rrca
        rrca
        rrca
        rrca
        call bt_digs
        ld a,(hl)
        call bt_digs
        inc hl
        djnz q15_bmr8
        xor a
        call bt_put
        inc hl                  ; RD: its low byte ($1DE56: 2 digits; 8 "AL", $1DE5E)
        ld a,(hl)
        cp 8
        jr nz,q15_bmr9
        ld a,'A'
        call bt_put_o
        ld a,'L'
        call bt_put_o
        jr q15_bmr10
q15_bmr9:
        call bt_bcd
q15_bmr10:
        xor a
        call bt_put
        inc hl
        ld a,(hl)               ; minutes, ':', seconds ($1DE7A)
        call bt_bcd
        ld a,':'
        call bt_put_o
        inc hl
        ld a,(hl)
        call bt_bcd
        pop hl
        ld a,l
        add a,16
        ld l,a
        jr nc,q15_bmr11
        inc h
q15_bmr11:
        inc c
        ld a,c
        cp 10
        jp c,q15_bmr1
        ld a,0FFh
        ld (de),a
        ret
bt_lead:                        ; HL -> 4 BCD bytes: B = the digits from the first nonzero (1 at least); C, HL kept
        push bc
        push hl
        ld b,8
        ld c,4
q15_bld1:
        ld a,(hl)
        and 0F0h
        jr nz,q15_bld9
        dec b
        ld a,(hl)
        and 00Fh
        jr nz,q15_bld9
        dec b
        inc hl
        dec c
        jr nz,q15_bld1
        inc b
q15_bld9:
        pop hl
        ld a,b
        pop bc
        ld b,a
        ret
bt_digs:                        ; A's low nibble: a digit, unless among the skipped leading ones
        and 00Fh
        push af
        ld a,(bt_skip)
        or a
        jr z,q15_bdg1
        dec a
        ld (bt_skip),a
        pop af
        ret
q15_bdg1:
        pop af
        add a,'0'
        jr bt_put_o
bt_bcd:                         ; A = 2 BCD digits, both shown
        push af
        rrca
        rrca
        rrca
        rrca
        and 00Fh
        add a,'0'
        call bt_put_o
        pop af
        and 00Fh
        add a,'0'
bt_put_o:                       ; A = a character in the row's other cells' colour
        push bc
        ld bc,(bt_go)
        jr q15_bpu1
bt_put_n:                       ; A = a character of the name
        push bc
        ld bc,(bt_gn)
q15_bpu1:
        call bt_gl
        pop bc
bt_put:                         ; A = a glyph into the text
        ld (de),a
        inc de
        ret
bt_gl:                          ; A = a character (20h-5Fh, the entry's 8Bh-8Dh), BC -> its colour's map (tools/
        cp 080h                 ; msxfront.py BPD_MAPS): A = its glyph (0: none, a blank cell)
        jr c,q15_bgl1
        sub 030h
q15_bgl1:
        sub 020h
        jr c,q15_bgl0
        cp 040h
        jr nc,q15_bgl0
        push hl
        ld l,a
        ld h,0
        add hl,bc
        ld a,(hl)
        pop hl
        ret
q15_bgl0:
        xor a
        ret

; --- the name entry ($1DEBA; the dossier's run 3): on page 1, black, the arcade's text layer at once
x_bt_entry:
        ld a,BPD_BANK
        call map8
        call bt_valid
        ld hl,BPD_EPAL          ; (the entry's colours: pens 6 and 7 the edited row's, green first)
        call bt_pal
        ld hl,BPD_ETITLE
        call bt_text
        ld hl,BPD_EHEAD
        call bt_text
        ld hl,BPD_ETIME
        call bt_text
        ld hl,BPD_GG            ; (every row green, one column right of the attract's; the edited row in
        ld (bt_nmap),hl         ; the entry's pens)
        ld (bt_omap),hl
        ld a,1
        ld (bt_cofs),a
        ld a,(hs_rank)
        ld (bt_erank),a
        call bt_mkrows
        ld hl,bt_txt
        call bt_text
        ld a,(hs_rank)          ; the record's name: 'A' first ($1DEE8)
        add a,a
        add a,a
        add a,a
        add a,a
        ld e,a
        ld d,0
        ld hl,hs_tab
        add hl,de
        ld (be_cur),hl
        ld (hl),'A'
        ld a,(hs_rank)
        add a,a
        add a,a
        add a,a
        add a,a
        add a,BT_ROWY+BT_EDY
        ld (be_y),a
        ld a,5                  ; (the name's first cell, the entry's columns)
        ld (be_cx),a
        ld hl,09FFFh
        ld (be_tim),hl
        ld hl,0
        ld (be_idx),hl
        ld (be_acc),hl
        ld a,3
        ld (be_d3),a
        xor a
        ld (be_cnt),a
        dec a
        ld (be_dig),a
        ld (be_shown),a
        ld (be_ph),a
        ld a,(vbl_count)
        ld (be_vbl),a
        ld a,'9'                ; (TIME 9 and the 'A' before the display: $1DF98's text)
        ld (be_dig),a
        ld bc,BPD_GG
        call bt_gl
        ld hl,29*256+0
        call bt_cellxy
        ld a,9
        ld (be_dig),a
        ld a,'A'
        ld (be_shown),a
        ld bc,BPD_GE
        call bt_gl
        call be_cell
        ld hl,vbl_count         ; (F13c) the display on right after a VBL, never mid-frame (INT2's raster log: line
        ld a,(hl)               ; 89 of the Expert's first frame). The VBL is counted by be_due, be_vbl kept
q15_bdo1:
        cp (hl)
        jr z,q15_bdo1
        ld bc,06201h            ; the display on
        call wrreg
        if BT_TUNE
        ld a,BT_TUNE            ; the entry's tune ($3D at $1DC04)
        ld (mus_q),a
        endif
be_loop:
        call be_due
        call be_frame
        ld a,(be_tim+1)         ; (TIME out: the letter dropped, $1DF66)
        or a
        jr z,be_out
        ld a,(be_d3)
        or a
        jr nz,be_loop
        jr be_close
be_out:
        ld hl,(be_cur)
        ld (hl),0
be_close:                       ; ($1E11E) 97 frames of the blink, then sound $01 (silence)
        ld b,97
q15_bcl1:
        push bc
        call be_due
        call be_blink
        pop bc
        djnz q15_bcl1
        call bt_seal
        ld a,MQ_STOP
        ld (mus_q),a
        call bt_pqw             ; (the palette black at a VBL: the attract builds its picture unseen. F13c: written by
        ld hl,FR_PQB            ; the front's routine in the blank, msx/far3.asm fisr_rom, as bp_screen's palette
        ld de,FR_PQB+1          ; after it, which INT2's raster log had on line 38 of a shown frame)
        ld bc,31
        ld (hl),0
        ldir
        xor a
        ld b,32
        call bt_pqs
q15_bcl2:
        ld a,(FR_PQN)           ; (written: at the next VBL)
        or a
        jr nz,q15_bcl2
        ld hl,st_carry          ; (mode 4 kept the last round's score, lives and round: the next game starts anew,
        ld b,ST_CARRY           ; as after restart's mode 0)
q15_bcl3:
        ld (hl),0
        inc hl
        djnz q15_bcl3
        xor a
        ld (front_mode),a
        ld a,FAR3_BANK
        jp mapa

be_frame:                       ; an arcade frame of the entry: its inputs ($18A2), the stick, TIME, the letter,
        call read_input         ; the blink, the buttons
        ld a,(joy)              ; ($1DFB0) left held: -$20, under 0 to $26FF
        bit 2,a
        jr z,q15_bf1
        ld hl,(be_idx)
        ld de,-020h
        add hl,de
        jr c,q15_bf0
        ld hl,026FFh
q15_bf0:
        ld (be_idx),hl
q15_bf1:
        call be_setc
        ld a,(joy)              ; right held: +$20, $27xx to 0
        bit 3,a
        jr z,q15_bf3
        ld hl,(be_idx)
        ld de,020h
        add hl,de
        ld a,h
        cp 027h
        jr nz,q15_bf2
        ld hl,0
q15_bf2:
        ld (be_idx),hl
q15_bf3:
        call be_setc
        ld hl,(be_tim)          ; ($1E038) TIME -$20, its digit the high byte's high nibble
        ld de,-020h
        add hl,de
        ld (be_tim),hl
        ld a,h
        rrca
        rrca
        rrca
        rrca
        and 00Fh
        ld hl,be_dig
        cp (hl)
        jr z,q15_bf4
        ld (hl),a
        add a,'0'
        ld bc,BPD_GG
        call bt_gl
        ld hl,29*256+0          ; (column 29, line 0)
        call bt_cellxy
q15_bf4:
        ld hl,(be_cur)          ; ($1E066) the letter at its cell: a space as $8B
        ld a,(hl)
        cp ' '
        jr nz,q15_bf5
        ld a,08Bh
q15_bf5:
        ld hl,be_shown
        cp (hl)
        jr z,q15_bf6
        ld (hl),a
        ld bc,BPD_GE
        call bt_gl
        call be_cell
q15_bf6:
        call be_blink
        ld a,(joy_new)          ; ($1E07A) attack or jump pressed
        and 030h
        ret z
        ld hl,(be_cur)
        ld a,(hl)
        cp 08Ch
        jr z,bb_rub
        cp 08Dh
        jr z,bb_end
        ld a,02Dh               ; a letter: sound $2D, the next cell, a copy of it there
        call sfx
        ld hl,(be_cur)
        inc hl
        ld (be_cur),hl
        ld hl,be_cx
        inc (hl)
        ld a,0FFh
        ld (be_shown),a
        ld hl,be_d3
        dec (hl)
        ret z
        ld hl,(be_cur)
        dec hl
        ld a,(hl)
        inc hl
        ld (hl),a
        ret
bb_rub:                         ; rub out: not at the first letter; the cell left blank, the one before
        ld a,(be_d3)
        cp 3
        ret z
        ld hl,(be_cur)
        ld (hl),0
        dec hl
        ld (be_cur),hl
        xor a
        call be_cell
        ld hl,be_cx
        dec (hl)
        ld a,0FFh
        ld (be_shown),a
        ld hl,be_d3
        inc (hl)
        ret
bb_end:                         ; end: the name as it is
        xor a
        ld (be_d3),a
        ld hl,(be_cur)
        ld (hl),a
        ret
be_setc:                        ; the letter = bt_chars[the index's high byte] ($1DFCC, $1DFFE)
        ld a,(be_idx+1)
        ld e,a
        ld d,0
        ld hl,bt_chars
        add hl,de
        ld a,(hl)
        ld hl,(be_cur)
        ld (hl),a
        ret
be_cell:                        ; A = a glyph at the cursor's cell
        ld hl,(be_cx)           ; (L = be_cx, H = be_y)
        ld b,l
        ld l,h
        ld h,b
        jp bt_cellxy
be_blink:                       ; ($1E0EE) the edited row's pens 6 and 7: green, blue, white, yellow, 4 frames each
        ld hl,be_cnt
        inc (hl)
        ld a,(hl)
        rrca
        rrca
        and 3
        ld hl,be_ph
        cp (hl)
        ret z
        ld (hl),a
        add a,a
        add a,a
        ld e,a
        ld d,0
        ld hl,BPD_ECYC
        add hl,de
        call bt_pqw             ; (F13c: pens 6 and 7 written at the next VBL by the front's routine, never mid-frame:
        ld de,FR_PQB            ; INT2's raster log had them on lines 5, 34 and 0 when a sound's start held up the
        ld bc,4                 ; main program; the edited row may lie on any line 48-199)
        ldir
        ld a,6
        ld b,4
bt_pqs:                         ; (F13c) FR_PQB's first B bytes into the palette from entry A, by msx/far3.asm fisr_rom
        ld (FR_PQI),a           ; at the next VBL: in the blank, never mid-frame (the count last: the routine reads it
        ld a,b                  ; first)
        ld (FR_PQN),a
        ret
bt_pqw:                         ; (F13c) till the palette write waiting is made (FR_PQB free); BC, DE, HL kept
        ld a,(FR_PQN)
        or a
        jr nz,bt_pqw
        ret
be_due:                         ; the next arcade frame (57.44 Hz) from the VBLs: 245/256 a VBL at 60 Hz, 294/256 at
        ld hl,(be_acc)          ; 50 Hz (msx/far9.asm's rule)
        ld a,h
        or a
        jr nz,q15_bdu1
        call bt_vbl1
        jr be_due
q15_bdu1:
        dec h
        ld (be_acc),hl
        ret
bt_vbl1:                        ; the next VBL: its frames into be_acc
        ld a,(be_vbl)
        ld hl,vbl_count
q15_bvw1:
        cp (hl)
        jr z,q15_bvw1
        ld b,a
        ld a,(hl)
        ld (be_vbl),a
        sub b
        ld b,a                  ; (the VBLs since)
q15_bvw2:
        ld hl,(be_acc)
        ld de,245
        ld a,(RG9SAV)           ; (bit 1: a PAL VDP, 50 Hz)
        and 2
        jr z,q15_bvw3
        ld de,294
q15_bvw3:
        add hl,de
        ld (be_acc),hl
        djnz q15_bvw2
        ret

bt_pal:                         ; HL -> 32 palette bytes
        di
        xor a
        out (VDP_CTRL),a
        ld a,080h+16
        out (VDP_CTRL),a
        ld bc,02000h+VDP_PAL
        otir
        ei
        ret
bt_text:                        ; HL -> a text (FEh, its line, its column; glyphs; FFh) on page 1 at once
        ld a,(hl)
        inc hl
        cp 0FFh
        ret z
        cp 0FEh
        jr nz,q15_btx1
        ld a,(hl)
        ld (bt_y),a
        inc hl
        ld a,(hl)
        ld (bt_x),a
        inc hl
        jr bt_text
q15_btx1:
        push hl
        ld hl,(bt_x)            ; (L = bt_x, H = bt_y)
        ld b,l
        ld l,h
        ld h,b
        call bt_cellxy
        ld hl,bt_x
        inc (hl)
        pop hl
        jr bt_text
bt_cellxy:                      ; A = a glyph (0: the cell black), L = the line, H = the column: page 1's cell
        push af                 ; (VRAM 8000h + 128 line + 4 column; a row a port 99h pair, the interrupts off
        ld a,h                  ; for each)
        add a,a
        add a,a
        ld e,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld d,080h
        add hl,de               ; HL = the cell's first byte
        pop af
        push hl
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,BPD_GLYPH
        add hl,de
        ex de,hl                ; DE -> its 32 bytes
        pop hl
        ld b,8
q15_bcx1:
        push bc
        ld a,h
        rlca
        rlca
        and 3
        di
        out (VDP_CTRL),a
        ld a,08Eh
        out (VDP_CTRL),a
        ld a,l
        out (VDP_CTRL),a
        ld a,h
        and 03Fh
        or 040h
        out (VDP_CTRL),a
        ld b,4
        ld c,VDP_DATA
q15_bcx2:
        ld a,(de)
        out (c),a
        inc de
        djnz q15_bcx2
        ei
        ld bc,128
        add hl,bc
        pop bc
        djnz q15_bcx1
        ret

bt_chars:                       ; the entry's 39 characters ($1E010): A-Z, 0-9, a space, $8C rub out, $8D end
        db "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 ", 08Ch, 08Dh

; --- (R6) the pictures loaded once, packed (docs/ROM_ROOM_PLAN.md C1; tools/zxpics.py, tools/zx0.py): ZX0 (version 2,
; dzx0_standard's forward streams) with offsets of at most 256, unpacked to port 98h. robocop2's msx/photo.asm pho_unz,
; read at 8000h here (a far bank's code runs at A000h) and with its byte loops on DJNZ. Its RAM: a 256-byte ring of the
; last bytes written (a copy reads its bytes there, never from VRAM) and the last offset, in the maps 2-7 code
; overlay's room (MAPRAM + 300h): free on every screen that loads a packed picture (the front's story and BEST
; PLAYERS, the bonus round, the ending: each after restart's clear, which the next map's x_game_init follows with its
; overlay; the front's own RAM is MAPRAM + 0-167h, the name entry's, the bonus round's and the ending's from
; MAPRAM + 400h). The interrupt routines (msx/far3.asm fisr_rom, msx/far9.asm bisr_rom, msx/far13.asm nisr_rom, the
; music and the effects) keep AF' and never touch the VRAM's address: the bit buffer lives in A'.
ZX_RING:   equ RAMX_AT         ; 256 bytes, page-aligned: the ring (E its next place)
ZX_OFF:    equ RAMX_AT-1       ; the last offset's low byte (256: 0)
        if ZX_RING & 0FFh
        error "msx/far15.asm: ZX_RING not on a page"
        endif

x_zx_unz:                       ; (through fx_far) C = a packed blob's first bank, DE = a stream's offset in it, the
        ld a,(sh_8)             ; VRAM's write address set (vram_at): the stream unpacked to port 98h, the bank at
        push af                 ; 8000h then mapped back. AF, BC, DE, HL, AF' spent
        ld a,d
        rlca
        rlca
        rlca
        and 7
        add a,c
        call map8               ; the stream's bank at 8000h
        ld a,d
        and 1Fh
        or 80h
        ld h,a
        ld l,e                  ; HL -> the stream
        ld de,ZX_RING
        call zx_run
        pop af
        jp map8

zx_run:
        ld a,080h
        ex af,af'               ; (the bit buffer: empty)
        ld a,1
        ld (ZX_OFF),a           ; (the last offset: 1)
zu_lit:
        call zx_elias           ; BC = the literals
        call zx_cnt
zl1:
        ld a,(hl)
        out (VDP_DATA),a
        ld (de),a
        inc e
        inc l
        jr z,zl3                ; (HL's next page)
zl2:
        djnz zl1
        dec c
        jr nz,zl1
        ex af,af'
        add a,a
        call z,zx_rl
        jr c,zu_new             ; 1: a copy from a new offset
        ex af,af'
        call zx_elias           ; 0: a copy from the last offset, BC = its length
        call zx_cp
        ex af,af'
        add a,a
        call z,zx_rl
        jr c,zu_new
        ex af,af'
        jr zu_lit
zl3:
        call zx_page
        jr zl2
zu_new:                         ; (AF' in use) the offset's high part + 1, its data bits inverted
        ld bc,1
zm1:
        add a,a
        call z,zx_rl
        jr c,zm2
        add a,a
        call z,zx_rl
        ccf
        rl c
        rl b
        jr zm1
zm2:
        ex af,af'
        dec b
        ret z                   ; (256: the end)
        ld a,c
        and 1
        rrca
        ld c,a                  ; C = (v x 128) & 255 (v 1 or 2: offsets up to 256)
        ld a,(hl)               ; the low byte: (127 - (offset - 1) % 128) x 2 + the length's first bit
        inc l
        call z,zx_page
        srl a
        push af
        ld b,a
        ld a,c
        sub b
        ld (ZX_OFF),a           ; the offset's low byte (256: 0)
        pop af
        ld bc,1
        jr c,zn2                ; (that bit 1: the length - 1 is 1)
        ex af,af'
        add a,a
        call z,zx_rl
        rl c
        rl b
        call ze1                ; (the rest of the Elias code)
zn2:
        inc bc                  ; BC = the length
        call zx_cp
        ex af,af'
        add a,a
        call z,zx_rl
        jr c,zu_new
        ex af,af'
        jr zu_lit

zx_elias:                       ; BC = an interlaced Elias gamma value (ze1: AF' in use, BC the value so far)
        ld bc,1
        ex af,af'
ze1:
        add a,a
        call z,zx_rl
        jr c,ze2
        add a,a
        call z,zx_rl
        rl c
        rl b
        jr ze1
ze2:
        ex af,af'
        ret

zx_rl:                          ; (AF' in use, the carry the marker that left A) A = the stream's next byte shifted
        ld a,(hl)               ; up, the marker in bit 0, the carry its top bit
        rla
        inc l
        ret nz
zx_page:                        ; L passed FFh: HL's next page, past 9FFFh the stream's next bank at 8000h (HL =
        inc h                   ; 8000h); keeps AF, BC, DE
        bit 5,h
        ret z
        push af
        ld a,(sh_8)
        inc a
        call map8
        ld h,080h
        pop af
        ret

zx_cnt:                         ; BC (1-65535) -> B its low byte (0: 256), C the 256s it begins plus 1: the bytes of
        ld a,c                  ; DJNZ over B, then dec C
        dec bc
        inc b
        ld c,b
        ld b,a
        ret

zx_cp:                          ; a copy of BC bytes (1 or more) from the last offset back (1-256): from the ring to
        push hl                 ; port 98h and the ring
        call zx_cnt
        ld a,(ZX_OFF)
        ld l,a
        ld a,e
        sub l
        ld l,a
        ld h,d
zc1:
        ld a,(hl)
        out (VDP_DATA),a
        ld (de),a
        inc l
        inc e
        djnz zc1
        dec c
        jr nz,zc1
        pop hl
        ret
