; msx/far24.asm: the twenty-fourth far bank (FAR24_BANK: tools/mkrom.py's twenty-fourth --far; F7t2c, 2026-11-22), mapped
; at A000h while its code runs: map 4's second leftovers (the brief's FAR24: the shutter, the fireball, the booms).
; - The clear's shutter over the sprites shown (msx/far2.asm fx_close, F7t2b's draft): fc_ys and fc_hide, reached from
;   FAR2's stubs through msx/isr.asm fx_far (FAR2 mapped back after each).
; Its jump table first, in msx/equ.inc's order. Nothing here maps A000h and nothing plays a sound: the MSX Pico+ rule
; (B800h-BFFFh) holds for code anywhere in this bank. It lies after the blobs (tools/mkrom.py: the banks past the sound's).
        include "main_labels.inc"
        org FAR_AT
j_fc_ys24:   jp x_fc_ys         ; (msx/far2.asm fx_close) the shown planes' y, once, before the shutter
j_fc_hide24: jp x_fc_hide       ; (msx/far2.asm fc_line) the sprites' rows on a line the shutter blackens

; (F7t2b) The shutter over the sprites shown, as the arcade's. shutter_close ($2A1A, REA) sets frame_ready ($FF8006)
; without sprites_build, so the VBL's DMA shows the last tick's sprite RAM through the closing: MAME (build/f7t2b, map
; 1's clear) shows RoboCop and the window thugs at control frames 3329-3336 ($30 at 3331), and the in-between rows
; black over them as over the scene by 3360. Here each line the shutter blackens takes the sprites' rows on it: their
; colour rows' bytes 0 (sprite mode 2: a colour byte a line, 0 transparent), in both sets. fc_ys reads the planes' y
; once (into sat_buf: the tick has stopped); fx_close ends with fx_nospr.
FC_YS:     equ sat_buf          ; 64: the two sets' planes' y (216 from a set's first 216 on), set A's 32 first
FC_NX:     equ sat_buf+64       ; 64: each plane's next on its first line's list (FFh: none; FC_YS's page)
FC_HD:     equ bcnt             ; 256: each page line's first plane whose top row is on it (FFh: none; the
                                ; budget's page, free while the tick has stopped)
; (F7t2c) fc_hide scanned all 64 planes for each line: on the Z80 machines 15-19 of the shutter's 53 steps took two
; VBLs (HB-F1XDJ, C-BIOS MSX2+, the Expert on map 4; main's shutter one each). The planes are listed here by the
; page line of their top row, so a line reads the 16 lists that can reach it.

x_fc_ys:
        ld hl,FC_HD             ; the lists empty
        ld b,0
        ld a,0FFh
fyh:
        ld (hl),a
        inc l
        djnz fyh
        ld hl,02A00h            ; (1EA00h)
        ld de,FC_YS
        call fcy1
        ld hl,02E00h            ; (1EE00h)
        call fcy1
        ld hl,FC_YS             ; each plane shown onto its top row's list (C: the plane, 0-63)
        ld c,0
fyl1:
        ld a,(hl)
        cp 216
        jr z,fyl2
        inc a
        ld e,a
        ld d,FC_HD/256
        ld a,(de)
        ld b,a                  ; (the list's old first)
        ld a,c
        ld (de),a
        ld a,l
        add a,64
        ld l,a
        ld (hl),b               ; (FC_NX)
        sub 64
        ld l,a
fyl2:
        inc hl
        inc c
        ld a,c
        cp 64
        jr nz,fyl1
        ret
fcy1:
        ld a,7
        call vram_atr
        ld b,32
fcy2:
        in a,(VDP_DATA)
        ld (de),a
        inc de
        cp 216
        jr z,fcy4
        push af                 ; (x, pattern, colour: passed, the reads spaced)
        pop af
        in a,(VDP_DATA)
        push af
        pop af
        in a,(VDP_DATA)
        push af
        pop af
        in a,(VDP_DATA)
        djnz fcy2
        ret
fcy4:
        dec b
        ret z
        ld (de),a
        inc de
        jr fcy4
vram_atr:                       ; vram_ati for reads
        di
        out (VDP_CTRL),a
        ld a,08Eh
        out (VDP_CTRL),a
        ld a,l
        out (VDP_CTRL),a
        ld a,h
        and 03Fh
        out (VDP_CTRL),a
        ei
        ret

x_fc_hide:                      ; E = the page line (mod 256) the shutter blackens: the sprites' rows on it go
        push de                 ; (row r of a plane with y Y on page line Y + 1 + r: the lists of lines E - r)
        ld c,0
fh1:
        ld a,e
        sub c
        ld l,a
        ld h,FC_HD/256
        ld a,(hl)
fh2:
        cp 0FFh
        jr z,fh4
        ld b,a                  ; (the plane: 0-31 set A's, 32-63 set B's)
        and 31
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld a,l
        or c
        ld l,a
        ld a,b
        and 32
        ld a,028h               ; (1E800h: the colour rows of 1EA00h's set)
        jr z,fh3
        ld a,02Ch               ; (1EC00h)
fh3:
        add a,h
        ld h,a
        ld a,7
        call vram_ati
        xor a
        out (VDP_DATA),a
        ld a,b
        add a,FC_NX&255
        ld l,a
        ld h,FC_NX/256
        ld a,(hl)
        jr fh2
fh4:
        inc c
        ld a,c
        cp 16
        jr nz,fh1
        pop de
        ret
