; ROBOCOP (Data East, 1988) on the MSX2, MSX2+ and turbo R: the game (docs/PORT_PLAN.md).
; M2: RoboCop walks, crouches, jumps, punches and draws his gun in stage 1, the camera following him
; as the arcade's does.
;
; Frame: the game logic runs every second VBL (30 Hz at 60 Hz, 25 Hz at 50 Hz; the arcade's runs at
; 28.72 Hz). A tick moves the camera by the step the last tick decided, runs RoboCop, writes his
; sprites into the sprite tables' back buffer and leaves the display registers in nx_*: the VBL hook
; (H.TIMI) sets them all in the same VBL, scroll and sprite tables together. Between ticks the main
; loop feeds the VDP (one tile command at a time, never waiting on it).
;
; Play field (M1's engines):
; - V9958 (MSX2+, turbo R): a 512-pixel ring on pages 0+1 (R#25 SP2 + MSK); R#26/R#27 show the
;   camera. The columns from cx-1 to cx+17 (cx = camera / 16) are kept drawn from the tile cache.
; - V9938 (MSX2): two display pages. The shown one holds the world from its base B (a multiple of
;   16) and R#18 shifts it by B - X (-7..+8 px); the other is built with base B +- 16 (one HMMM of
;   the shown page shifted by 16 px, then the new column). Past [B - 8, B + 7] the display flips to
;   it; if the build is not done the camera waits at the edge.
; - The tile cache is VRAM pages 2-3 from 10000h (tile n at x = 16 (n mod 16), y = 512 + 16 (n/16)).
;
; Sprites (sprite mode 2): two sets of tables, swapped by the VBL hook (R#5, R#6):
;   set 0: patterns 1F000h, colours 1F800h, attributes 1FA00h; set 1: 1E000h, 1E800h, 1EA00h.
; A test build's tag takes attributes 0-2 and pattern slots 60-62 in both; the shots follow (SPR0,
; three rows), then RoboCop (RSPR0):
; his composition (tools/msxsprites.py) in OR pairs, his patterns and colours uploaded when it
; changes, his attributes every tick.
;
; RoboCop's logic is ported from the 68000 (docs/ARCADE_ANALYSIS.md, "RoboCop"; names from
; analysis/main_68k.sym). Positions are the arcade's world pixels in 16.8 fixed point; the map's
; column 0 is world x 256, the page's line 0 world y 256.
;
; Konami SCC MegaROM: banks 0-1 hold this code at 4000h; data banks are mapped at 8000h/A000h.
        include "rom.inc"

VDP_DATA:  equ 098h
VDP_CTRL:  equ 099h
VDP_PAL:   equ 09Ah
VDP_IND:   equ 09Bh
ENASLT:    equ 0024h
GTSTCK:    equ 00D5h
GTTRIG:    equ 00D8h
RSLREG:    equ 0138h
NEWKEY:    equ 0FBE5h
EXPTBL:    equ 0FCC1h
H_TIMI:    equ 0FD9Fh
RG9SAV:    equ 0FFE8h
BANK_8000: equ 09000h
BANK_A000: equ 0B000h
MAPRAM:    equ 0C000h          ; MAP_COLS x 16 words
VARS:      equ 0E000h
VIEW_Y:    equ 22              ; R#23: the stage's first displayed line (212 of its 256 shown)
CAM_MAX:   equ MAP_COLS*16-256
WORLD_X0:  equ 256             ; the arcade's world x of the map's column 0
WORLD_Y0:  equ 256             ; the arcade's world y of the page's line 0
FLOOR_Y:   equ 480             ; stage 1's street (world y of RoboCop's feet)
GUN_X:     equ 985             ; provisional: the gun is drawn here (logged, docs/ARCADE_ANALYSIS.md)
        if TAG
SPR0:      equ 3               ; the shots' first attribute (the tag has 0-2: its text)
        else
SPR0:      equ 0
        endif

; --- RAM
is9958:    equ VARS            ; 0 = V9938, else V9958
cam_x:     equ VARS+1          ; word: the map's x at the screen's left edge (world x - 256)
col_lo:    equ VARS+3          ; V9958: the drawn columns [col_lo, col_hi]
col_hi:    equ VARS+4
cj_col:    equ VARS+5          ; the column job: map column,
cj_x:      equ VARS+6          ;   destination x and page,
cj_page:   equ VARS+7
cj_row:    equ VARS+8          ;   next row (16 = no job)
d_page:    equ VARS+9          ; V9938: the shown page,
d_base:    equ VARS+10         ;   its base (word),
b_state:   equ VARS+12         ;   the build: 0 none, 1 copy to issue, 2 column, 3 ready
b_dir:     equ VARS+13         ;   its direction (+1 / -1)
b_base:    equ VARS+14         ;   its base (word)
tu_bank:   equ VARS+16
tu_left:   equ VARS+17         ; word
vbl_count: equ VARS+19         ; +1 every VBL (the hook)
last_tick: equ VARS+20
show_pending: equ VARS+21      ; 1: nx_* wait for the next VBL
nx_a:      equ VARS+22         ; V9958 R#26 / V9938 R#2
nx_b:      equ VARS+23         ; V9958 R#27 / V9938 R#18
nx_r5:     equ VARS+24
nx_r6:     equ VARS+25
spr_set:   equ VARS+26         ; the sprite set shown (or about to be)
set_comp:  equ VARS+27         ; 2 bytes: the composition each set holds (FFh: none)
cam_rem:   equ VARS+29         ; the camera's distance still to go (player_camera's $FFB266)
cam_step:  equ VARS+30         ; the camera's step for the next tick
old_timi:  equ VARS+32         ; 5 bytes: H.TIMI before us (chained)
joy:       equ VARS+40         ; the arcade's $FF8DD0: bit 0 up, 1 down, 2 left, 3 right, 4 attack, 5 jump
joy_new:   equ VARS+41         ; $FF8DD1
joy_old:   equ VARS+42         ; $FF8DD2
fire_held: equ VARS+43         ; $FF8DD4
rx_f:      equ VARS+44         ; RoboCop's x: fraction,
rx:        equ VARS+45         ;   world pixels (word)
ry_f:      equ VARS+47         ; his y
ry:        equ VARS+48
r_state:   equ VARS+50         ; $FFB240
r_next:    equ VARS+51         ; $FFB241
r_f236:    equ VARS+52         ; $FFB236: 0 shot, 1 punch, 4 ledge, 5 jump from the ground, 6 change pending
r_f237:    equ VARS+53         ; $FFB237: 7 state set up, 1 falling, 0 facing left in the air
r_dir:     equ VARS+54         ; $FFB244
r_aim:     equ VARS+55         ; $FFB245
r_walk:    equ VARS+56         ; $FFB24C
r_walk2:   equ VARS+57         ; $FFB24D
r_pphase:  equ VARS+58         ; $FFB253: the punch's phase
r_ptime:   equ VARS+59         ; $FFB25D
r_v254:    equ VARS+60         ; word: the jump's fall speed
r_v258:    equ VARS+62         ; word: the jump's lift
r_push:    equ VARS+64         ; word, 8.8: the jump's push ($FFB256)
r_steer:   equ VARS+66         ; word, 8.8: steering in the air ($FFB25A)
r_gun:     equ VARS+68         ; 0: no gun ($FFB3C6 bit 7 set)
r_seq:     equ VARS+69         ; $FFB3CA bits 0-1: 1 = the gun draw
r_lift:    equ VARS+70         ; $FFB252
r_legs:    equ VARS+71         ; the frames to show: legs, torso, mirrored,
r_torso:   equ VARS+72
r_left:    equ VARS+73
r_body:    equ VARS+74         ;   or a whole-body frame (FFh: none)
r_comp:    equ VARS+75         ; the composition
anchor_x:  equ VARS+76         ; his anchor on the sprite plane: x,
anchor_y:  equ VARS+77         ;   and page line
seq_last:  equ VARS+78         ; the sequence's last step ($FFB257)
cmd_t:     equ VARS+80         ; 15 bytes: the tile HMMM block
cmd_p:     equ VARS+96         ; 15 bytes: the page-build HMMM block
                               ; (VARS+112 to +199: free since sat_buf moved; it was 88 bytes, and 19
                               ; sprites of his and 3 shots wrote its 216 over the first shot's aim:
                               ; the shot went any way, the user on test9)
shots:     equ VARS+200        ; 3 shots ($FFB286): aim (FFh: free), x (fraction, word), y (the same), age
SHOT_LEN:  equ 8
NSHOTS:    equ 3               ; weapon 0: three on screen at most ($185E2)
RSPR0:     equ SPR0+NSHOTS     ; RoboCop's first attribute (the shots have 3, in front of him; defined
                               ; after NSHOTS: z80asm takes an equ's forward reference as 0)
r_24a:     equ VARS+224        ; $FFB24A: ticks to the next shot
r_24b:     equ VARS+225        ; $FFB24B: shots still to fire
r_nshots:  equ VARS+226        ; $FFB249: shots on screen
r_flash:   equ VARS+227        ; 1: the muzzle flash shows this tick
n_robo:    equ VARS+228        ; RoboCop's sprites this tick
SHOT_SLOT: equ 55              ; the shots' patterns (5, tools/msxsprites.py SHOTS) in both sets
spr_base:  equ VARS+229        ; word: the sprite plane's left edge (cam_x; V9938: d_base)
n_shotspr: equ VARS+231        ; the shots drawn this tick
shot_kinds: equ VARS+232       ; 3 bytes: their kinds (SHOTS order)
grade:     equ VARS+236        ; the colour grade shown (pal.inc, tools/msxgrade.py)
pal_pending: equ VARS+237      ; 1: the VBL hook writes that grade's palette with the next display
anchor16:  equ VARS+238        ; word: his anchor's x on the sprite plane, 16 bits (it may leave 0-255)
MAXSPR:    equ 20              ; his sprites a composition, at most (tools/msxsprites.py asserts it)
row_src:   equ VARS+256        ; MAXSPR x 4: each of his rows this tick: the pool entry (bank, offset
                               ; word) its colours come from, its EC bit (80h: x -32..-1)
set_rows:  equ row_src+4*MAXSPR ; 2 x (1 + 4 MAXSPR): the rows each set's colour table holds (count,
                               ; then as row_src)
SET_ROWS:  equ 1+4*MAXSPR
MAXEN:     equ 14              ; an enemy's rows, at most (tools/msxenemies.py: 14)
ENE_SLOT:  equ 28              ; the enemy's first pattern slot (RoboCop's take 0-27)
sat_buf:   equ set_rows+2*SET_ROWS ; 4 (NSHOTS + MAXSPR + MAXEN) + 1 bytes: the shots', RoboCop's and
                               ; the enemy's attributes, 4 bytes each, then 216
rec_n:     equ sat_buf+4*(MAXSPR+NSHOTS+MAXEN)+1 ; his record's main entries
rec_m:     equ rec_n+1         ; its tail: the pairs' one-layer versions
rec_tail:  equ rec_m+1         ; word: the tail's address (8000h window)
cut_mask:  equ rec_tail+2      ; word: bit t, the pair whose one-layer version is the tail's t, cut
last_cut:  equ cut_mask+2      ; FFh: the pair of the A just read is cut (its B is left out)
rs_pat:    equ last_cut+1      ; the pattern number of the row being built
en_on:     equ rs_pat+1        ; the enemy slot (the cap's one): 0 free
en_type:   equ en_on+1         ; its type ($01, $2B)
en_x:      equ en_type+1       ; word: world x (as rx)
en_y:      equ en_x+2          ; word: world y (as ry)
en_frame:  equ en_y+2          ; its frame (+$12, from 1)
en_face:   equ en_frame+1      ; its facing (+$14 bit 0)
en_pic:    equ en_face+1       ; its picture (tools/msxenemies.py's id)
en_tick:   equ en_pic+1        ; (the test enemy's animation counter)
n_en:      equ en_tick+1       ; its rows this tick
en_ay:     equ n_en+1          ; its anchor's page line (low byte)
en_ax:     equ en_ay+1         ; word: its anchor's x on the sprite plane
en_setpic: equ en_ax+2         ; 2 bytes: the picture whose patterns each set holds (FFh: none)
en_rsrc:   equ en_setpic+2     ; MAXEN x 4: its rows' pool entries (bank, offset word) and EC bits
flip_wait: equ VARS+240        ; V9938: 1 from a page flip until the VBL hook shows it
HIDE_Y:    equ VIEW_Y+216      ; a sprite wholly off the screen: display line y + 1 - R#23 = 217, under
                               ; the 212 lines (and 216 after the y 216 rule's move, still under them)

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
        call sprites_init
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
        ld a,16
        ld (cj_row),a
        call robo_init
        ld a,(is9958)
        or a
        jr z,init38
        call v58_start
        jr init_go
init38:
        call v38_start
init_go:
        call hook_install
        ld bc,06201h        ; R#1: display on, VBL interrupt, 16x16 sprites
        call wrreg
        ld a,(vbl_count)
        ld (last_tick),a
main:
        call wait_tick
        call tick
        jr main

; --- the frame
wait_tick:                      ; feed the VDP until two VBLs have passed since the last tick and the
        call feed_step          ; last display update is on screen
        ld a,(show_pending)
        or a
        jr nz,wait_tick
        ld a,(last_tick)
        ld b,a
        ld a,(vbl_count)
        sub b
        cp 2
        jr c,wait_tick
        ld a,(vbl_count)
        ld (last_tick),a
        ret

tick:
        ld a,(is9958)
        or a
        jr nz,tk_go
        call cam_ready38        ; V9938: while the page the camera needs is still being built, the
        jr nz,tk_held           ; game holds its tick (robocop2's cam_lock): RoboCop never runs ahead
tk_go:                          ; of the picture to be thrown back when the camera catches up
        call camera_apply
        call read_input
        call robocop
        call feed38
        if TAG
        call en_test
        endif
        call shots_move
        call robo_frames_comp
        call robo_sprites
        call feed38
        call camera_decide
        jp show_set
tk_held:
        ret

feed38:                         ; V9938: the page build is fed between the tick's stages too
        ld a,(is9958)
        or a
        ret nz
        jp feed_step

cam_ready38:                    ; V9938: Z when this tick's camera step can be shown: within the page
        ld a,(cam_step)         ; shown, or the next page built, or none to come (the stage's end:
        or a                    ; camera_apply waits at the edge); NZ while it is being built
        ret z
        ld e,a
        ld d,0
        ld hl,(cam_x)
        add hl,de
        push hl
        ld de,CAM_MAX+1
        or a
        sbc hl,de
        pop hl
        jr c,cr1
        ld hl,CAM_MAX
cr1:
        ld de,(d_base)
        or a
        sbc hl,de
        ld a,l
        add a,8
        cp 16
        jr nc,cr2
        xor a
        ret
cr2:
        ld a,(b_state)
        cp 3
        ret z
        or a
        ret

hook_install:
        di
        ld hl,H_TIMI
        ld de,old_timi
        ld bc,5
        ldir
        ld a,0C3h
        ld (H_TIMI),a
        ld hl,vbl_hook
        ld (H_TIMI+1),hl
        ei
        ret

vbl_hook:                       ; H.TIMI (the BIOS's interrupt routine has saved the registers)
        push af
        ld hl,vbl_count
        inc (hl)
        ld a,(show_pending)
        or a
        jr z,vh_done
        ld a,(is9958)
        or a
        ld bc,26*256+27         ; V9958: R#26, R#27
        jr nz,vh_scroll
        ld bc,2*256+18          ; V9938: R#2, R#18
vh_scroll:
        ld a,(nx_a)
        out (VDP_CTRL),a
        ld a,b
        or 080h
        out (VDP_CTRL),a
        ld a,(nx_b)
        out (VDP_CTRL),a
        ld a,c
        or 080h
        out (VDP_CTRL),a
        ld a,(nx_r5)
        out (VDP_CTRL),a
        ld a,080h+5
        out (VDP_CTRL),a
        ld a,(nx_r6)
        out (VDP_CTRL),a
        ld a,080h+6
        out (VDP_CTRL),a
        ld a,(pal_pending)      ; a new colour grade (a test build's keys 1-3) shows with this display
        or a
        jr z,vh_applied
        xor a
        ld (pal_pending),a
        out (VDP_CTRL),a        ; R#16 = 0: the palette from colour 0
        ld a,080h+16
        out (VDP_CTRL),a
        ld a,(grade)
        rrca
        rrca
        rrca                    ; x 32 (the grade < 8)
        ld c,a
        ld b,0
        ld hl,pal_grades
        add hl,bc
        ld bc,02000h+VDP_PAL
        otir
vh_applied:                     ; (the checks' breakpoint: a tick's display is now set, RAM matches it)
        xor a
        ld (show_pending),a
        ld (flip_wait),a
vh_done:
        pop af
        jp old_timi

show_set:                       ; the tick's display: scroll registers and the sprite set just written
        ld a,(spr_set)
        xor 1
        ld (spr_set),a
        ld bc,0F73Eh            ; set 0: R#5 F7h (attributes 1FA00h), R#6 3Eh (patterns 1F000h)
        jr z,ss1
        ld bc,0D73Ch            ; set 1: R#5 D7h (1EA00h), R#6 3Ch (1E000h)
ss1:
        ld a,b
        ld (nx_r5),a
        ld a,c
        ld (nx_r6),a
        ld a,(is9958)
        or a
        jr z,ss38
        call v58_regs
        jr ss_go
ss38:
        call v38_regs
ss_go:
        ld a,b
        ld (nx_a),a
        ld a,c
        ld (nx_b),a
        ld a,1
        ld (show_pending),a
        ret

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
        db 5,0F7h,11,003h       ; sprite set 0: colours 1F800h, attributes 1FA00h (mode 2),
        db 6,03Eh               ;  patterns 1F000h
        db 7,000h               ; border colour 0
        db 8,008h               ; 64K-chip VRAM, sprites on
        db 18,000h
        db 23,VIEW_Y
        db 0FFh
cmd_clear:                      ; HMMV of pages 0-1 with colour 0
        db 0,0,0,0, 0,0,0,0, 0,1, 0,2, 0, 0, 0C0h
cmd_tile0:                      ; HMMM 16x16 (SX, SY, DX, DY filled in)
        db 0,0,0,0, 0,0,0,0, 16,0, 16,0, 0, 0, 0D0h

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
        ei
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

; --- the column job: the 16 tiles of map column cj_col to (cj_x, cj_page)
col_start:                      ; A = map column; cj_x, cj_page set
        ld (cj_col),a
        xor a
        ld (cj_row),a
        ret

feed_one:                       ; one tile of the column job, if the VDP is idle
        call vdp_busy
        rrca
        ret c
        call issue_tile
        ld hl,cj_row
        inc (hl)
        ret

col_now:                        ; A = map column: draw it and wait (start-up only)
        call col_start
cn1:
        call feed_one
        ld a,(cj_row)
        cp 16
        jr c,cn1
        jp vdp_wait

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

feed_step:                      ; the VDP's next bit of play-field work, never waiting on it
        ld a,(is9958)
        or a
        jr z,fs38
        ld a,(cj_row)
        cp 16
        jp c,feed_one
        jp v58_columns
fs38:
        ld a,(b_state)
        cp 1
        jr z,fs38_copy
        cp 2
        ret nz
        ld a,(cj_row)
        cp 16
        jp c,feed_one
        ld a,3
        ld (b_state),a
        ret
fs38_copy:                      ; the flip that freed the other page must be on screen first
        ld a,(flip_wait)
        or a
        ret nz
        call vdp_busy
        rrca
        ret c
        jp v38_copy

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

v58_target:                     ; A = map column: cj_x, cj_page of its ring slot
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

v58_regs:                       ; B = R#26 = (ring + 7) / 8, C = R#27 = 8 R#26 - ring (ring = cam_x mod 512)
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
        ld a,l
        add a,a
        add a,a
        add a,a
        ld c,a
        ld a,(cam_x)
        ld d,a
        ld a,c
        sub d
        and 7
        ld c,a
        ret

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

v38_regs:                       ; B = R#2 (the shown page), C = R#18 (shift d_base - cam_x)
        ld a,(d_page)
        rrca
        rrca
        rrca                    ; page bit to bit 5
        or 01Fh
        ld b,a
        ld hl,(d_base)
        ld de,(cam_x)
        or a
        sbc hl,de               ; s = d_base - cam_x (-7..+8)
        ld a,l
        add a,7
        xor 7
        and 15
        ld c,a
        ret

v38_copy:                       ; HMMM: the shown page shifted by 16 px into the other one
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
        ld a,l                  ; map column = HL / 16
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
cmd_page:                       ; HMMM 240 x 224, lines 16-239 (SX, the pages, DX filled in): the lines
        db 0,0,16,0, 0,0,16,0, 240,0, 224,0, 0, 0, 0D0h   ; R#23 shows (22-233), not the page's 256

; --- the camera (player_camera, $18772): it keeps RoboCop's anchor within 136 px of the left edge,
; moving at most 6 px a tick; in stage 1 it never moves back.
camera_decide:
        ld a,(cam_rem)
        or a
        jr nz,cd_step
        ld hl,(rx)
        ld de,WORLD_X0+136
        or a
        sbc hl,de
        ld de,(cam_x)
        or a
        sbc hl,de               ; HL = (anchor) - 136
        jr c,cd_step
        jp m,cd_step
        ld a,h
        or a
        ld a,0FFh
        jr nz,cd_set
        ld a,l
cd_set:
        ld (cam_rem),a
cd_step:
        ld a,(cam_rem)
        cp 7
        jr c,cd_all
        ld a,6
cd_all:
        ld (cam_step),a
        ld b,a
        ld a,(cam_rem)
        sub b
        ld (cam_rem),a
        ret

camera_apply:                   ; cam_x += cam_step, within [0, CAM_MAX]
        ld a,(cam_step)
        or a
        ret z
        ld e,a
        ld d,0
        ld hl,(cam_x)
        add hl,de
        push hl
        ld de,CAM_MAX+1
        or a
        sbc hl,de
        pop hl
        jr c,ca1
        ld hl,CAM_MAX
ca1:
        ld a,(is9958)
        or a
        jr z,ca38
        ld (cam_x),hl
        ret
ca38:                           ; the shown page reaches [d_base - 8, d_base + 7]
        ld de,(d_base)
        push hl
        or a
        sbc hl,de
        ld a,l
        add a,8
        cp 16
        pop hl
        jr nc,ca38_flip
        ld (cam_x),hl
        ret
ca38_flip:
        ld a,(b_state)
        cp 3
        jr nz,ca38_wait
        ld (cam_x),hl
        ld a,1
        ld (flip_wait),a
        ld a,(d_page)
        xor 1
        ld (d_page),a
        ld hl,(b_base)
        ld (d_base),hl
        ld de,16                ; the next build, in the same direction (right in stage 1)
        add hl,de
        ld (b_base),hl
        ld a,1
        ld (b_state),a
        ld hl,(b_base)          ; no build beyond the stage
        ld de,CAM_MAX+1
        or a
        sbc hl,de
        ret c
        xor a
        ld (b_state),a
        ret
ca38_wait:                      ; not built yet: the camera waits at the page's edge
        ld hl,(d_base)
        ld de,7
        add hl,de
        ld (cam_x),hl
        ret

; --- inputs: joystick 1 or the keyboard (cursor keys, SPACE attacks, M jumps); joystick button A
; attacks, B jumps. As read_inputs ($18A2): joy_new = newly pressed, attack held 48 ticks repeats.
        if TAG
cut_keys:                       ; a test build: key 4 held cuts all his pairs to their one-layer
        ld hl,0                 ; versions (to check them on the screen)
        ld a,(NEWKEY)
        bit 4,a
        jr nz,ck1
        dec hl
ck1:
        ld (cut_mask),hl
        ret

grade_keys:                     ; a test build: keys 1-3 (keyboard row 0 bits 1-3, 0 = pressed) choose
        ld a,(NEWKEY)           ; the colour grade, to compare them on a real display
        ld c,0
        bit 1,a
        jr z,gk_set
        inc c
        bit 2,a
        jr z,gk_set
        inc c
        bit 3,a
        ret nz
gk_set:
        ld a,(grade)
        cp c
        ret z
        ld a,c
        ld (grade),a
        ld a,1
        ld (pal_pending),a
        ret
        endif

read_input:
        if TAG
        call grade_keys
        call cut_keys
        endif
        ld a,1
        call GTSTCK
        or a
        jr nz,ri1
        xor a
        call GTSTCK
ri1:
        ld e,a
        ld d,0
        ld hl,stick_bits
        add hl,de
        ld c,(hl)
        push bc
        ld a,1
        call GTTRIG
        pop bc
        or a
        jr nz,ri_att
        push bc
        xor a
        call GTTRIG
        pop bc
        or a
        jr z,ri2
ri_att:
        set 4,c
ri2:
        push bc
        ld a,3
        call GTTRIG
        pop bc
        or a
        jr nz,ri_jmp
        ld a,(NEWKEY+4)
        bit 2,a                 ; M
        jr nz,ri3
ri_jmp:
        set 5,c
ri3:
        ld a,c
        ld (joy),a
        ld hl,joy_old
        ld b,(hl)               ; B = last tick's
        ld (hl),c
        ld a,b
        cpl
        and c
        ld (joy_new),a
        ld hl,fire_held         ; attack held over 48 ticks counts as a new press
        ld a,b
        and c
        and 010h
        jr z,ri_rel
        inc (hl)
        ld a,(hl)
        cp 48
        ret c
        ld (hl),0
        ld hl,joy_new
        set 4,(hl)
        ret
ri_rel:
        ld (hl),0
        ret
stick_bits:                     ; GTSTCK 0-8 -> up 1, down 2, left 4, right 8
        db 0, 1, 1+8, 8, 2+8, 2, 2+4, 4, 1+4

; --- RoboCop (task_1a, $17B50)
robo_init:
        ld hl,384               ; logged at control (docs/ARCADE_ANALYSIS.md)
        ld (rx),hl
        ld hl,FLOOR_Y
        ld (ry),hl
        xor a
        ld (rx_f),a
        ld (ry_f),a
        ld (r_state),a
        ld (r_f236),a
        ld (r_f237),a
        ld (r_walk),a
        ld (r_walk2),a
        ld (r_gun),a
        ld (r_seq),a
        ld (joy_old),a
        ld (fire_held),a
        ld (r_24a),a
        ld (r_24b),a
        ld (r_nshots),a
        ld (r_flash),a
        ld a,0FFh
        ld (shots),a
        ld (shots+SHOT_LEN),a
        ld (shots+2*SHOT_LEN),a
        ld a,2
        ld (r_aim),a
        ld a,8
        ld (r_dir),a
        ret

robocop:
        ld a,(r_f236)           ; player_state_apply: a change asked last tick
        bit 6,a
        jr z,rc1
        res 6,a
        ld (r_f236),a
        ld a,(r_next)
        ld (r_state),a
        xor a
        ld (r_f237),a
rc1:
        ld a,(r_state)
        or a
        jp z,st_ground
        dec a
        jp z,st_air
        ret

; state 0, on the ground (player_st0, $17BBC)
st_ground:
        ld a,(r_f237)
        bit 7,a
        jr nz,sg1
        or 080h                 ; set up ($17EC0): no punch, no jump flag
        ld (r_f237),a
        ld a,(r_f236)
        and 0D9h
        ld (r_f236),a
        xor a
        ld (r_walk2),a
sg1:
        ld a,(r_seq)
        or a
        jp nz,sg_seq
        ld a,(r_gun)            ; provisional trigger of the gun draw (to be the stage's event)
        or a
        jr nz,sg2
        ld hl,(rx)
        ld de,GUN_X
        or a
        sbc hl,de
        jr c,sg2
        ld a,1
        ld (r_seq),a
        jp sg_seq
sg2:
        call do_aim
        call r_move
        call r_clamp
        call r_attack
        call fr_ground
        jp r_jumpcheck

do_aim:                         ; player_aim ($18036)
        ld a,(joy)
        and 0Fh
        ld c,a
        ld a,(r_gun)
        or a
        jr nz,ra1
        res 0,c                 ; no gun: up is ignored
ra1:
        ld b,0
        ld hl,dir_tab
        add hl,bc
        ld a,(hl)
        ld (r_dir),a
        cp 4
        jr nz,ra2
        ld a,(r_aim)
        or a
        jr nz,ra2
        ld a,2
        ld (r_aim),a
ra2:
        ld hl,aim_tab
        add hl,bc
        ld a,(hl)
        cp 0FFh
        ret z
        ld hl,r_aim
        cp (hl)
        ret z
        ld (hl),a
        ld hl,r_f236
        res 0,(hl)              ; a turn cancels the shot
        ret
dir_tab:                        ; $180E4: the direction by joystick (ground)
        db 8, 0, 4, 8, 6, 6, 4, 8, 2, 2, 4, 8, 8, 8, 8, 8
aim_tab:                        ; $18164: the aim by joystick (FFh: keep)
        db 0FFh, 0, 0FFh, 0FFh, 6, 7, 6, 0FFh, 2, 1, 2, 0FFh, 0FFh, 0FFh, 0FFh, 0FFh

r_move:                         ; player_move ($18290): 2 px a tick right (direction 2) or left (6)
        ld a,(r_dir)
        cp 2
        ld de,0200h
        jr z,add_rx
        cp 6
        ret nz
        ld de,0FE00h
add_rx:                         ; rx += DE (signed 8.8)
        ld a,d
        rla
        sbc a,a
        ld c,a
        ld hl,rx_f
        ld a,(hl)
        add a,e
        ld (hl),a
        inc hl
        ld a,(hl)
        adc a,d
        ld (hl),a
        inc hl
        ld a,(hl)
        adc a,c
        ld (hl),a
        ret

add_ry:                         ; ry += DE (signed 8.8)
        ld a,d
        rla
        sbc a,a
        ld c,a
        ld hl,ry_f
        ld a,(hl)
        add a,e
        ld (hl),a
        inc hl
        ld a,(hl)
        adc a,d
        ld (hl),a
        inc hl
        ld a,(hl)
        adc a,c
        ld (hl),a
        ret

r_clamp:                        ; player_clamp ($18450): x within (camera + 16, camera + 240]
        ld hl,(cam_x)
        ld de,WORLD_X0+16
        add hl,de               ; the left edge (world)
        ld de,(rx)
        or a
        sbc hl,de
        jr c,rcl_right          ; edge < x
        add hl,de
        ld (rx),hl
        xor a
        ld (rx_f),a
        ret
rcl_right:
        ld hl,(cam_x)
        ld de,WORLD_X0+240
        add hl,de
        ld de,(rx)
        or a
        sbc hl,de
        ret nc                  ; x <= edge
        add hl,de
        ld (rx),hl
        xor a
        ld (rx_f),a
        ret

r_attack:                       ; player_attack ($184D6): a punch without the gun, else weapon 0
        ld a,(r_f236)
        bit 1,a
        ret nz                  ; punching
        bit 0,a
        jr nz,rat_go            ; a shot under way
        ld a,(joy_new)
        bit 4,a
        ret z
        ld a,(r_gun)
        or a
        jr z,rat_punch          ; ($FFB3C6 & $84: no gun; an enemy close comes with M3)
        ld a,(r_nshots)
        cp NSHOTS
        ret nc
        xor a
        ld (r_24a),a
        inc a
        ld (r_24b),a            ; one shot a press ($185E6; sound 7 with M4)
        ld hl,r_f236
        set 0,(hl)
rat_go:
        ld a,(r_24a)
        or a
        jr nz,rat_dec
        ld a,(r_24b)
        or a
        jr nz,rat_fire
        ld hl,r_f236
        res 0,(hl)
        ret
rat_fire:
        dec a
        ld (r_24b),a
        call shot_new
        ld a,3
        ld (r_24a),a
rat_dec:
        ld hl,r_24a
        dec (hl)
        ret
rat_punch:
        ld hl,r_f236
        set 1,(hl)
        xor a
        ld (r_pphase),a
        ld (r_ptime),a
        ret

; --- the shots (weapon 0: player_shot_0 $185FE, task_0d $11120)
shot_new:                       ; a shot from the gun's muzzle ($186B2: table $186F4, 11 lower crouched)
        ld hl,shots
        ld b,NSHOTS
        ld de,SHOT_LEN
sn1:
        ld a,(hl)
        cp 0FFh
        jr z,sn2
        add hl,de
        djnz sn1
        ret
sn2:
        push hl
        pop ix
        ld a,(r_aim)
        ld (ix+0),a
        add a,a
        ld e,a
        ld d,0
        ld hl,muzzle
        add hl,de
        ld e,(hl)               ; dx (signed)
        inc hl
        ld a,(hl)               ; dy (signed)
        ld b,a
        ld a,(r_dir)
        cp 4
        ld a,b
        jr nz,sn3
        add a,11
sn3:
        ld c,a                  ; C = dy
        ld a,e
        ld hl,(rx)
        call add_signed
        ld (ix+2),l
        ld (ix+3),h
        ld a,c
        ld hl,(ry)
        call add_signed
        ld (ix+5),l
        ld (ix+6),h
        xor a
        ld (ix+1),a
        ld (ix+4),a
        ld (ix+7),a
        ld hl,r_nshots
        inc (hl)
        ret
add_signed:                     ; HL += A (signed)
        ld e,a
        rla
        sbc a,a
        ld d,a
        add hl,de
        ret
muzzle:                         ; $186F4 by aim: dx, dy
        db 4,-64, 28,-60, 20,-44, 0,0, 0,0, 0,0, -20,-44, -16,-60
shot_vel:                       ; weapon 0's speed by aim (measured: docs/ARCADE_ANALYSIS.md), 8.8
        dw 0, -01000h, 00880h, -00B40h, 00C00h, 0, 0, 0
        dw 0, 0, 0, 0, -00C00h, 0, -00880h, -00B40h

shots_move:                     ; each shot moves, then goes once off the screen
        ld ix,shots
        ld b,NSHOTS
sm1:
        push bc
        ld a,(ix+0)
        cp 0FFh
        jr z,sm_next
        add a,a
        add a,a
        ld e,a
        ld d,0
        ld hl,shot_vel
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        push hl
        push ix
        pop hl
        inc hl                  ; x
        call add_88
        pop hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        push ix
        pop hl
        inc hl
        inc hl
        inc hl
        inc hl                  ; y
        call add_88
        inc (ix+7)
        ; off the screen: the centre left of the camera + 8 or past it + 263, or above line 8
        ld l,(ix+2)
        ld h,(ix+3)
        ld de,(cam_x)
        or a
        sbc hl,de
        ld de,WORLD_X0+8
        or a
        sbc hl,de
        jr c,sm_kill
        ld a,h
        or a
        jr nz,sm_kill
        ld l,(ix+5)
        ld h,(ix+6)
        ld de,WORLD_Y0+8
        or a
        sbc hl,de
        jr c,sm_kill
        ld a,h
        or a
        jr z,sm_next
sm_kill:
        ld (ix+0),0FFh
        ld hl,r_nshots
        dec (hl)
sm_next:
        ld de,SHOT_LEN
        add ix,de
        pop bc
        djnz sm1
        ret
add_88:                         ; (HL: fraction, word) += DE (signed 8.8)
        ld a,d
        rla
        sbc a,a
        ld c,a
        ld a,(hl)
        add a,e
        ld (hl),a
        inc hl
        ld a,(hl)
        adc a,d
        ld (hl),a
        inc hl
        ld a,(hl)
        adc a,c
        ld (hl),a
        ret

r_jumpcheck:                    ; $181F2: jump pressed, not crouched -> state 1
        ld a,(r_f236)
        bit 6,a
        ret nz
        ld a,(joy_new)
        bit 5,a
        ret z
        ld a,(r_dir)
        cp 4
        ret z
        ld hl,r_f236
        ld a,(hl)
        or 060h
        ld (hl),a
        ld a,1
        ld (r_next),a
        ret

sg_seq:                         ; the gun draw: frames $2F + step, 4 ticks a step ($17BBC, $19086)
        ld a,(r_f237)
        bit 6,a
        jr nz,sq1
        or 040h
        ld (r_f237),a
        xor a
        ld (r_walk),a
        ld (r_walk2),a
        ld a,8
        ld (seq_last),a
sq1:
        ld a,(r_walk)
        add a,02Fh
        ld (r_body),a
        call fr_left
        ld hl,r_walk2
        ld a,(hl)
        inc a
        and 3
        ld (hl),a
        jr nz,sq2
        ld hl,r_walk
        inc (hl)
sq2:
        ld a,(seq_last)
        ld b,a
        ld a,(r_walk)
        cp b
        ret c
        ret z
        ld a,1                  ; done: the gun is out
        ld (r_gun),a
        xor a
        ld (r_seq),a
        ld (r_walk2),a
        ld a,4
        ld (r_walk),a
        ld a,(r_f237)
        and 0AFh
        ld (r_f237),a
        ret

; state 1, in the air (player_st1, $17D6C)
st_air:
        ld a,(r_f237)
        bit 7,a
        jr nz,sa1
        ; player_jump_start ($18C66) with the lift $580 and the push $180
        xor a
        ld (rx_f),a
        ld (ry_f),a
        ld h,a
        ld l,a
        ld (r_v254),hl
        ld (r_push),hl
        ld (r_steer),hl
        ld de,0580h
        ld (r_v258),de
        ld bc,0180h             ; BC = the push
        ld a,(r_f236)
        bit 5,a
        jr nz,sj1
        ld (r_v254),de          ; not from the ground (a fall): no lift, half the push
        ld a,(r_f237)
        or 2
        ld (r_f237),a
        ld bc,00C0h
sj1:
        ld a,(r_aim)
        or a
        jr nz,sj2
        ld a,2
        ld (r_aim),a
sj2:
        cp 4
        jr c,sj3
        ld a,(r_f237)
        or 1
        ld (r_f237),a
        xor a
        sub c
        ld c,a
        ld a,0
        sbc a,b
        ld b,a                  ; BC = -BC
sj3:
        ld a,(r_dir)
        and 7
        jr z,sj4
        ld a,(r_f236)
        bit 4,a
        jr nz,sj4
        ld (r_push),bc
sj4:
        ld a,(r_f237)
        or 080h
        ld (r_f237),a
        ld a,(r_f236)
        and 0CFh                ; jump-from-ground and ledge flags off
        ld (r_f236),a
        xor a
        ld (r_walk),a
sa1:
        ; $18D6C: the aim and the steering from the joystick
        ld a,(joy)
        and 0Fh
        ld c,a
        ld b,0
        ld a,(r_gun)
        or a
        jr nz,sa2
        ld a,c                  ; no gun: up, up-left and up-right keep the aim ($222)
        cp 1
        jr z,sa3
        cp 5
        jr z,sa3
        cp 9
        jr z,sa3
sa2:
        ld hl,aim_tab
        add hl,bc
        ld a,(hl)
        cp 0FFh
        jr z,sa3
        ld (r_aim),a
sa3:
        ld a,c
        and 0Ch
        ld hl,0
        cp 4
        jr nz,sa4
        ld hl,0FE80h            ; left: -1.5 px
sa4:
        cp 8
        jr nz,sa5
        ld hl,0180h             ; right: +1.5 px
sa5:
        ld (r_steer),hl
        ; $18DB6: x += steering + push; the fall speed grows by 100 a tick
        ex de,hl
        call add_rx
        ld de,(r_push)
        call add_rx
        ld hl,(r_v254)
        ld de,100
        add hl,de
        ld (r_v254),hl
        ld de,(r_v258)
        or a
        sbc hl,de               ; HL = v254 - v258 = the speed (8.8)
        jp m,sa6
        ld a,(r_f237)
        or 2                    ; falling now
        ld (r_f237),a
sa6:
        ld de,(ry)
        push de
        ex de,hl
        call add_ry
        pop de                  ; DE = the old y
        ld hl,(ry)
        or a
        sbc hl,de               ; HL = new - old
        jr c,sa7
        jp m,sa7
        ld a,h
        or a
        jr nz,sa_cap
        ld a,l
        cp 5
        jr c,sa7
sa_cap:                         ; a fall of more than 4 px: 4
        ld hl,4
        add hl,de
        ld (ry),hl
        xor a
        ld (ry_f),a
sa7:
        call r_clamp
        call r_attack
        ; $18B1E: landing on the street (stage 1: flat at FLOOR_Y)
        ld a,(r_f237)
        bit 1,a
        jr z,sa8
        ld hl,(ry)
        ld de,FLOOR_Y
        or a
        sbc hl,de
        jr c,sa8
        ld hl,(ry)
        ld a,l
        and 0F8h
        ld l,a
        ld (ry),hl
        xor a
        ld (ry_f),a
        ld hl,r_f236
        set 6,(hl)
        xor a
        ld (r_next),a
sa8:
        ld a,014h               ; legs in the air
        ld (r_legs),a
        xor a
        ld (r_lift),a
        call fr_left
        jp fr_torso

; --- RoboCop's frames (player_frames, $18E8C)
fr_left:                        ; mirrored when the aim is 4 or more
        ld a,0FFh
        ld (r_body),a
        ld a,(r_seq)
        or a
        jr z,fl1
        ld a,(r_walk)
        add a,02Fh
        ld (r_body),a
fl1:
        ld a,(r_aim)
        cp 4
        ld a,0
        jr c,fl2
        inc a
fl2:
        ld (r_left),a
        ret

fr_ground:                      ; legs ($18FF4), lift ($19060), torso
        ld a,(r_aim)
        or a
        jr z,fg2
        ld a,(r_dir)
        cp 8
        jr z,fg2
        cp 4
        jr z,fg2
        ld hl,r_walk2
        ld a,(hl)
        inc a
        and 1
        ld (hl),a
        jr nz,fg2
        ld hl,r_walk
        ld a,(hl)
        inc a
        and 7
        ld (hl),a
fg2:
        ld a,(r_dir)
        cp 4
        jr nz,fg3
        ld a,013h               ; crouched
        ld (r_legs),a
        ld a,0F5h
        ld (r_lift),a
        jr fg4
fg3:
        ld a,(r_walk)
        ld b,a
        add a,0Ah
        ld (r_legs),a
        ld a,b
        and 2
        jr z,fg3b
        ld a,0FFh
fg3b:
        ld (r_lift),a
fg4:
        call fr_left
fr_torso:                       ; player_torso ($18EEC)
        ld a,(r_f236)
        bit 1,a
        jr z,ft_arms
        ld a,(r_pphase)         ; punching: $15 + phase, 4 ticks a phase
        add a,015h
        cp 018h
        jr nz,ft1
        ld a,016h               ; ($18 is $16's twin)
ft1:
        ld (r_torso),a
        xor a
        ld (r_flash),a
        ld hl,r_ptime
        ld a,(hl)
        inc a
        ld (hl),a
        cp 4
        ret c
        ld (hl),0
        ld hl,r_pphase
        ld a,(hl)
        inc a
        and 3
        ld (hl),a
        ret nz
        ld hl,r_f236
        res 1,(hl)
        ret
ft_arms:
        xor a
        ld (r_flash),a
        ld a,(r_gun)
        or a
        ld a,048h               ; no gun
        jr z,ft2
        ld a,(r_f236)           ; firing: the flash while $FFB24A >= 2 ($18F2E)
        bit 0,a
        jr z,ft_aim
        ld a,(r_24a)
        cp 2
        jr c,ft_aim
        ld a,1
        ld (r_flash),a
ft_aim:
        ld a,(r_aim)            ; the gun's torso by aim ($18FE4), never mirrored
        ld e,a
        ld d,0
        ld hl,gun_torso
        add hl,de
        ld a,(hl)
ft2:
        ld (r_torso),a
        ret
gun_torso:
        db 4, 1, 0, 0, 0, 2, 2, 3

; the composition of the frames
robo_frames_comp:
        ld a,SPR_BANK
        ld (BANK_8000),a
        ld a,(r_left)
        ld e,a
        ld d,0
        ld a,(r_body)
        cp 0FFh
        jr z,rfc_pose
        ld l,a
        ld h,0
        add hl,hl
        add hl,de
        ld de,08000h+SPR_BODY
        add hl,de
        ld a,(hl)
        cp 0FFh                 ; (not converted: keep the last)
        ret z
        ld (r_comp),a
        ret
rfc_pose:
        ld a,(r_torso)
        ld hl,torso_slots
        ld bc,9
        cpir
        ld a,8
        sub c                   ; the torso's slot
        add a,a
        ld b,a
        ld a,(r_flash)
        add a,b
        add a,a
        add a,e                 ; 4 slot + 2 flash + mirrored
        ld e,a
        ld a,(r_legs)
        sub 0Ah
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl               ; 64 bytes a legs frame
        add hl,de
        ld de,08000h+SPR_LOOK
        add hl,de
        ld a,(hl)
        cp 0FFh
        ret z
        ld (r_comp),a
        ret
torso_slots:                    ; tools/msxsprites.py TORSOS
        db 048h, 000h, 001h, 002h, 003h, 004h, 015h, 016h, 017h

; --- RoboCop's sprites: the composition into the back set, his attributes every tick
rec_of:                         ; A = composition: HL = its record (mapped at 8000h), B = its main
                                ; entries (n); HL -> m, then the entries (tools/msxsprites.py FORMAT)
        ld l,a
        ld h,0
        ld e,l
        ld d,h
        add hl,hl
        add hl,de
        ld a,SPR_BANK
        ld (BANK_8000),a
        ld de,08000h
        add hl,de
        ld a,(hl)
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        add a,SPR_BANK
        ld (BANK_8000),a
        ld hl,08000h
        add hl,de
        ld b,(hl)
        inc hl
        ret

robo_sprites:
        ; his attributes: y = line + dy - 1, x = anchor + dx on the sprite plane, in 16 bits. A
        ; sprite partly off the left edge (x -32..-1) takes the early clock (EC: bit 7 of its colour
        ; rows) and x + 32; one wholly off the screen goes under the display, keeping its attribute
        ; (the colour rows go with the attribute). The VDP itself cuts one at the right edge.
        ld hl,(ry)
        ld a,l
        ld (anchor_y),a         ; world y - 256: the page line (low byte)
        ld hl,(rx)
        ld de,WORLD_X0
        or a
        sbc hl,de
        ld a,(is9958)
        or a
        ld de,(cam_x)
        jr nz,rs3
        ld de,(d_base)          ; V9938: R#18 moves the sprites with the picture
rs3:
        ld (spr_base),de
        or a
        sbc hl,de
        ld (anchor16),hl
        ld a,l
        ld (anchor_x),a
rs_shots:                       ; the shots: one row each, centred on them (a free one under the display)
        ld de,sat_buf
        xor a
        ld (n_shotspr),a
        ld ix,shots
        ld b,NSHOTS
rs_s1:
        push bc
        ld a,(ix+0)
        cp 0FFh
        jr z,rs_s8
        ld l,(ix+2)
        ld h,(ix+3)
        ld bc,WORLD_X0+8
        or a
        sbc hl,bc
        ld bc,(spr_base)
        or a
        sbc hl,bc               ; x on the sprite plane
        jr c,rs_s8
        ld a,h
        or a
        jr nz,rs_s8
        ld a,(ix+5)             ; the page line (y - 256), less 8, less 1
        sub 9
        cp 216
        jr nz,rs_s2
        dec a                   ; (a lone shot moves a line rather than end the table)
rs_s2:
        ld (de),a
        inc de
        ld a,l
        ld (de),a
        inc de
        ld a,(ix+0)
        ld c,a
        ld b,0
        ld hl,shot_kind
        add hl,bc
        ld c,(hl)               ; the kind
        ld hl,shot_kinds
        ld a,(n_shotspr)
        add a,l
        ld l,a
        ld a,h
        adc a,0
        ld h,a
        ld (hl),c
        ld a,c
        add a,SHOT_SLOT
        add a,a
        add a,a
        ld (de),a
        inc de
        xor a
        ld (de),a
        inc de
        ld hl,n_shotspr
        inc (hl)
        jr rs_s9
rs_s8:                          ; a free shot (or off the screen): its row under the display
        ld a,HIDE_Y
        ld (de),a
        inc de
        xor a
        ld (de),a
        inc de
        ld a,SHOT_SLOT*4
        ld (de),a
        inc de
        xor a
        ld (de),a
        inc de
        ld hl,shot_kinds        ; (its colours: any kind's)
        ld a,(n_shotspr)
        add a,l
        ld l,a
        ld a,h
        adc a,0
        ld h,a
        ld (hl),0
        ld hl,n_shotspr
        inc (hl)
rs_s9:
        ld bc,SHOT_LEN
        add ix,bc
        pop bc
        djnz rs_s1
        ld a,(r_comp)
        call rec_of             ; B = n
        ld a,b
        ld (rec_n),a
        ld a,(hl)
        ld (rec_m),a
        inc hl
        push hl
        pop ix                  ; IX -> the first main entry (6 bytes each)
        ld e,b
        ld d,0
        push hl
        ld h,d
        ld l,e
        add hl,hl
        add hl,de
        add hl,hl               ; 6 n
        pop de
        add hl,de
        ld (rec_tail),hl        ; the tail (5 bytes an entry)
        xor a
        ld (last_cut),a
        ld (n_robo),a
        ld de,sat_buf+4*NSHOTS
        ld iy,row_src
        ld c,0                  ; the entry's index: its pattern slot
rs_y:
        push bc
        ld a,(ix+5)             ; its link
        cp 040h
        jr nz,rs_y1
        ld a,(last_cut)         ; the B of a pair: left out with its pair cut
        or a
        jp nz,rs_skip
        jr rs_own
rs_y1:
        bit 7,a
        jr z,rs_own             ; a box of one layer
        and 07Fh
        call cut_test           ; NZ: the pair t is cut
        jr z,rs_own
        ld l,a                  ; its one-layer version: the tail's t, slot n + t
        ld h,0
        push de
        ld e,l
        ld d,h
        add hl,hl
        add hl,hl
        add hl,de               ; 5 t
        ld de,(rec_tail)
        add hl,de
        pop de
        ld b,a
        ld a,(hl)
        ld (iy+0),a
        inc hl
        ld a,(hl)
        ld (iy+1),a
        inc hl
        ld a,(hl)
        ld (iy+2),a
        ld a,(rec_n)
        add a,b                 ; slot n + t
        jr rs_emit
rs_own:
        ld a,(ix+2)
        ld (iy+0),a
        ld a,(ix+3)
        ld (iy+1),a
        ld a,(ix+4)
        ld (iy+2),a
        pop bc
        push bc
        ld a,c                  ; slot i
rs_emit:
        add a,a
        add a,a
        ld (rs_pat),a           ; its pattern: slot x 4
        ld a,(anchor_y)
        add a,(ix+0)
        dec a
        ld (de),a               ; y
        ld a,(ix+1)             ; dx
        ld l,a
        rla
        sbc a,a
        ld h,a
        ld bc,(anchor16)
        add hl,bc               ; x, 16 bits
        ld b,0                  ; its EC bit
        ld a,h
        or a
        jr z,rs_x               ; 0-255
        inc a
        jr nz,rs_hide           ; 256 on, or far left
        ld a,l
        cp 0E0h
        jr c,rs_hide            ; left of -32
        add a,32
        ld l,a
        ld b,080h               ; -32..-1: EC draws it 32 px to the left
        jr rs_x
rs_hide:
        ld a,HIDE_Y
        ld (de),a
        ld l,0
rs_x:
        ld (iy+3),b
        inc de
        ld a,l
        ld (de),a               ; x
        inc de
        ld a,(rs_pat)
        ld (de),a
        inc de
        xor a
        ld (de),a
        inc de
        ld bc,4
        add iy,bc
        ld hl,n_robo
        inc (hl)
rs_skip:
        ld bc,6
        add ix,bc
        pop bc
        inc c
        dec b
        jp nz,rs_y
        ld a,(n_robo)
        ld c,a
        ; no attribute may hold y 216 (it ends the table): then the whole of him moves up a line
        push de
        ld b,c
        ld hl,sat_buf+4*NSHOTS
rs_216:
        ld a,(hl)
        cp 216
        jr z,rs_up
        inc hl
        inc hl
        inc hl
        inc hl
        djnz rs_216
        jr rs_216x
rs_up:
        ld a,(n_robo)
        ld b,a
        ld hl,sat_buf+4*NSHOTS
rs_up1:
        dec (hl)
        inc hl
        inc hl
        inc hl
        inc hl
        djnz rs_up1
rs_216x:
        pop de
        call en_rows            ; the enemy's rows after his (n_en)
        ld a,216
        ld (de),a
        call rs_upload          ; his patterns and colours into the set being written: E = the set
        push de
        call en_upload          ; the enemy's
        pop de
        push de
        ld a,e
        or a
        ld hl,03A00h+4*SPR0     ; 1FA00h
        jr z,rs4
        ld hl,02A00h+4*SPR0     ; 1EA00h
rs4:
        ld a,(n_en)
        ld b,a
        ld a,(n_robo)
        add a,b
        add a,NSHOTS
        add a,a
        add a,a
        inc a
        ld b,a                  ; 4 (shots + his + the enemy's) + 1 bytes
        di
        ld a,7
        call vram_at
        ei
        ld hl,sat_buf
        ld c,VDP_DATA
        otir
        pop de
        ld a,e                  ; the shots' colours: their rows, before RoboCop's
        or a
        ld hl,03800h+16*SPR0    ; 1F800h
        jr z,rs5
        ld hl,02800h+16*SPR0    ; 1E800h
rs5:
        di
        ld a,7
        call vram_at
        ei
        ld a,SPR_BANK
        ld (BANK_8000),a
        ld a,(n_shotspr)
        ld b,a
        ld hl,shot_kinds
rs_sc:
        push bc
        ld a,(hl)
        inc hl
        push hl
        ld l,a
        ld h,0
        ld e,l
        ld d,h
        add hl,hl
        add hl,de
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl               ; 48 kind
        ld de,08000h+SPR_SHOTS+32
        add hl,de
        ld bc,01000h+VDP_DATA
        otir
        pop hl
        pop bc
        djnz rs_sc
        ret
; --- the enemy (M3): one slot, drawn after RoboCop from tools/msxenemies.py's records
en_rec:                         ; HL = the enemy's record (its bank at 8000h), B = its main entries
        ld a,ENE_BANK
        ld (BANK_8000),a
        ld hl,08000h            ; the type table: type, frames, first id (word)
        ld a,(en_type)
        ld b,ENE_TYPES
er1:
        cp (hl)
        jr z,er2
        inc hl
        inc hl
        inc hl
        inc hl
        djnz er1
        ld b,0                  ; (a type without pictures: nothing drawn)
        ret
er2:
        inc hl
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)               ; its first picture
        ld a,(en_frame)
        dec a
        add a,a
        ld l,a
        ld h,0
        ld a,(en_face)
        and 1
        add a,l
        ld l,a
        add hl,de               ; the picture: first + 2 (frame - 1) + facing
        ld a,l
        ld (en_pic),a
        ld e,l
        ld d,h
        add hl,hl
        add hl,de               ; 3 id
        ld de,08000h+ENE_INDEX
        add hl,de
        ld a,(hl)
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        add a,ENE_BANK
        ld (BANK_8000),a
        ld hl,08000h
        add hl,de
        ld b,(hl)
        inc hl                  ; -> m
        ret

en_rows:                        ; DE -> sat_buf after RoboCop's rows: the enemy's rows (all its
        xor a                   ; layers: its pairs are never cut), n_en
        ld (n_en),a
        ld a,(en_on)
        or a
        ret z
        push de
        call en_rec             ; B = n
        pop de
        ld a,b
        or a
        ret z
        ld a,(n_robo)           ; the table's 32: what is left after the tag, the shots and him
        add a,SPR0+NSHOTS
        neg
        add a,32
        cp b
        jr nc,enr0
        ld b,a                  ; (the budget keeps this from happening; never more than fits)
        or a
        ret z
        ld a,0FFh               ; (part of the picture: neither set holds the whole of it)
        ld (en_setpic),a
        ld (en_setpic+1),a
enr0:
        inc hl                  ; -> the first main entry
        push hl
        pop ix
        ld hl,(en_y)
        ld a,l
        ld (en_ay),a
        ld hl,(en_x)
        push de
        ld de,WORLD_X0
        or a
        sbc hl,de
        ld de,(spr_base)
        or a
        sbc hl,de
        pop de
        ld (en_ax),hl
        ld iy,en_rsrc
        ld c,0
enr1:
        push bc
        ld a,(ix+2)
        ld (iy+0),a
        ld a,(ix+3)
        ld (iy+1),a
        ld a,(ix+4)
        ld (iy+2),a
        ld a,(en_ay)
        add a,(ix+0)
        dec a
        ld (de),a               ; y
        ld a,(ix+1)
        ld l,a
        rla
        sbc a,a
        ld h,a
        ld bc,(en_ax)
        add hl,bc
        ld b,0
        ld a,h
        or a
        jr z,enr3
        inc a
        jr nz,enr2
        ld a,l
        cp 0E0h
        jr c,enr2
        add a,32
        ld l,a
        ld b,080h
        jr enr3
enr2:
        ld a,HIDE_Y
        ld (de),a
        ld l,0
enr3:
        ld (iy+3),b
        inc de
        ld a,l
        ld (de),a               ; x
        inc de
        pop bc
        push bc
        ld a,c
        add a,ENE_SLOT
        add a,a
        add a,a
        ld (de),a               ; pattern
        inc de
        xor a
        ld (de),a
        inc de
        ld bc,4
        add iy,bc
        ld bc,6
        add ix,bc
        ld hl,n_en
        inc (hl)
        pop bc
        inc c
        djnz enr1
        ld a,(n_en)             ; no row may hold y 216: then the whole of it moves up a line
        ld b,a
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        ex de,hl
        or a
        sbc hl,de
        ex de,hl                ; DE -> its first row
        push de
        push bc
enr4:
        ld a,(de)
        cp 216
        jr z,enr5
        inc de
        inc de
        inc de
        inc de
        djnz enr4
        pop bc
        jr enr7
enr5:
        pop bc
        pop de
        push de
enr6:
        ld a,(de)
        dec a
        ld (de),a
        inc de
        inc de
        inc de
        inc de
        djnz enr6
enr7:
        pop de                  ; DE -> after its rows
        ld a,(n_en)
        add a,a
        add a,a
        add a,e
        ld e,a
        ld a,d
        adc a,0
        ld d,a
        ret

en_upload:                      ; E = the set: the enemy's patterns (a new picture) and its colour rows
        ld a,(n_en)
        or a
        ret z
        ld d,0
        ld hl,en_setpic
        add hl,de
        ld a,(en_pic)
        cp (hl)
        jr z,enu_col
        ld (hl),a
        ld a,e
        or a
        ld hl,03000h+ENE_SLOT*32
        jr z,enu1
        ld hl,02000h+ENE_SLOT*32
enu1:
        push de
        di
        ld a,7
        call vram_at
        ei
        ld a,(n_en)
        ld b,a
        ld hl,en_rsrc
enu2:
        push bc
        push hl
        call pool_src_e
        ex de,hl
        ld bc,02000h+VDP_DATA
        otir
        pop hl
        ld bc,4
        add hl,bc
        pop bc
        djnz enu2
        pop de
enu_col:                        ; its colour rows after RoboCop's: each tick (its place moves with his)
        ld a,(n_robo)
        add a,RSPR0
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld a,e
        or a
        ld bc,03800h
        jr z,enu3
        ld bc,02800h
enu3:
        add hl,bc
        di
        ld a,7
        call vram_at
        ei
        ld a,(n_en)
        ld b,a
        ld hl,en_rsrc
enu4:
        push bc
        push hl
        call pool_src_e
        ld a,(hl)               ; its EC bit
        ex de,hl
        ld bc,32
        add hl,bc
        or a
        jr nz,enu5
        ld bc,01000h+VDP_DATA
        otir
        jr enu7
enu5:
        ld c,a
        ld b,16
enu6:
        ld a,(hl)
        or c
        out (VDP_DATA),a
        inc hl
        djnz enu6
enu7:
        pop hl
        ld bc,4
        add hl,bc
        pop bc
        djnz enu4
        ret

pool_src_e:                     ; as pool_src, for the enemies' pool (blob ENE)
        ld a,(hl)
        add a,ENE_BANK
        ld (BANK_A000),a
        inc hl
        ld e,(hl)
        inc hl
        ld a,(hl)
        add a,0A0h
        ld d,a
        inc hl
        ret

        if TAG
en_test:                        ; a test build's thug: comes from x 760 when RoboCop passes x 560,
        ld a,(en_on)            ; walks to 48 px from him (frames 1-4, 4 ticks each), then stands
        or a                    ; (frame 7); key 5 held: it stays where it is
        jr nz,et2
        ld hl,(rx)
        ld de,560
        or a
        sbc hl,de
        ret c
        ld a,1
        ld (en_on),a
        ld (en_type),a
        ld (en_frame),a
        ld (en_face),a
        xor a
        ld (en_tick),a
        ld hl,760
        ld (en_x),hl
        ld hl,FLOOR_Y-1         ; (the thugs walk the street at y 479: their soles on his line)
        ld (en_y),hl
        ret
et2:
        ld a,(NEWKEY)
        bit 5,a
        ret z
        ld hl,(en_x)
        ld de,(rx)
        or a
        sbc hl,de               ; en_x - rx
        ld a,1
        jr nc,et3
        xor a                   ; it is left of him: it faces right
        ex de,hl
        ld hl,0
        or a
        sbc hl,de
et3:
        ld (en_face),a
        ld de,48
        or a
        sbc hl,de
        jr c,et6                ; within 48 px: it stands
        ld hl,(en_x)            ; a pixel towards him
        ld a,(en_face)
        or a
        jr z,et4
        dec hl
        jr et5
et4:
        inc hl
et5:
        ld (en_x),hl
        ld hl,en_tick
        inc (hl)
        ld a,(hl)
        rrca
        rrca
        and 3
        inc a
        ld (en_frame),a
        ret
et6:
        ld a,7
        ld (en_frame),a
        ret
        endif

cut_test:                       ; A = t: NZ (and last_cut FFh) when the pair t is cut; A kept
        push hl
        push bc
        ld c,a
        ld hl,(cut_mask)
        ld b,a
        inc b
ct1:
        srl h
        rr l
        djnz ct1
        sbc a,a
        ld (last_cut),a
        or a
        ld a,c
        pop bc
        pop hl
        ret

rs_upload:                      ; his patterns and colours into the set not shown; E = that set
        ld a,(spr_set)
        xor 1
        ld e,a
        ld d,0
        ld hl,set_comp
        add hl,de
        ld a,(r_comp)
        cp (hl)
        jr z,ru_rows
        ld (hl),a
        ld a,e                  ; a new composition: its patterns, slot 0 on: the n main entries,
        or a                    ; then the m one-layer versions
        ld hl,03000h            ; 1F000h
        jr z,ru1
        ld hl,02000h            ; 1E000h
ru1:
        push de
        di
        ld a,7
        call vram_at
        ei
        ld a,(r_comp)
        call rec_of             ; B = n
        inc hl                  ; -> the first main entry
ru_pat:
        push bc
        push hl
        inc hl
        inc hl
        call pool_src           ; DE = its 48 bytes
        ex de,hl
        ld bc,02000h+VDP_DATA
        otir
        pop hl
        ld bc,6
        add hl,bc
        pop bc
        djnz ru_pat
        ld a,(rec_m)
        or a
        jr z,ru_pat9
        ld b,a
ru_pat2:                        ; HL -> the tail
        push bc
        push hl
        call pool_src
        ex de,hl
        ld bc,02000h+VDP_DATA
        otir
        pop hl
        ld bc,5
        add hl,bc
        pop bc
        djnz ru_pat2
ru_pat9:
        pop de
ru_rows:                        ; his colour rows again only when they differ from the set's
        ld hl,set_rows
        ld a,e
        or a
        jr z,ru_r0
        ld hl,set_rows+SET_ROWS
ru_r0:
        push hl
        ld a,(n_robo)
        cp (hl)
        jr nz,ru_col
        or a
        jr z,ru_same
        add a,a
        add a,a
        ld b,a                  ; 4 bytes a row
        inc hl
        push de
        ld de,row_src
ru_r1:
        ld a,(de)
        cp (hl)
        jr nz,ru_r2
        inc de
        inc hl
        djnz ru_r1
        pop de
ru_same:
        pop hl
        ret
ru_r2:
        pop de
ru_col:                         ; colours (attribute RSPR0 on): each row's pool entry, its EC bit ORed in
        pop hl                  ; the set's copy of the rows, then the colours
        push de
        ex de,hl
        ld a,(n_robo)
        ld (de),a
        inc de
        add a,a
        add a,a
        ld c,a
        ld b,0
        ld hl,row_src
        or a
        jr z,ru_c00
        ldir
ru_c00:
        pop de
        ld a,(n_robo)
        or a
        ret z
        ld a,e
        or a
        ld hl,03800h+16*RSPR0   ; 1F800h
        jr z,ru2
        ld hl,02800h+16*RSPR0   ; 1E800h
ru2:
        push de
        di
        ld a,7
        call vram_at
        ei
        ld a,(n_robo)
        ld b,a
        ld hl,row_src
ru_c1:
        push bc
        push hl
        call pool_src           ; DE = the entry; HL -> its EC byte
        ld a,(hl)
        ex de,hl
        ld bc,32
        add hl,bc               ; its 16 colour bytes
        or a
        jr nz,ru_c2
        ld bc,01000h+VDP_DATA
        otir
        jr ru_c4
ru_c2:
        ld c,a
        ld b,16
ru_c3:
        ld a,(hl)
        or c
        out (VDP_DATA),a
        inc hl
        djnz ru_c3
ru_c4:
        pop hl
        ld bc,4
        add hl,bc
        pop bc
        djnz ru_c1
        pop de
        ret

shot_kind:                      ; the shot's sprite by aim: up 2, up-right 3, right 0, left 1, up-left 4
        db 2, 3, 0, 0, 0, 1, 1, 4

pool_src:                       ; HL -> (bank, offset) of a pool entry: maps it, DE = its address
        ld a,(hl)
        add a,SPR_BANK
        ld (BANK_A000),a
        inc hl
        ld e,(hl)
        inc hl
        ld a,(hl)
        add a,0A0h
        ld d,a
        inc hl
        ret

; --- sprite tables: both sets cleared (216 at RoboCop's first attribute), a test build's tag in both
sprites_init:
        ld a,0FFh
        ld (set_comp),a
        ld (set_comp+1),a
        ld (set_rows),a         ; (no rows held yet: a count no picture has)
        ld (set_rows+SET_ROWS),a
        ld (en_setpic),a
        ld (en_setpic+1),a
        xor a
        ld (en_on),a
        ld (n_en),a
        ld hl,0
        ld (cut_mask),hl
        xor a
        ld (spr_set),a
        ld hl,03000h+SHOT_SLOT*32   ; the shots' patterns, set 0
        call si_shots
        ld hl,02000h+SHOT_SLOT*32   ; set 1
        call si_shots
        ld hl,03A00h            ; set 0 attributes
        call si_sat
        ld hl,02A00h            ; set 1
        call si_sat
        ld a,TAG
        or a
        ret z
        ld hl,03000h+60*32      ; set 0 patterns, slots 60-63
        ld de,03800h            ;   colours from attribute 0
        ld bc,03A00h            ;   attributes
        call si_tag
        ld hl,02000h+60*32
        ld de,02800h
        ld bc,02A00h
si_tag:                         ; the tag ("TEST n", tools/mkrom.py --tag n): text over bars
        push bc
        push de
        di
        ld a,7
        call vram_at
        ld hl,tag_pat
        ld bc,08000h+VDP_DATA
        otir
        pop hl
        ld a,7
        call vram_at
        ld bc,03000h+TAG_BG     ; (the darkest entry: the text without its bars, 3 sprites)
        call tg_fill
        pop hl
        ld a,7
        call vram_at
        ld hl,tag_sat
        ld bc,00C00h+VDP_DATA
        otir
        ld a,216
        out (VDP_DATA),a
        ei
        ret
si_shots:                       ; the 5 shot patterns from SPR_SHOTS (48-byte records) to HL on
        di
        ld a,7
        call vram_at
        ei
        ld a,SPR_BANK
        ld (BANK_8000),a
        ld hl,08000h+SPR_SHOTS
        ld b,5
sis1:
        push bc
        ld bc,02000h+VDP_DATA
        otir
        ld bc,16
        add hl,bc
        pop bc
        djnz sis1
        ret
si_sat:
        ld de,4*SPR0
        add hl,de
        di
        ld a,7
        call vram_at
        ld a,216
        out (VDP_DATA),a
        ei
        ret
tg_fill:                        ; B bytes of colour C to VRAM
        ld a,c
        out (VDP_DATA),a
        djnz tg_fill
        ret
tag_sat:                        ; y = the line + R#23 - 1; patterns 240-248 (slots 60-62): the text
        db 4+VIEW_Y-1,16,240,0, 4+VIEW_Y-1,32,244,0, 4+VIEW_Y-1,48,248,0

        include "pal.inc"
        include "tag.inc"
