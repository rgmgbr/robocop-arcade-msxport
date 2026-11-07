; M1 (docs/PORT_PLAN.md): stage 1's play field scrolling on the MSX2, MSX2+ and turbo R.
; The camera follows the cursor keys or joystick 1; with no input it runs to and fro by itself, one
; pixel a frame (60 px/s; the arcade's front layer moves 57 px/s).
; - V9958 (MSX2+, turbo R): a 512-pixel ring on pages 0+1 (R#25 SP2 + MSK); R#26/R#27 show the
;   camera, set right after the VBL. The columns from cx-1 to cx+17 (cx = camera / 16) are kept
;   drawn: a column entering that span is queued and its 16 tiles copied from the cache (HMMM) as
;   the VDP becomes idle, a few frames ahead of the view.
; - V9938 (MSX2): two display pages. The shown one holds the world from its base B (a multiple of
;   16) and R#18 shifts it by B - X (-7..+8 px). Meanwhile the VDP builds the other page with
;   base B +- 16: one HMMM of the shown page shifted by 16 px, then the new column's 16 tiles. When
;   the camera leaves [B - 8, B + 7] the display flips to it (R#2 and R#18 in the same VBL); if
;   the build is not done yet the camera waits.
; The tile cache is VRAM pages 2-3: tile n at x = 16 (n mod 16), y = 512 + 16 (n / 16), loaded at
; start from the ROM's strips (tools/mkrom.py). The map is copied to RAM.
; Konami SCC MegaROM: banks 0-1 hold this code at 4000h; data banks are mapped at 8000h/A000h.
        include "rom.inc"

VDP_DATA:  equ 098h
VDP_CTRL:  equ 099h
VDP_PAL:   equ 09Ah
VDP_IND:   equ 09Bh
ENASLT:    equ 0024h
RSLREG:    equ 0138h
GTSTCK:    equ 00D5h
EXPTBL:    equ 0FCC1h
RG9SAV:    equ 0FFE8h
BANK_8000: equ 09000h
BANK_A000: equ 0B000h
MAPRAM:    equ 0C000h          ; MAP_COLS x 16 words
VARS:      equ 0E000h
VIEW_Y:    equ 22              ; R#23: the stage's first displayed line (212 of its 256 shown)
CAM_MAX:   equ MAP_COLS*16-256

; RAM variables
is9958:    equ VARS            ; 0 = V9938, else V9958
cam_x:     equ VARS+1          ; word: the world x at the screen's left edge
auto_dir:  equ VARS+3          ; +1 / -1: the automatic run
col_lo:    equ VARS+4          ; V9958: the drawn columns [col_lo, col_hi]
col_hi:    equ VARS+5
cj_col:    equ VARS+6          ; the column job: world column,
cj_x:      equ VARS+7          ;   destination x and page,
cj_page:   equ VARS+8
cj_row:    equ VARS+9          ;   next row (16 = no job)
d_page:    equ VARS+10         ; V9938: the shown page,
d_base:    equ VARS+11         ;   its base (word),
b_state:   equ VARS+13         ;   the build: 0 none, 1 copy to issue, 2 column, 3 ready
b_dir:     equ VARS+14         ;   its direction (+1 / -1)
b_base:    equ VARS+15         ;   its base (word)
tu_bank:   equ VARS+17
tu_left:   equ VARS+18         ; word
cmd_t:     equ VARS+32         ; 15 bytes: the tile HMMM block
cmd_p:     equ VARS+48         ; 15 bytes: the page-build HMMM block

        org 04000h
        db "AB"
        dw init
        ds 12, 0
        db "ROM_KON5"               ; (4010h: the mapper's tag, Konami SCC: the MSX Pico+ firmware
                                    ;  starts the ROM with it as a sure detection, as in robocop2)

init:
        di
        ld sp,0F380h
        call page2_rom
        di
        call vdp_detect
        call screen_init
        call tiles_upload
        call map_load
        call tag_show
        ld hl,cmd_tile0
        ld de,cmd_t
        ld bc,15
        ldir
        ld hl,0
        ld (cam_x),hl
        ld a,1
        ld (auto_dir),a
        ld a,16
        ld (cj_row),a
        ld a,(is9958)
        or a
        jr z,init38
        call v58_start
        ld bc,06201h        ; R#1: display on, VBL interrupt, 16x16 sprites
        call wrreg
main58:
        halt
        call v58_show
        call feed
        call step
        call move
        ld (cam_x),hl
        call v58_columns
        jr main58

init38:
        call v38_start
        ld bc,06201h
        call wrreg
main38:
        halt
        call v38_show
        call v38_work
        call camera38
        jr main38

; --- the cartridge's slot in page 2 (8000h-BFFFh)
page2_rom:
        call RSLREG
        rrca
        rrca
        and 3
        ld c,a
        ld b,0
        ld hl,EXPTBL
        add hl,bc
        ld a,(hl)
        and 080h
        or c
        ld c,a
        inc hl
        inc hl
        inc hl
        inc hl
        ld a,(hl)
        and 00Ch
        or c
        ld h,080h
        jp ENASLT

; --- VDP basics
vdp_detect:
        ld a,1
        out (VDP_CTRL),a
        ld a,08Fh
        out (VDP_CTRL),a
        in a,(VDP_CTRL)
        rrca
        and 01Fh
        ld (is9958),a
        xor a
        out (VDP_CTRL),a
        ld a,08Fh
        out (VDP_CTRL),a
        ret

wrreg:                          ; B = value, C = register
        di
        ld a,b
        out (VDP_CTRL),a
        ld a,c
        or 080h
        out (VDP_CTRL),a
        ei
        ret

vdp_busy:                       ; A bit 0 = CE (S#2), interrupts kept short
        di
        ld a,2
        out (VDP_CTRL),a
        ld a,08Fh
        out (VDP_CTRL),a
        in a,(VDP_CTRL)
        ld b,a
        xor a
        out (VDP_CTRL),a
        ld a,08Fh
        out (VDP_CTRL),a
        ei
        ld a,b
        ret

vdp_wait:
        call vdp_busy
        rrca
        jr c,vdp_wait
        ret

vdp_cmd:                        ; HL -> 15 bytes for R#32-R#46, after the VDP is idle
        push hl
        call vdp_wait
        pop hl
vdp_cmd_go:                     ; the same, the caller having seen the VDP idle
        di
        ld a,32
        out (VDP_CTRL),a
        ld a,080h+17
        out (VDP_CTRL),a
        ld bc,0F00h+VDP_IND
        otir
        ei
        ret

screen_init:
        ld hl,regtab
si_loop:
        ld a,(hl)
        cp 0FFh
        jr z,si_r9
        ld c,a
        inc hl
        ld b,(hl)
        inc hl
        push hl
        call wrreg
        pop hl
        jr si_loop
si_r9:
        ld a,(RG9SAV)
        or 080h                 ; 212 lines, the machine's own 50/60 Hz
        ld b,a
        ld c,9
        call wrreg
        ld bc,00010h            ; R#16 = 0: the palette from colour 0
        call wrreg
        di
        ld hl,palette
        ld bc,02000h+VDP_PAL
        otir
        ei
        ld hl,cmd_clear
        call vdp_cmd
        jp vdp_wait
regtab:
        db 1,022h               ; display off, VBL interrupt, 16x16 sprites
        db 0,006h               ; G4 = SCREEN 5
        db 2,01Fh               ; page 0
        db 5,0F7h,11,003h       ; sprite colours at 1F800h, attributes at 1FA00h (mode 2),
        db 6,03Eh               ;  patterns at 1F000h: past the tile cache, off the stage's pages
        db 7,000h               ; border colour 0
        db 8,00Ah               ; 64K-chip VRAM, sprites off (on for a test build's tag)
        db 18,000h
        db 23,VIEW_Y
        db 0FFh
cmd_clear:                      ; HMMV of pages 0-1 with colour 0
        db 0,0,0,0, 0,0,0,0, 0,1, 0,2, 0, 0, 0C0h
cmd_tile0:                      ; HMMM 16x16 (SX, SY, DX, DY filled in)
        db 0,0,0,0, 0,0,0,0, 16,0, 16,0, 0, 0, 0D0h

; --- a test build's tag ("TEST n", tools/mkrom.py --tag n): three hardware sprites with the text in
; the palette's lightest entry over three with a bar in its darkest, at the top left, so that it
; reads over any part of the stage. None in a product build (TAG = 0). Y = the line + R#23 - 1.
tag_show:
        ld a,TAG
        or a
        ret z
        di
        ld hl,01F000h & 03FFFh      ; patterns: 3 text + 1 bar (4 x 32 bytes) at 1F000h
        ld a,07h
        call vram_at
        ld hl,tag_pat
        ld bc,08000h+VDP_DATA
        otir
        ld hl,01F800h & 03FFFh      ; colours: the text's 3 sprites, then the bars' 3
        ld a,07h
        call vram_at
        ld bc,03000h+TAG_FG
        call tg_fill
        ld bc,03000h+TAG_BG
        call tg_fill
        ld hl,01FA00h & 03FFFh      ; attributes: text over bars, then the end mark
        ld a,07h
        call vram_at
        ld hl,tag_sat
        ld bc,01900h+VDP_DATA
        otir
        ei
        ld bc,00808h                ; R#8: sprites on
        jp wrreg
tg_fill:                        ; B bytes of colour C to VRAM
        ld a,c
        out (VDP_DATA),a
        djnz tg_fill
        ret
tag_sat:
        db 4+VIEW_Y-1,16,0,0, 4+VIEW_Y-1,32,4,0, 4+VIEW_Y-1,48,8,0
        db 4+VIEW_Y-1,16,12,0, 4+VIEW_Y-1,32,12,0, 4+VIEW_Y-1,48,12,0, 216

vram_at:                        ; A = A16-A14, HL = A13-A0: VRAM writes from there (interrupts off)
        out (VDP_CTRL),a
        ld a,08Eh
        out (VDP_CTRL),a
        ld a,l
        out (VDP_CTRL),a
        ld a,h
        and 03Fh
        or 040h
        out (VDP_CTRL),a
        ret

; --- the tile cache: TILE_BYTES from bank TILE_BANK on, into VRAM 10000h (page 2) on
tiles_upload:
        di
        ld a,4
        out (VDP_CTRL),a
        ld a,08Eh               ; R#14 = 4: A16-A14 of 10000h
        out (VDP_CTRL),a
        xor a
        out (VDP_CTRL),a
        ld a,040h               ; write from 10000h
        out (VDP_CTRL),a
        ld a,TILE_BANK
        ld (tu_bank),a
        ld hl,TILE_BYTES
        ld (tu_left),hl
tu_loop:
        ld a,(tu_bank)
        ld (BANK_8000),a
        inc a
        ld (BANK_A000),a
        inc a
        ld (tu_bank),a
        ld hl,(tu_left)
        ld de,16384
        or a
        sbc hl,de
        jr c,tu_last
        ld (tu_left),hl
        ld de,16384
        call tu_send
        ld hl,(tu_left)
        ld a,h
        or l
        jr nz,tu_loop
        jr tu_done
tu_last:
        ld de,(tu_left)
        call tu_send
tu_done:
        ret
tu_send:                        ; DE bytes from 8000h to VRAM
        ld hl,08000h
tus1:
        ld a,(hl)
        out (VDP_DATA),a
        inc hl
        dec de
        ld a,d
        or e
        jr nz,tus1
        ret

map_load:
        ld a,MAP_BANK
        ld (BANK_8000),a
        inc a
        ld (BANK_A000),a
        ld hl,08000h
        ld de,MAPRAM
        ld bc,MAP_COLS*32
        ldir
        ret

; --- the column job: the 16 tiles of world column cj_col to (cj_x, cj_page)
col_start:                      ; A = world column; cj_x, cj_page set
        ld (cj_col),a
        xor a
        ld (cj_row),a
        ret

feed:                           ; once the VDP is idle, issue the job's tiles in a row
        ld a,(cj_row)               ; (each waits for the one before: about 0.75 VBL in all;
        cp 16                       ; one tile a frame made a column take 16 frames)
        ret nc
        call vdp_busy
        rrca
        ret c                       ; busy, as with a page build's copy: next frame
fd_go:
        call issue_tile
        ld hl,cj_row
        inc (hl)
        ld a,(hl)
        cp 16
        ret nc
        call vdp_wait
        jr fd_go

col_now:                        ; A = world column: draw it and wait (start-up only)
        call col_start
cn1:
        call feed
        ld a,(cj_row)
        cp 16
        jr c,cn1
        ret

issue_tile:
        ld a,(cj_col)
        ld l,a
        ld h,0
        add hl,hl
        ld de,MAPRAM
        add hl,de
        ld a,(cj_row)
        or a
        jr z,it2
        ld b,a
        ld de,MAP_COLS*2
it1:
        add hl,de
        djnz it1
it2:
        ld e,(hl)
        inc hl
        ld d,(hl)               ; DE = the tile
        ld a,e
        and 15
        rlca
        rlca
        rlca
        rlca
        ld (cmd_t),a            ; SX = 16 (n mod 16)
        ld a,e
        and 0F0h
        ld (cmd_t+2),a          ; SY = 512 + 16 (n / 16)
        ld a,d
        add a,2
        ld (cmd_t+3),a
        ld a,(cj_x)
        ld (cmd_t+4),a          ; DX
        ld a,(cj_row)
        rlca
        rlca
        rlca
        rlca
        ld (cmd_t+6),a          ; DY = 16 row, on page cj_page
        ld a,(cj_page)
        ld (cmd_t+7),a
        ld hl,cmd_t
        jp vdp_cmd_go

; --- the camera's step: -1, 0, +1 (A), from the cursor keys, joystick 1 or the automatic run
step:
        xor a
        call GTSTCK
        or a
        jr nz,st_in
        ld a,1
        call GTSTCK
        or a
        jr nz,st_in
        ld a,(auto_dir)
        ret
st_in:
        cp 2
        jr c,st_none
        cp 5
        jr c,st_right
        cp 6
        jr c,st_none
        ld a,0FFh
        ret
st_right:
        ld a,1
        ret
st_none:
        xor a
        ret

move:                           ; A = step: HL = cam_x + step within [0, CAM_MAX]
        ld hl,(cam_x)
        or a
        ret z
        jp p,mv_right
        ld a,h
        or l
        jr nz,mv_left
        ld a,1
        ld (auto_dir),a
        ret
mv_left:
        dec hl
        ret
mv_right:
        push hl
        ld de,CAM_MAX
        or a
        sbc hl,de
        pop hl
        jr c,mv_r1
        ld a,0FFh
        ld (auto_dir),a
        ret
mv_r1:
        inc hl
        ret

cx_of:                          ; A = cam_x / 16
        ld hl,(cam_x)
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

; --- V9958: the ring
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

v58_target:                     ; A = world column: cj_x, cj_page of its ring slot
        push af
        and 15
        rlca
        rlca
        rlca
        rlca
        ld (cj_x),a
        pop af
        rrca
        rrca
        rrca
        rrca
        and 1
        ld (cj_page),a
        ret

v58_show:                       ; R#26 = (ring + 7) / 8, R#27 = 8 R#26 - ring (ring = cam_x mod 512)
        ld hl,(cam_x)
        ld a,h
        and 1
        ld h,a
        ld de,7
        add hl,de
        srl h
        rr l
        srl h
        rr l
        srl h
        rr l                    ; L = coarse (0-64)
        ld a,l
        and 63
        ld b,a
        ld c,26
        push hl
        call wrreg
        pop hl
        ld a,l
        add a,a
        add a,a
        add a,a
        ld b,a
        ld a,(cam_x)
        ld c,a
        ld a,b
        sub c
        and 7
        ld b,a
        ld c,27
        jp wrreg

v58_columns:                    ; keep [cx - 1, cx + 17] drawn, one new column at a time
        ld a,(cj_row)
        cp 16
        ret c                   ; a column is still being drawn
        call cx_of
        ld l,a                  ; L = cx
        add a,17
        cp MAP_COLS
        jr c,v58c1
        ld a,MAP_COLS-1
v58c1:
        ld b,a                  ; B = the highest column wanted
        ld a,(col_hi)
        cp b
        jr nc,v58c_left
        inc a
        ld (col_hi),a
        push af
        call v58_target
        pop af
        call col_start
        ld a,(col_hi)
        sub 31
        ret c
        ld b,a
        ld a,(col_lo)
        cp b
        ret nc
        ld a,b
        ld (col_lo),a
        ret
v58c_left:
        ld a,l
        or a
        jr z,v58c2
        dec a                   ; cx - 1
v58c2:
        ld b,a                  ; B = the lowest column wanted
        ld a,(col_lo)
        cp b
        ret z
        ret c
        dec a
        ld (col_lo),a
        push af
        call v58_target
        pop af
        call col_start
        ld a,(col_lo)
        add a,31
        ld b,a
        ld a,(col_hi)
        cp b
        ret c
        ld a,b
        ld (col_hi),a
        ret

; --- V9938: two pages, R#18 and the page builds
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

v38_show:                       ; R#2 = the shown page, R#18 = shift d_base - cam_x
        ld a,(d_page)
        rrca
        rrca
        rrca                    ; page bit to bit 5
        or 01Fh
        ld b,a
        ld c,2
        call wrreg
        ld hl,(d_base)
        ld de,(cam_x)
        or a
        sbc hl,de               ; s = d_base - cam_x (-7..+8)
        ld a,l
        add a,7
        xor 7
        and 15
        ld b,a
        ld c,18
        jp wrreg

v38_work:                       ; advance the build of the other page
        ld a,(b_state)
        cp 1
        jr z,vw_copy
        cp 2
        ret nz
        call feed
        ld a,(cj_row)
        cp 16
        ret c
        ld a,3
        ld (b_state),a
        ret
vw_copy:                        ; HMMM: the shown page shifted by 16 px into the other one
        call vdp_busy
        rrca
        ret c
        ld hl,cmd_page
        ld de,cmd_p
        ld bc,15
        ldir
        ld a,(d_page)
        ld (cmd_p+3),a          ; SY = 256 shown page
        xor 1
        ld (cmd_p+7),a          ; DY = 256 other page
        ld (cj_page),a
        ld a,(b_dir)
        dec a
        jr nz,vw_left
        ld a,16                 ; right: page x 16-255 -> 0-239, the new column at 240
        ld (cmd_p),a
        ld a,240
        ld (cj_x),a
        ld hl,(b_base)
        ld de,240
        add hl,de
        jr vw_go
vw_left:
        ld a,16                 ; left: page x 0-239 -> 16-255, the new column at 0
        ld (cmd_p+4),a
        xor a
        ld (cj_x),a
        ld hl,(b_base)
vw_go:
        ld a,l                  ; world column = HL / 16
        srl h
        rra
        srl h
        rra
        srl h
        rra
        srl h
        rra
        push af
        ld hl,cmd_p
        call vdp_cmd_go
        pop af
        call col_start
        ld a,2
        ld (b_state),a
        ret
cmd_page:                       ; HMMM 240 x 256 (SX, SY, DX, DY filled in)
        db 0,0,0,0, 0,0,0,0, 240,0, 0,1, 0, 0, 0D0h

camera38:                       ; the camera's next x, flipping pages or waiting for the build
        call step
        or a
        ret z
        ld c,a                  ; C = direction
        ld a,(b_dir)
        cp c
        jr z,c38_move
        ; the direction changed: rebuild on the other side (the build's page is not shown)
        ld a,c
        ld (b_dir),a
        ld a,16
        ld (cj_row),a
        ld hl,(d_base)
        ld de,16
        bit 7,c
        jr nz,c38_back
        add hl,de
        jr c38_set
c38_back:
        or a
        sbc hl,de
c38_set:
        ld (b_base),hl
        ld a,1
        ld (b_state),a
        call c38_bounds
c38_move:
        ld a,c
        call move               ; HL = the wanted x
        ld de,(d_base)
        push hl
        or a
        sbc hl,de               ; HL = x - d_base
        ld a,l
        add a,8                 ; in range when x - d_base is -8..+7
        cp 16
        pop hl
        jr nc,c38_flip
        ld (cam_x),hl
        ret
c38_flip:                       ; the shown page cannot reach x: flip if the build is ready
        ld a,(b_state)
        cp 3
        ret nz                  ; not ready: the camera waits
        ld (cam_x),hl
        ld a,(d_page)
        xor 1
        ld (d_page),a
        ld hl,(b_base)
        ld (d_base),hl
        ld de,16                ; the next build, in the same direction
        ld a,(b_dir)
        bit 7,a
        jr nz,c38_fb
        add hl,de
        jr c38_fs
c38_fb:
        or a
        sbc hl,de
c38_fs:
        ld (b_base),hl
        ld a,1
        ld (b_state),a
c38_bounds:                     ; no build beyond the stage: [0, CAM_MAX]
        ld hl,(b_base)
        bit 7,h
        jr nz,c38_none
        ld de,CAM_MAX+1
        or a
        sbc hl,de
        ret c
c38_none:
        xor a
        ld (b_state),a
        ret

        include "pal.inc"
        include "tag.inc"
