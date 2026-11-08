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
; A test build's tag takes attributes 0-3 and pattern slots 60-63 in both; the enemy follows (SPR0),
; then RoboCop, the enemies' bullets and his shots (behind him, as the arcade draws them; a shot or
; bullet takes a row only while it is on the plane). RoboCop's composition (tools/msxsprites.py) in
; OR pairs, his patterns and colours uploaded when it changes, his attributes every tick. Pattern
; slots: RoboCop 0-19, the enemy 20-38, the bullets 39-47, the shots 55-59, the tag 60-63.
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
; ENERGY (RoboCop's energy at a life's start; the arcade's default is Medium, 40: its DIP "Player
; Energy" gives Low 32, Medium 40, High 48, Very High 56, $2A08) and DAMAGE_X (his losses times it;
; 1 the arcade's own, the user's choice 2026-11-07) come from the build: rom.inc, make ENERGY=, DAMAGE=
INVUL:     equ 128             ; a new life's ticks without losses, blinking ($FFB54F = $80, "Brink Time")
FLASH_COL: equ 15              ; a hit's flash: the arcade draws him (8 ticks) and a hit enemy (2) in sprite
                               ; palette 15, greens (0, 142-230, 0); the frozen palette's nearest is entry 15
                               ; (440 shown, an olive green; the user asked for a green flash, 2026-11-07)
        if TAG
SPR0:      equ 4               ; the shots' first attribute (the tag has 0-3: its text, his energy)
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
r_energy:  equ VARS+112        ; $FFB242: his energy (0: he dies, state 6)
r_hurt:    equ VARS+113        ; $FFB25C: ticks of a hit's flash (the flash itself: to come)
r_invul:   equ VARS+114        ; $FFB54F: a new life's ticks without losses (he blinks)
r_dphase:  equ VARS+115        ; $FFB24A: the death's frame ($22 + it)
r_dtick:   equ VARS+116        ; $FFB24B: its ticks
r_hid:     equ VARS+117        ; 1: not drawn this tick (the blink of a new life)
tag_e:     equ VARS+118        ; the energy the tag shows (a test build)
tag_buf:   equ VARS+119        ; 32 bytes: its pattern being made
                               ; (VARS+151 to +199 were freed when sat_buf moved; it was 88 bytes, and 19
                               ; sprites of his and 3 shots wrote its 216 over the first shot's aim:
                               ; the shot went any way, the user on test9)
sh_tab:    equ VARS+152        ; NSHOTS x 4: the shots' rows (y, x, pattern, kind; y HIDE_Y: none)
shots:     equ VARS+200        ; 3 shots ($FFB286): aim (FFh: free), x (fraction, word), y (the same), age
SHOT_LEN:  equ 8
NSHOTS:    equ 3               ; weapon 0: three on screen at most ($185E2)
RSPR0:     equ SPR0            ; the enemy's first attribute, his after it (the shots come after him and
                               ; the bullets, behind them: MAME's shown list holds his shot after him)
r_24a:     equ VARS+224        ; $FFB24A: ticks to the next shot
r_24b:     equ VARS+225        ; $FFB24B: shots still to fire
r_nshots:  equ VARS+226        ; $FFB249: shots on screen
r_flash:   equ VARS+227        ; 1: the muzzle flash shows this tick
n_robo:    equ VARS+228        ; RoboCop's sprites this tick
SHOT_SLOT: equ 55              ; the shots' patterns (5, tools/msxsprites.py SHOTS) in both sets
spr_base:  equ VARS+229        ; word: the sprite plane's left edge (cam_x; V9938: d_base)
n_sh:      equ VARS+231        ; the shots drawn this tick
grade:     equ VARS+236        ; the colour grade shown (pal.inc, tools/msxgrade.py)
pal_pending: equ VARS+237      ; 1: the VBL hook writes that grade's palette with the next display
anchor16:  equ VARS+238        ; word: his anchor's x on the sprite plane, 16 bits (it may leave 0-255)
MAXSPR:    equ 20              ; his sprites a composition, at most (tools/msxsprites.py asserts it)
row_src:   equ VARS+256        ; MAXSPR x 4: each of his rows this tick: the pool entry (bank, offset
                               ; word) its colours come from, its EC bit (80h: x -32..-1)
set_rows:  equ row_src+4*MAXSPR ; 2 x (2 + 4 MAXSPR): the rows each set's colour table holds (their
                               ; place after the enemy's rows, their count, then as row_src)
SET_ROWS:  equ 2+4*MAXSPR
MAXEN:     equ 14              ; an enemy's rows, at most (tools/msxenemies.py: 14)
ENE_SLOT:  equ 20              ; the enemy's first pattern slot (RoboCop's main entries take 0-19: he is
                               ; never cut, so his one-layer versions are not uploaded)
EB_SLOT:   equ 39              ; the bullets' patterns (tools/msxsprites.py EBULLETS, kinds 5-13)
EB_N:      equ 6               ; the enemies' bullets at once (the arcade's projectile table has 20)
EB_LEN:    equ 16
eb_tab:    equ VARS+1152       ; E480h: EB_N x EB_LEN: the bullets ($FF983C's entries): type (0 free;
                               ; +0), direction (+1), x (fraction, word: +2), y (the same: +5), vx and vy
                               ; (8.8: +8, +10), the spark's ticks (+$1F: +12), drawn (+13: bit 0 on the
                               ; sprite plane, bit 1 left out by the budget, bit 7 EC), sprite y, x (+14)
bcnt:      equ VARS+1280       ; E500h (page-aligned): the sprites on each line of the budget's window
sat_buf:   equ VARS+1536       ; E600h: 4 (MAXEN + MAXSPR + EB_N + NSHOTS) + 1 bytes: the enemy's,
                               ; RoboCop's, the bullets' and the shots' attributes, 4 bytes each, then 216
rec_n:     equ set_rows+2*SET_ROWS ; his record's main entries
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
en_var:    equ en_rsrc+4*MAXEN ; its variant
en_xf:     equ en_var+1        ; x's fraction (moves in 8.8)
en_yf:     equ en_xf+1         ; y's
en_vx:     equ en_yf+1         ; word: x speed, 8.8 signed (+$A)
en_vy:     equ en_vx+2         ; word: y speed (+$E)
en_act:    equ en_vy+2         ; its action (+$18)
en_ticks:  equ en_act+1        ; the action's ticks left (+$1B)
en_ph:     equ en_ticks+1      ; the action's phase (+$19)
en_anim:   equ en_ph+1         ; the frames' counter (+$1D)
en_hp:     equ en_anim+1       ; its energy (+$17)
en_dead:   equ en_hp+1         ; 1: dying (+$16)
en_dstep:  equ en_dead+1       ; its death script's step
en_dtick:  equ en_dstep+1      ; that step's ticks left (+$1A)
en_blink:  equ en_dtick+1      ; bit 1: it blinks from 8 ticks, bit 0: blinking (+$30)
en_hid:    equ en_blink+1      ; 1: not drawn this tick (a blink)
en_bounce: equ en_hid+1        ; word: its bounce off RoboCop, 8.8 signed (+$32)
en_cool:   equ en_bounce+2     ; ticks before it can touch him again (+$36)
en_hitp:   equ en_cool+1       ; 1: this punch has hit it (+$31 bit 0)
en_close:  equ en_hitp+1       ; 1: it is within his fist ($FFB3C6 bit 2): his attack punches
en_pal:    equ en_close+1      ; its palette (+$13)
sp_idx:    equ en_pal+1        ; the spawn list's next record (task_07's pointer $FF8DCC)
sp_cnt:    equ sp_idx+1        ; enemies waiting their turn (the cap)
sp_head:   equ sp_cnt+1        ; the oldest of them
sp_fifo:   equ sp_head+1       ; SP_WAIT record numbers
SP_WAIT:   equ 8
en_flash:  equ sp_fifo+SP_WAIT ; a hit's flash ticks (+$2B)
en_f1e:    equ en_flash+1      ; the record's +$1E: the gunman's fire (1 single shots, 2 bursts) and his
                               ; bullets' type
en_fire:   equ en_f1e+1        ; +$38: ticks since his last shot or burst
en_burst:  equ en_fire+1       ; +$39: a burst's ticks between shots
en_nshot:  equ en_burst+1      ; +$21: the burst's shots so far
en_air:    equ en_nshot+1      ; 1: falling (+$2C: a killed gunman's fall)
n_eb:      equ en_air+1        ; the bullets drawn this tick
eb_cnt:    equ n_eb+1          ; the bullets on the sprite plane the budget keeps
BUD:       equ VARS+768        ; the sprite budget's work area (E300h-E3FFh; the dumps take E000h-E6FFh;
                               ; BUD to BUD+127 free since bcnt moved to E500h)
b_w0:      equ BUD+128         ; the window's first page line
b_wn:      equ BUD+129         ; its lines
b_line:    equ BUD+130         ; the band being checked: its first line
b_at:      equ BUD+131         ; word: its fullest line's count
r_up:      equ BUD+133         ; 1: his rows move up a line (one would have y 216)
e_up:      equ BUD+134         ; the same for the enemy's
r_nb:      equ BUD+135         ; his bands: their count, then 8 x (dy, rows)
r_bands:   equ r_nb+1
e_nb:      equ BUD+152         ; the enemy's bands, the same
e_bands:   equ e_nb+1
r_tl:      equ BUD+169         ; his pairs: 16 x (band dy, rank by gain)
e_tl:      equ BUD+201         ; the enemy's: 8 x (band dy, rank)
e_n:       equ BUD+217         ; the enemy's record: its main entries
e_m:       equ BUD+218         ;   its pairs' one-layer versions
en_cut:    equ BUD+219         ; bit t: the enemy's pair t cut to its one-layer version this tick
en_main:   equ BUD+220         ; word: its main entries (8000h window, bank en_bank)
en_tail:   equ BUD+222         ; word: its tail
en_bank:   equ BUD+224         ; its record's bank
en_last:   equ BUD+225         ; nonzero: the enemy's A just read is cut (its B is left out)
pp_t:      equ BUD+226         ; pick_pair's work
pp_rank:   equ BUD+227
pp_i:      equ BUD+228
b_rrows:   equ BUD+229         ; his rows once the budget has cut
b_room:    equ BUD+230         ; the enemy's rows that fit in the table
shot_hid:  equ BUD+233         ; bit k: shot k left out this tick (its line would pass 8)
bx_a:      equ BUD+234         ; box_hit's boxes: centre x, y (words), half w, h
bx_b:      equ BUD+240
E_SET_ROWS: equ 1+4*MAXEN
e_set_rows: equ VARS+1024      ; 2 x E_SET_ROWS: the enemy's rows each set's colour table holds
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
        call eb_update          ; the enemies' bullets (task_17; the HuC6280's hits on him)
        call en_update          ; the spawn list and the enemy's tick (task_07, task_19)
        if TAG
        call tag_energy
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
        ld (r_invul),a
        ld (r_hurt),a
        ld (r_hid),a
        ld a,ENERGY
        ld (r_energy),a
        ld a,0FFh
        ld (tag_e),a            ; (a test build's tag shows it at the first tick)
        xor a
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
        ld a,(r_invul)          ; a new life: ticks without losses, blinking ($FFB54F)
        or a
        jr z,rc2
        dec a
        ld (r_invul),a
rc2:
        ld a,(r_hurt)           ; (a hit's flash ticks: player_put_frame counts them down)
        or a
        jr z,rc3
        dec a
        ld (r_hurt),a
rc3:
        ld a,(r_state)
        or a
        jp z,st_ground
        dec a
        jp z,st_air
        cp 5
        jp z,st_dying
        ret

st_dying:                       ; state 6 (player_st6 $17E80): no control; the whole-body frames $22 and
        ld a,(r_f237)           ; $23, 8 ticks each (player_frames' $19174), then a new life at his
        bit 7,a                 ; place (player_restart $3D78)
        jr nz,sd1
        or 080h
        ld (r_f237),a
        xor a
        ld (r_dphase),a
        ld (r_dtick),a
        ld (r_hurt),a           ; (sound $3E with M4)
sd1:
        ld a,(r_dphase)
        add a,022h
        ld (r_body),a
        ld a,(r_dtick)
        inc a
        and 7
        ld (r_dtick),a
        ret nz
        ld a,(r_dphase)
        inc a
        and 1
        ld (r_dphase),a
        ret nz
        ld a,ENERGY             ; a new life: full energy, INVUL ticks without losses; his place, his gun
        ld (r_energy),a         ; and the stage as they were (player_vars $3A74: state 0, aim right)
        ld a,INVUL
        ld (r_invul),a
        xor a
        ld (r_state),a
        ld (r_f236),a
        ld (r_f237),a
        ld (r_hurt),a
        ld a,2
        ld (r_aim),a
        ld a,8
        ld (r_dir),a
        ret

robo_loss:                      ; A = his loss (FUN_735E): none while a new life's, nor while he dies
        ld c,a                  ; ($FF8FB9 bit 0 clear, inferred); energy less it, 0 at least; the hit's
        ld a,(r_state)          ; flash ticks
        cp 6
        ret z
        ld a,(r_invul)
        or a
        ret nz
        ld a,(r_energy)
        sub c
        jr nc,rl1
        xor a
rl1:
        ld (r_energy),a
        ld a,8
        ld (r_hurt),a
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
        jr z,rat_punch          ; ($FFB3C6 & $84: no gun, or an enemy within his fist)
        ld a,(en_close)
        or a
        jr nz,rat_punch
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

r_jumpcheck:                    ; $181F2: no energy -> state 6; jump pressed, not crouched -> state 1
        ld a,(r_f236)
        bit 6,a
        ret nz
        ld a,(r_energy)
        or a
        jr nz,rj1
        ld hl,r_f236
        set 6,(hl)
        ld a,6
        ld (r_next),a
        ret
rj1:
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
rs_shots:                       ; the shots: a row each in sh_tab, centred on them, the kind in its fourth
        ld de,sh_tab            ; byte (free, or off the plane: y HIDE_Y)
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
        ld a,(hl)               ; the kind
        ld c,a
        add a,SHOT_SLOT
        add a,a
        add a,a
        ld (de),a
        inc de
        ld a,c
        ld (de),a
        inc de
        jr rs_s9
rs_s8:
        ld a,HIDE_Y
        ld (de),a
        inc de
        xor a
        ld (de),a
        inc de
        ld (de),a
        inc de
        ld (de),a
        inc de
rs_s9:
        ld bc,SHOT_LEN
        add ix,bc
        pop bc
        djnz rs_s1
        ld a,(r_invul)          ; a new life blinks: not drawn on its odd ticks
        and 1
        ld (r_hid),a
        call eb_place           ; the bullets on the sprite plane
        call bud_scan           ; his record and the enemy's: their bands and their pairs
        call budget             ; the pairs cut this tick (en_cut), the shots and bullets left out
        ld de,sat_buf
        call en_rows            ; the enemy's rows first, in front of him as the arcade draws them:
                                ; MXC06 draws the list's first entries on top (MAME's robocop draws
                                ; it backwards) and sprites_build copies the thugs' lists before his
        call robo_rows          ; his rows after them
        call eb_rows            ; the bullets behind him ($FFAB52 is copied after his list)
        call sh_rows            ; his shots behind them (MAME: after his entries; after $FFAB52 assumed)
        ld a,216
        ld (de),a
        call rs_upload          ; his patterns and colour rows into the set being written: E = the set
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
        ld b,a
        ld a,(n_eb)
        add a,b
        ld b,a
        ld a,(n_sh)
        add a,b
        add a,a
        add a,a
        inc a
        ld b,a                  ; 4 (the enemy's + his + the bullets + the shots) + 1 bytes
        di
        ld a,7
        call vram_at
        ei
        ld hl,sat_buf
        ld c,VDP_DATA
        otir
        pop de
        push de
        call eb_colours         ; the bullets' colour rows, after his
        pop de
        jp sh_colours           ; the shots', after the bullets'

robo_rows:                      ; DE -> his first row: his rows (n_robo), the pairs cut_mask has as their
        ld a,(r_hid)            ; one-layer versions, the 216 rule; DE -> after them (a new life's blink:
        or a                    ; none on its odd ticks, the arcade's MXC06 flash bit)
        jr z,rr0
        xor a
        ld (n_robo),a
        ret
rr0:
        push de
        ld a,(r_comp)
        call rec_of             ; B = n (his record at 8000h again: the enemy's took the window)
        inc hl                  ; -> the first main entry (6 bytes each)
        push hl
        pop ix
        pop de
        xor a
        ld (last_cut),a
        ld (n_robo),a
        push de                 ; his first row, for the 216 rule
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
        pop hl                  ; no row of his may hold y 216 (it ends the table): then the whole
        ld a,(n_robo)           ; of him moves up a line
        or a
        ret z
        ld b,a
        push hl
rr1:
        ld a,(hl)
        cp 216
        jr z,rr2
        inc hl
        inc hl
        inc hl
        inc hl
        djnz rr1
        pop hl
        ret
rr2:
        pop hl
        ld a,(n_robo)
        ld b,a
rr3:
        dec (hl)
        inc hl
        inc hl
        inc hl
        inc hl
        djnz rr3
        ret

; --- the enemy (M3): one slot, drawn in front of RoboCop from tools/msxenemies.py's records
en_rec:                         ; HL -> the enemy's record's m (its bank at 8000h, in en_bank), B = its
        ld a,ENE_BANK           ; main entries (0: a type without pictures); en_pic its picture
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
        ld b,0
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
        ld (en_bank),a
        ld hl,08000h
        add hl,de
        ld b,(hl)
        inc hl                  ; -> m
        ret

; --- the sprite budget (M3 step d). The VDP shows 8 sprites on a line and drops the later ones in
; the table: the tag, the enemy, RoboCop, the bullets, then his shots. Each tick, on the window of
; the enemy's lines and the bullets', every line's sprites are counted (the shots, the tag, the
; enemy's bands, his, the bullets). Where a line of the enemy's passes 8, a pair of the enemy's in
; that band goes to its one-layer version (the pair that gains least); when the enemy has none
; left there, a shot on that line is left out for the tick. Then each bullet: over 8 on one of its
; lines, an enemy pair there goes, else a shot there, else the bullet itself for the tick. RoboCop
; never loses anything (robocop2's rule; cutting his pairs flickered his gun's shading, the look
; the user approved). Then the table's 32: the enemy's pairs, then its last rows, then the
; bullets.
bud_scan:                       ; his record (rec_n, rec_m, rec_tail) and the enemy's (e_n, e_m, en_main,
        ld a,(r_comp)           ; en_tail): their bands (dy, rows) and their pairs (band dy, rank)
        call rec_of             ; B = n, HL -> m
        ld a,b
        ld (rec_n),a
        ld a,(hl)
        ld (rec_m),a
        inc hl
        push hl
        call tail_of
        ld (rec_tail),hl
        pop hl
        ld ix,r_nb
        call scan_bands
        ld a,(r_hid)            ; (not drawn this tick: no bands of his)
        or a
        jr z,bsc1
        ld (r_nb),a
        xor a
        ld (r_nb),a
bsc1:
        ld hl,(rec_tail)
        ld a,(rec_m)
        ld de,r_tl
        call scan_tail
        xor a
        ld (e_nb),a
        ld (e_n),a
        ld (e_m),a
        ld a,(en_on)
        or a
        ret z
        ld a,(en_hid)           ; (blinking: not drawn this tick)
        or a
        ret nz
        call en_rec             ; B = n, HL -> m
        ld a,b
        or a
        ret z
        ld (e_n),a
        ld a,(hl)
        ld (e_m),a
        inc hl
        ld (en_main),hl
        push hl
        call tail_of
        ld (en_tail),hl
        pop hl
        ld ix,e_nb
        call scan_bands
        ld hl,(en_tail)
        ld a,(e_m)
        ld de,e_tl
        call scan_tail
        ld hl,(en_y)            ; its anchor: the page line (low byte), x on the sprite plane
        ld a,l
        ld (en_ay),a
        ld hl,(en_x)
        ld de,WORLD_X0
        or a
        sbc hl,de
        ld de,(spr_base)
        or a
        sbc hl,de
        ld (en_ax),hl
        ret

tail_of:                        ; HL -> main entries, B = n: HL -> after them (6 n bytes on)
        ld e,b
        ld d,0
        push hl
        ld h,d
        ld l,e
        add hl,hl
        add hl,de
        add hl,hl
        pop de
        add hl,de
        ret

scan_bands:                     ; HL -> main entries (6 bytes), B = n: (IX+0) the bands, (IX+1+2k) band
        ld (ix+0),0             ; k's dy, (IX+2+2k) its rows (the entries come band by band, 8 bands
        ld a,b                  ; at most)
        or a
        ret z
        push ix
        pop iy
        dec iy
        ld e,080h               ; (no band yet: no dy is -128)
sb1:
        ld a,(hl)
        cp e
        jr z,sb2
        ld e,a
        inc iy
        inc iy
        ld (iy+0),a
        ld (iy+1),0
        inc (ix+0)
sb2:
        inc (iy+1)
        ld a,l
        add a,6
        ld l,a
        jr nc,sb3
        inc h
sb3:
        djnz sb1
        ret

scan_tail:                      ; HL -> tail entries (5 bytes: bank, offset, band dy, rank), A = m: DE ->
        or a                    ; (band dy, rank) each
        ret z
        ld b,a
st1:
        inc hl
        inc hl
        inc hl
        ld a,(hl)
        ld (de),a
        inc hl
        inc de
        ld a,(hl)
        ld (de),a
        inc hl
        inc de
        djnz st1
        ret

budget:
        xor a
        ld (en_cut),a
        ld (shot_hid),a
        ld h,a
        ld l,a
        ld (cut_mask),hl        ; (his pairs are never cut)
        ld a,(eb_cnt)
        ld b,a
        ld a,(e_nb)
        or b
        ret z                   ; no enemy, no bullet: he fits beside the shots (CAP 5 + 3)
        ld a,(anchor_y)         ; the 216 rules: an object moves up a line when a row of it would
        ld c,a                  ; have y 216
        ld ix,r_nb
        call up_rule
        ld (r_up),a
        ld a,(en_ay)
        ld c,a
        ld ix,e_nb
        call up_rule
        ld (e_up),a
        call bud_window
        ld a,(b_wn)             ; its counts cleared, 8 at a time (bcnt is a page of its own)
        add a,7
        ld b,32
        jr c,bu0
        rrca
        rrca
        rrca
        and 31
        ld b,a
bu0:
        ld hl,bcnt
        xor a
bu1:
        ld (hl),a
        inc l
        ld (hl),a
        inc l
        ld (hl),a
        inc l
        ld (hl),a
        inc l
        ld (hl),a
        inc l
        ld (hl),a
        inc l
        ld (hl),a
        inc l
        ld (hl),a
        inc l
        djnz bu1
        ld hl,sh_tab            ; the shots on screen
        ld b,NSHOTS
bu2:
        ld a,(hl)
        cp HIDE_Y
        jr z,bu3
        inc a
        push hl
        push bc
        ld c,1
        call add_iv
        pop bc
        pop hl
bu3:
        inc hl
        inc hl
        inc hl
        inc hl
        djnz bu2
        if TAG
        ld a,4+VIEW_Y           ; the tag's sprites (tag_sat)
        ld c,SPR0
        call add_iv
        endif
        ld ix,r_nb              ; his bands and the enemy's
        ld a,(anchor_y)
        ld hl,r_up
        sub (hl)
        call add_bands
        ld ix,e_nb
        ld a,(en_ay)
        ld hl,e_up
        sub (hl)
        call add_bands
        ld ix,eb_tab            ; the bullets on the plane
        ld b,EB_N
bu_b1:
        push bc
        bit 0,(ix+13)
        jr z,bu_b2
        ld a,(ix+14)
        inc a
        ld c,1
        call add_iv
bu_b2:
        ld de,EB_LEN
        add ix,de
        pop bc
        djnz bu_b1
        ld a,(e_nb)             ; each of the enemy's bands: over 8 on a line, a pair goes, else a shot
        or a
        jr z,bu_f0
        ld b,a
        ld ix,e_bands
bu4:
        push bc
bu5:
        ld a,(en_ay)
        ld hl,e_up
        sub (hl)
        add a,(ix+0)            ; the band's first line
        call band_max           ; A = its most on a line, HL -> that line's count
        cp 9
        jr c,bu9
        ld (b_at),hl
        ld c,(ix+0)
        call cut_pair_c         ; the enemy's pair in this band that gains least
        jr nz,bu5
        call hide_shot          ; none left there: a shot on the fullest line is left out this tick
        jr nz,bu5               ; (RoboCop never loses anything: his pairs keep their look, as approved;
bu9:                            ; no shot there either: the line keeps its ninth, a bullet's, below)
        inc ix
        inc ix
        pop bc
        djnz bu4
bu_f0:
        ld ix,eb_tab            ; each bullet on the plane: over 8 on one of its lines, an enemy pair
        ld b,EB_N               ; there goes, else a shot there, else the bullet itself this tick
bu_f1:
        push bc
        bit 0,(ix+13)
        jr z,bu_f9
bu_f2:
        ld a,(ix+14)
        inc a
        call band_max
        cp 9
        jr c,bu_f9
        ld (b_at),hl
        call band_at            ; C = the enemy's band on that line (Z: none)
        jr z,bu_f3
        call cut_pair_c
        jr nz,bu_f2
bu_f3:
        call hide_shot
        jr nz,bu_f2
        set 1,(ix+13)           ; the bullet left out this tick
        ld hl,eb_cnt
        dec (hl)
        ld a,(ix+14)
        inc a
        ld c,0FFh
        call add_iv
bu_f9:
        ld de,EB_LEN
        add ix,de
        pop bc
        djnz bu_f1
bu_t:                           ; the table's 32: the tag, the shots, the enemy's rows, his and the
        ld ix,r_nb              ; bullets kept; over, the enemy's pairs go (any band, least gain first),
        call rows_sum           ; then en_rows keeps its rows within what is left (never his), and
        ld (b_rrows),a          ; eb_rows the bullets within what is left after them
        ld b,a
        ld ix,e_nb
        call rows_sum
        add a,b
        ld b,a
        ld a,(eb_cnt)
        add a,b
        ld b,a
        call sh_count
        add a,b
        add a,SPR0
        cp 33
        ret c
        ld c,080h
        ld hl,e_tl
        ld a,(e_m)
        ld b,a
        ld a,(en_cut)
        ld e,a
        ld d,0
        call pick_pair
        cp 0FFh
        ret z
        ld c,a
        call bit_of
        ld a,(en_cut)
        or l
        ld (en_cut),a
        ld hl,e_tl
        ld b,0
        add hl,bc
        add hl,bc
        ld a,(hl)
        ld ix,e_nb
        call band_dec
        jr bu_t

bud_window:                     ; b_w0, b_wn: from the enemy's first band to its last + 16 lines, and
        ld a,0FFh               ; each bullet's 16 lines (239 lines at most: further lines are not
        ld (b_w0),a             ; counted; none can be in stage 1)
        xor a
        ld (b_wn),a             ; (its end, until the count)
        ld a,(e_nb)
        or a
        jr z,bw1
        ld a,(en_ay)
        ld hl,e_up
        sub (hl)
        ld c,a
        ld a,(e_bands)
        add a,c
        ld (b_w0),a
        ld a,(e_nb)
        add a,a
        ld e,a
        ld d,0
        ld hl,e_bands-2
        add hl,de
        ld a,(hl)
        add a,c
        add a,16
        ld (b_wn),a
bw1:
        ld ix,eb_tab
        ld b,EB_N
        ld de,EB_LEN
bw2:
        bit 0,(ix+13)
        jr z,bw4
        ld a,(ix+14)
        inc a
        ld hl,b_w0
        cp (hl)
        jr nc,bw3
        ld (hl),a
bw3:
        add a,16
        ld hl,b_wn
        cp (hl)
        jr c,bw4
        ld (hl),a
bw4:
        add ix,de
        djnz bw2
        ld a,(b_w0)
        ld b,a
        ld a,(b_wn)
        sub b
        cp 240
        jr c,bw5
        ld a,239
bw5:
        ld (b_wn),a
        ret

cut_pair_c:                     ; C = an enemy band's dy: its uncut pair that gains least goes to its
        ld hl,e_tl              ; one-layer version (en_cut; the band a row less, on its lines too):
        ld a,(e_m)              ; NZ when there was one
        ld b,a
        ld a,(en_cut)
        ld e,a
        ld d,0
        call pick_pair
        cp 0FFh
        ret z
        call bit_of
        ld a,(en_cut)
        or l
        ld (en_cut),a
        push ix
        ld ix,e_nb
        ld a,c
        call band_dec
        pop ix
        ld a,(en_ay)
        ld hl,e_up
        sub (hl)
        add a,c
        ld c,0FFh
        call add_iv
        or 1
        ret

hide_shot:                      ; b_at -> the fullest line's count: a shot on that line is left out this
        ld a,(b_at)             ; tick (its row under the display, shot_hid; one less on its lines): NZ
        ld hl,b_w0              ; when there was one (bcnt is a page: b_at's low byte is the index)
        add a,(hl)
        ld e,a                  ; that line
        ld hl,sh_tab
        ld bc,NSHOTS*256+1      ; C = the shot's bit
hs1:
        ld a,(hl)
        cp HIDE_Y
        jr z,hs2
        ld d,a
        ld a,e
        sub d
        dec a                   ; the line - (y + 1)
        cp 16
        jr c,hs3
hs2:
        inc hl
        inc hl
        inc hl
        inc hl
        sla c
        djnz hs1
        xor a
        ret
hs3:
        ld (hl),HIDE_Y          ; under the display this tick
        ld a,(shot_hid)
        or c
        ld (shot_hid),a
        ld a,d
        inc a
        ld c,0FFh
        call add_iv
        or 1
        ret

band_at:                        ; b_at -> a line's count: C = the dy of the enemy's band that holds the
        ld a,(e_nb)             ; line, NZ; Z when none does
        or a
        ret z
        ld b,a
        ld a,(b_at)
        ld hl,b_w0
        add a,(hl)
        ld d,a                  ; the line
        ld a,(en_ay)
        ld hl,e_up
        sub (hl)
        ld e,a                  ; the bands' base line
        ld hl,e_bands
ba1:
        ld a,e
        add a,(hl)
        ld c,a                  ; the band's first line
        ld a,d
        sub c
        cp 16
        jr c,ba2
        inc hl
        inc hl
        djnz ba1
        xor a
        ret
ba2:
        ld c,(hl)
        or 1
        ret

up_rule:                        ; C = the anchor's line, IX -> bands: A = 1 when a band's rows would
        ld a,(ix+0)             ; have y 216, else 0
        or a
        ret z
        ld b,a
        push ix
ur1:
        ld a,c
        add a,(ix+1)
        dec a
        cp 216
        jr z,ur2
        inc ix
        inc ix
        djnz ur1
        pop ix
        xor a
        ret
ur2:
        pop ix
        ld a,1
        ret

band_dec:                       ; IX -> bands, A = a band's dy: that band has a row less
        push bc
        push ix
        ld b,(ix+0)
bd1:
        cp (ix+1)
        jr z,bd2
        inc ix
        inc ix
        djnz bd1
        jr bd3
bd2:
        dec (ix+2)
bd3:
        pop ix
        pop bc
        ret

rows_sum:                       ; IX -> bands: A = their rows
        ld a,(ix+0)
        or a
        ret z
        push bc
        ld b,a
        xor a
        push ix
rsu1:
        add a,(ix+2)
        inc ix
        inc ix
        djnz rsu1
        pop ix
        pop bc
        ret

add_bands:                      ; IX -> bands, A = their base line (the anchor's, less the 216 rule's):
        ld d,a                  ; each band's rows on its 16 lines
        ld a,(ix+0)
        or a
        ret z
        ld b,a
        push ix
ab1:
        push bc
        push de
        ld a,d
        add a,(ix+1)
        ld c,(ix+2)
        call add_iv
        pop de
        pop bc
        inc ix
        inc ix
        djnz ab1
        pop ix
        ret

addl:   macro                   ; one line's count + C (add_iv's unrolled block)
        ld a,(hl)
        add a,c
        ld (hl),a
        inc l
        endm

add_iv:                         ; A = a first line, C = sprites (FFh: one less): on its 16 lines within
        ld hl,b_w0              ; the window
        sub (hl)                ; d = the line - the window's first (mod 256)
        ld hl,b_wn
        ld b,(hl)
        cp b
        jr c,aiv1
        add a,16                ; d + 16 over 256: it starts above the window, d + 16 - 256 lines in
        ret nc
        ret z
        cp b
        jr c,aiv0
        ld a,b
aiv0:
        ld b,a
        ld hl,bcnt
        jr aiv3
aiv1:
        ld l,a                  ; HL -> bcnt + d (bcnt is page-aligned)
        ld h,bcnt>>8
        ld a,b
        sub l                   ; the window's lines from d on
        cp 16
        jr c,aiv2
        ld a,16
aiv2:
        ld b,a
aiv3:                           ; B lines (1-16) from HL: + C each, into the unrolled block B steps
        ld a,b                  ; before its end
        add a,a
        add a,a
        ld e,a
        ld d,0
        push hl
        ld hl,aiv_end
        or a
        sbc hl,de
        ex (sp),hl
        ret
aiv_blk:
        addl
        addl
        addl
        addl
        addl
        addl
        addl
        addl
        addl
        addl
        addl
        addl
        addl
        addl
        addl
        addl
aiv_end:
        ret

band_max:                       ; A = a first line: A = the most sprites on its 16 lines (within the
        ld hl,b_w0              ; window), HL -> that line's count
        sub (hl)
        ld l,a
        ld h,bcnt>>8
        ld a,(b_wn)
        sub l
        jr c,bm9
        jr z,bm9
        cp 16
        jr c,bm0
        ld a,16
bm0:
        ld b,a
        ld c,0
        ld e,l
bm1:
        ld a,(hl)
        cp c
        jr nc,bm3
bm2:
        inc l
        djnz bm1
        ld l,e
        ld a,c
        ret
bm3:
        ld c,a
        ld e,l
        jr bm2
bm9:
        xor a                   ; (outside the window: none)
        ret

pick_pair:                      ; HL -> (band dy, rank) pairs, B = their count, C = a band's dy (80h:
        ld a,0FFh               ; any), DE = the cut mask: A = the uncut pair there whose rank (gain)
        ld (pp_t),a             ; is least, FFh none
        ld (pp_rank),a
        ld a,b
        or a
        jr z,pp9
        xor a
        ld (pp_i),a
pp1:
        ld a,c
        cp 080h
        jr z,pp2
        cp (hl)
        jr nz,pp4
pp2:
        push hl
        push de
        ld a,(pp_i)
        call bit_of
        ld a,l
        and e
        jr nz,pp3
        ld a,h
        and d
pp3:
        pop de
        pop hl
        jr nz,pp4               ; cut already
        inc hl
        ld a,(hl)
        dec hl
        push hl
        ld hl,pp_rank
        cp (hl)
        jr nc,pp35
        ld (hl),a
        ld a,(pp_i)
        ld (pp_t),a
pp35:
        pop hl
pp4:
        inc hl
        inc hl
        ld a,(pp_i)
        inc a
        ld (pp_i),a
        djnz pp1
pp9:
        ld a,(pp_t)
        ret

bit_of:                         ; A = t (0-15): HL = 1 << t (A kept)
        ld hl,1
        or a
        ret z
        push bc
        ld b,a
bo1:
        add hl,hl
        djnz bo1
        pop bc
        ret

en_rows:                        ; DE -> its first row: the enemy's rows (n_en), en_cut's pairs as their
        xor a                   ; one-layer versions, its 216 rule; DE -> after them
        ld (n_en),a
        ld a,(e_n)
        or a
        ret z
        ld b,a
        ld a,(b_rrows)          ; room: the table's 32 less the tag and his rows (the budget keeps
        add a,SPR0              ; within it; never more than fits)
        neg
        add a,32
        ld (b_room),a
        ld a,(en_bank)
        ld (BANK_8000),a
        ld ix,(en_main)
        xor a
        ld (en_last),a
        push de                 ; its first row, for the 216 rule
        ld iy,en_rsrc
        ld c,0
enr1:
        push bc
        ld a,(ix+5)             ; its link
        cp 040h
        jr nz,enr2
        ld a,(en_last)          ; a pair's B: left out with its pair cut
        or a
        jp nz,enr_skip
        jr enr_own
enr2:
        bit 7,a
        jr z,enr_own            ; a box of one layer
        and 07Fh
        ld b,a                  ; t
        call bit_of
        ld a,(en_cut)
        and l
        ld (en_last),a          ; (nonzero: cut)
        jr z,enr_own
        push de                 ; its one-layer version: the tail's t, slot n + t
        ld l,b
        ld h,0
        ld e,l
        ld d,h
        add hl,hl
        add hl,hl
        add hl,de               ; 5 t
        ld de,(en_tail)
        add hl,de
        pop de
        ld a,(hl)
        ld (iy+0),a
        inc hl
        ld a,(hl)
        ld (iy+1),a
        inc hl
        ld a,(hl)
        ld (iy+2),a
        ld a,(e_n)
        add a,b
        jr enr_emit
enr_own:
        ld a,(ix+2)
        ld (iy+0),a
        ld a,(ix+3)
        ld (iy+1),a
        ld a,(ix+4)
        ld (iy+2),a
        pop bc
        push bc
        ld a,c                  ; slot i
enr_emit:
        add a,ENE_SLOT
        add a,a
        add a,a
        ld (rs_pat),a
        ld a,(n_en)
        ld hl,b_room
        cp (hl)
        jr nc,enr_skip
        ld a,(en_ay)
        add a,(ix+0)
        dec a
        ld (de),a               ; y
        ld a,(ix+1)             ; dx
        ld l,a
        rla
        sbc a,a
        ld h,a
        ld bc,(en_ax)
        add hl,bc               ; x, 16 bits
        ld b,0
        ld a,h
        or a
        jr z,enr_x
        inc a
        jr nz,enr_hide
        ld a,l
        cp 0E0h
        jr c,enr_hide
        add a,32
        ld l,a
        ld b,080h               ; -32..-1: EC
        jr enr_x
enr_hide:
        ld a,HIDE_Y
        ld (de),a
        ld l,0
enr_x:
        ld (iy+3),b
        inc de
        ld a,l
        ld (de),a               ; x
        inc de
        ld a,(rs_pat)
        ld (de),a               ; pattern
        inc de
        xor a
        ld (de),a
        inc de
        ld bc,4
        add iy,bc
        ld hl,n_en
        inc (hl)
enr_skip:
        ld bc,6
        add ix,bc
        pop bc
        inc c
        dec b
        jp nz,enr1
        pop hl                  ; no row of its may hold y 216: then the whole of it moves up a line
        ld a,(n_en)
        or a
        ret z
        ld b,a
        push hl
enr4:
        ld a,(hl)
        cp 216
        jr z,enr5
        inc hl
        inc hl
        inc hl
        inc hl
        djnz enr4
        pop hl
        ret
enr5:
        pop hl
        ld a,(n_en)
        ld b,a
enr6:
        dec (hl)
        inc hl
        inc hl
        inc hl
        inc hl
        djnz enr6
        ret

en_upload:                      ; E = the set: the enemy's patterns when its picture is new to the set
        ld d,0                  ; (its n main entries, then its m one-layer versions, from ENE_SLOT)
        ld a,(n_en)             ; and its colour rows (attribute RSPR0 on) when they differ; with no
        or a                    ; rows of its, his rows (or the bullets') take its place in the colour
        jr nz,enu0              ; table: the set's copy of its rows is no longer there
        ld hl,e_set_rows
        ld a,e
        or a
        jr z,enu_x
        ld hl,e_set_rows+E_SET_ROWS
enu_x:
        ld (hl),0FFh
        ret
enu0:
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
        ld a,(en_bank)
        ld (BANK_8000),a
        ld hl,(en_main)
        ld a,(e_n)
        ld b,a
enu2:
        push bc
        push hl
        inc hl
        inc hl
        call pool_src_e
        ex de,hl
        ld bc,02000h+VDP_DATA
        otir
        pop hl
        ld bc,6
        add hl,bc
        pop bc
        djnz enu2
        ld a,(e_m)              ; HL -> the tail
        or a
        jr z,enu4
        ld b,a
enu3:
        push bc
        push hl
        call pool_src_e
        ex de,hl
        ld bc,02000h+VDP_DATA
        otir
        pop hl
        ld bc,5
        add hl,bc
        pop bc
        djnz enu3
enu4:
        pop de
enu_col:
        ld hl,e_set_rows
        ld a,e
        or a
        jr z,enc0
        ld hl,e_set_rows+E_SET_ROWS
enc0:
        push hl
        call en_place           ; its rows' count | 80h during a hit's flash
        cp (hl)
        jr nz,enc_new
        and 07Fh
        add a,a
        add a,a
        ld b,a
        inc hl
        push de
        ld de,en_rsrc
enc1:
        ld a,(de)
        cp (hl)
        jr nz,enc2
        inc de
        inc hl
        djnz enc1
        pop de
        pop hl
        ret
enc2:
        pop de
enc_new:
        pop hl                  ; the set's copy of the rows, then the colours
        push de
        ex de,hl
        call en_place
        ld (de),a
        inc de
        and 07Fh
        add a,a
        add a,a
        ld c,a
        ld b,0
        ld hl,en_rsrc
        ldir
        pop de
        ld a,e
        or a
        ld hl,03800h+16*RSPR0   ; 1F800h on
        jr z,enc3
        ld hl,02800h+16*RSPR0
enc3:
        di
        ld a,7
        call vram_at
        ei
        ld a,(n_en)
        ld b,a
        ld hl,en_rsrc
enc4:
        push bc
        push hl
        call pool_src_e
        ld a,(hl)               ; its EC bit
        ex de,hl
        ld bc,32
        add hl,bc
        ld c,a
        ld a,(en_flash)         ; a hit's flash: every line FLASH_COL (CC kept)
        or a
        jr z,enc4b
        ld a,c
        or FLASH_COL
        ld c,a
        ld b,16
enc4a:
        ld a,(hl)
        and 040h
        or c
        out (VDP_DATA),a
        inc hl
        djnz enc4a
        jr enc7
enc4b:
        ld a,c
        or a
        jr nz,enc5
        ld bc,01000h+VDP_DATA
        otir
        jr enc7
enc5:
        ld b,16
enc6:
        ld a,(hl)
        or c
        out (VDP_DATA),a
        inc hl
        djnz enc6
enc7:
        pop hl
        ld bc,4
        add hl,bc
        pop bc
        djnz enc4
        ret

en_place:                       ; A = its rows' count | 80h during a hit's flash
        ld a,(en_flash)
        or a
        ld a,(n_en)
        ret z
        or 080h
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

; --- the enemies' lives (M3): the spawn list (task_07), then the slot's tick as task_19 runs an
; object: its type's action (the street thug's walk, obj_2b), or the bounce off RoboCop (obj_run_c);
; its move and removal (obj_after); his shots, his punch and its touch (obj_step3-5); its death
; (obj_step6). docs/ARCADE_ANALYSIS.md, "The objects' AI".
en_update:
        ld a,(en_flash)         ; a hit's flash ticks
        or a
        jr z,eu0
        dec a
        ld (en_flash),a
eu0:
        xor a
        ld (en_close),a         ; (task_19 clears $FFB3C6's bits 0-4 each tick)
        ld (en_hid),a
        call spawner
        ld a,(r_seq)            ; task_19 waits while he draws his gun ($FFB3CA bits 0-1)
        and 3
        call z,en_step
        ld a,(en_on)            ; blinking (its death's last 8 ticks): drawn every other tick
        or a
        ret z
        ld a,(en_blink)
        and 1
        ret z
        ld a,(en_dtick)
        and 1
        ld (en_hid),a
        ret

en_step:
        ld a,(en_on)
        or a
        ret z
        if TAG
        ld a,(NEWKEY)           ; a test build: key 5 held keeps it where it is
        bit 5,a
        ret z
        endif
        ld hl,(en_bounce)       ; bounced off him: it only slows down (obj_run_c)
        ld a,h
        or l
        jr z,et1
        call en_slow
        jr et2
et1:
        call en_ai              ; (its type's handler: obj_02 runs for a killed gunman too)
et2:
        call en_move            ; obj_after
        ld a,(en_on)
        or a
        ret z
        ld a,(en_dead)
        or a
        jp nz,en_death
        call en_hits            ; obj_step3-5
        ld a,(en_dead)
        or a
        ret z
        jp en_death             ; (killed this tick: its death starts at once)

en_slow:                        ; obj_run_c: the bounce loses 2 px a tick; through 0 it stops
        ld hl,(en_bounce)
        ld de,0200h
        bit 7,h
        jr nz,esl1
        or a
        sbc hl,de
        jr nc,esl2
        jr esl0
esl1:
        add hl,de
        bit 7,h
        jr nz,esl2
esl0:
        ld hl,0
        ld (en_vx),hl
esl2:
        ld (en_bounce),hl
        ret

en_ai:                          ; its type's action (the types ported so far: $2B, $02)
        ld a,(en_type)
        cp 002h
        jp z,gm_ai
        cp 02Bh
        ret nz
        ld a,(en_dead)
        or a
        ret nz
        ld a,(en_ticks)         ; obj_2b: the next (action, ticks) of its variant's script when the
        or a                    ; ticks run out (variant 1: only the walk, 255 ticks; it is off the
        jr nz,ea1               ; screen long before)
        ld a,1
        ld (en_act),a
        ld a,255
        ld (en_ticks),a
        xor a
        ld (en_ph),a
        ld (en_anim),a
ea1:
        ld a,(en_ph)            ; the walk (obj_2b_walk $6AD6): on its first tick it turns to his side
        or a                    ; and keeps 4 px a tick (FUN_65A6: x left of him or on it, right)
        jr nz,ea3
        inc a
        ld (en_ph),a
        ld (en_frame),a
        ld hl,(rx)
        ld de,(en_x)
        or a
        sbc hl,de
        ld hl,0400h
        ld a,0
        jr nc,ea2
        ld hl,-0400h
        inc a
ea2:
        ld (en_vx),hl
        ld (en_face),a
ea3:
        ld a,(en_anim)          ; its frames 1-4, 3 ticks each (FUN_6B0E, on the ground)
        or a
        jr nz,ea4
        ld a,3
        ld (en_anim),a
        ld a,(en_frame)
        inc a
        cp 5
        jr c,ea5
        ld a,1
ea5:
        ld (en_frame),a
ea4:
        ld hl,en_anim
        dec (hl)
        ret

en_move:                        ; obj_after: x by the bounce while there is one, else by its speed (8.8);
        ld a,(en_air)           ; gone at or left of the camera - 128, or right of its right + 128
        or a                    ; (the margins at $78EA; the street thugs keep to the street: the
        call nz,en_fall         ; ground probes come with the ledges); a killed gunman falls
        ld de,(en_bounce)
        ld a,d
        or e
        jr nz,em1
        ld de,(en_vx)
em1:
        ld a,d
        rla
        sbc a,a
        ld b,a
        ld c,d
        ld a,(en_xf)
        add a,e
        ld (en_xf),a
        ld hl,(en_x)
        adc hl,bc
        ld (en_x),hl
        ld de,(cam_x)
        or a
        sbc hl,de               ; x - the camera + 256
        jr c,em_gone
        ld de,129
        or a
        sbc hl,de
        jr c,em_gone            ; x <= the camera - 128
        ld de,512
        or a
        sbc hl,de
        ret c                   ; x <= the camera + 384: it stays
em_gone:
        xor a
        ld (en_on),a
        ret

en_hits:                        ; its box ($D334 by type, then by frame): the thugs x, y - 30, half 8 x 30
        ld a,(en_type)          ; (frame 5: y - 17, 8 x 17; $D428, $D432); the gunman y - 12, 10 x 12
        cp 002h                 ; ($D44E), and only once up and aiming (obj_step3 wants +$27 bits 0, 1,
        jr nz,eh_thug           ; 3: obj_02 sets 3 there; rising, none)
        ld a,(en_act)
        cp 1
        ret nz
        ld de,-12
        ld bc,10*256+12
        jr eh0
eh_thug:
        ld de,-30
        ld bc,8*256+30
        ld a,(en_frame)
        cp 5
        jr nz,eh0
        ld de,-17
        ld c,17
eh0:
        ld hl,(en_y)
        add hl,de
        ld (bx_b+2),hl
        ld hl,(en_x)
        ld (bx_b),hl
        ld a,b
        ld (bx_b+4),a
        ld a,c
        ld (bx_b+5),a
        ld ix,shots             ; 1. his shots (obj_step3): each by its kind's boxes ($CB0E, weapon 0)
        ld b,NSHOTS
eh1:
        push bc
        ld a,(ix+0)
        cp 0FFh
        jr z,eh5
        ld e,a
        ld d,0
        ld hl,shot_kind
        add hl,de
        ld a,(hl)
        add a,a
        ld e,a
        ld hl,shot_boxes
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld b,(hl)
        inc hl
eh2:
        push bc
        push hl
        ld a,(hl)               ; dx
        ld e,a
        rla
        sbc a,a
        ld d,a
        ld l,(ix+2)
        ld h,(ix+3)
        add hl,de
        ld (bx_a),hl
        pop hl
        push hl
        inc hl
        ld a,(hl)               ; dy
        ld e,a
        rla
        sbc a,a
        ld d,a
        ld l,(ix+5)
        ld h,(ix+6)
        add hl,de
        ld (bx_a+2),hl
        pop hl
        push hl
        inc hl
        inc hl
        ld a,(hl)
        ld (bx_a+4),a
        inc hl
        ld a,(hl)
        ld (bx_a+5),a
        call box_hit
        pop hl
        pop bc
        jr nz,eh3
        inc hl
        inc hl
        inc hl
        inc hl
        djnz eh2
        jr eh5
eh3:
        ld (ix+0),0FFh          ; the shot is spent (weapon 0), one shot less on the screen
        ld hl,r_nshots
        ld a,(hl)
        or a
        jr z,eh4
        dec (hl)
eh4:
        ld a,1                  ; weapon 0's damage ($4B70)
        call en_damage
        ld a,(en_dead)
        or a
        jr z,eh5
        pop bc
        ret                     ; (dead: obj_step3 stops there)
eh5:
        ld de,SHOT_LEN
        add ix,de
        pop bc
        djnz eh1
        ld a,(en_type)          ; (the gunman up high: neither his fist nor his body reach it)
        cp 002h
        ret z
        ld a,(r_aim)            ; 2. his punch (obj_step4): his fist 19 px ahead (mirrored by r_aim bit 2),
        or a                    ; at y - 45 (crouched y - 34), half 11 x 12 ($C91A, $C910; aiming up:
        jr z,eh_touch           ; none, $C924)
        ld hl,(rx)
        ld de,19
        bit 2,a
        jr z,ep1
        ld de,-19
ep1:
        add hl,de
        ld (bx_a),hl
        ld hl,(ry)
        ld de,-45
        ld a,(r_dir)
        cp 4
        jr nz,ep2
        ld de,-34
ep2:
        add hl,de
        ld (bx_a+2),hl
        ld a,11
        ld (bx_a+4),a
        ld a,12
        ld (bx_a+5),a
        call box_hit
        push af
        ld a,(r_f236)
        bit 1,a
        jr z,ep3                ; not punching
        ld a,(r_state)
        cp 2
        jr c,ep4
ep3:
        xor a
        ld (en_hitp),a
        pop af
        jr z,eh_touch
        ld a,1                  ; within his fist ($FFB3C6 |= 4): his attack punches
        ld (en_close),a
        jr eh_touch
ep4:
        pop af
        jr z,eh_touch
        ld a,(en_hitp)
        or a
        jr nz,eh_touch          ; (this punch has hit it already)
        inc a
        ld (en_hitp),a
        ld a,4                  ; a punch's damage
        call en_damage
        ld a,(en_dead)
        or a
        ret nz
eh_touch:                       ; 3. its touch (obj_step5): not during the gun's draw, nor his state 4,
        ld a,(r_seq)            ; nor while it bounces; 24 ticks between touches
        and 3
        ret nz
        ld a,(r_state)
        cp 4
        ret z
        cp 6
        ret z
        ld hl,(en_bounce)
        ld a,h
        or l
        ret nz
        ld a,(en_cool)
        or a
        jr z,et_t1
        dec a
        ld (en_cool),a
        ret
et_t1:
        call robo_body
        call box_hit
        ret z
        ld a,24
        ld (en_cool),a
        ld a,3*DAMAGE_X         ; his loss: the thugs' 3 ($599C) x DAMAGE_X
        call robo_loss
        ld a,1                  ; the thugs die of their touch ($4D24)
        call en_damage
        ld hl,(en_x)            ; and it bounces off him at 12 px a tick ($585A < 0: $58B6)
        ld de,(rx)
        or a
        sbc hl,de
        ld hl,0C00h
        jp p,et_t3
        ld hl,-0C00h
et_t3:
        ld (en_bounce),hl
        ret

robo_body:                      ; bx_a: his body ($C92E, task_08): in the air y - 32, 4 x 24; crouched
        ld hl,(rx)              ; y - 20, 4 x 20; else y - 26, 4 x 26
        ld (bx_a),hl
        ld de,-32
        ld bc,4*256+24
        ld a,(r_state)
        cp 1
        jr z,rb1
        ld de,-20
        ld bc,4*256+20
        ld a,(r_dir)
        cp 4
        jr z,rb1
        ld de,-26
        ld bc,4*256+26
rb1:
        ld hl,(ry)
        add hl,de
        ld (bx_a+2),hl
        ld a,b
        ld (bx_a+4),a
        ld a,c
        ld (bx_a+5),a
        ret

box_hit:                        ; boxes A and B (centre x, y; half w, h): NZ when they overlap
        ld hl,(bx_a)            ; (FUN_7DC2: |dx| < wa + wb and |dy| < ha + hb)
        ld de,(bx_b)
        or a
        sbc hl,de
        call abs_hl
        ld a,(bx_a+4)
        ld e,a
        ld a,(bx_b+4)
        add a,e
        ld e,a
        ld d,0
        or a
        sbc hl,de
        jr nc,bh0
        ld hl,(bx_a+2)
        ld de,(bx_b+2)
        or a
        sbc hl,de
        call abs_hl
        ld a,(bx_a+5)
        ld e,a
        ld a,(bx_b+5)
        add a,e
        ld e,a
        ld d,0
        or a
        sbc hl,de
        jr nc,bh0
        ld a,1
        or a
        ret
bh0:
        xor a
        ret

abs_hl:
        bit 7,h
        ret z
        ld a,h
        cpl
        ld h,a
        ld a,l
        cpl
        ld l,a
        inc hl
        ret

en_damage:                      ; A = the damage (FUN_4BA2): its energy less it; at 0 it dies (+$16):
        ld c,a                  ; it stops, its death script from its first step; a flash of 2 ticks
        ld a,(en_type)          ; (+$2B, palette 15) but for type $01
        dec a
        jr z,edm0
        ld a,2
        ld (en_flash),a
edm0:
        ld a,(en_hp)
        sub c
        jr nc,edm1
        xor a
edm1:
        ld (en_hp),a
        or a
        ret nz
        inc a
        ld (en_dead),a
        ld hl,0
        ld (en_vx),hl
        ld (en_vy),hl
        xor a
        ld (en_dstep),a
        ld (en_dtick),a
        ld (en_ticks),a
        ld a,(en_type)          ; the gunman: a hop of 5 px a tick, then he falls to the street (obj_02
        cp 002h                 ; sets +$27 = 4: gravity with the ground probes; the hop and the fall
        ret nz                  ; from a MAME log, the street as his ground an approximation)
        ld hl,0FB00h
        ld (en_vy),hl
        ld a,1
        ld (en_air),a
        ret

en_fall:                        ; a killed gunman's fall: y by its speed, gravity 1 px a tick (at most 7)
        ld de,(en_vy)           ; until the street (FLOOR_Y - 1, the thugs' line)
        ld a,d
        rla
        sbc a,a
        ld b,a
        ld c,d
        ld a,(en_yf)
        add a,e
        ld (en_yf),a
        ld hl,(en_y)
        adc hl,bc
        ld (en_y),hl
        ld hl,(en_vy)
        ld de,0100h
        add hl,de
        ld a,h
        cp 8
        jr c,ef1
        bit 7,a
        jr nz,ef1
        ld hl,0700h
ef1:
        ld (en_vy),hl
        ld hl,(en_y)
        ld de,FLOOR_Y-1
        or a
        sbc hl,de
        ret c
        ld hl,FLOOR_Y-1
        ld (en_y),hl
        xor a
        ld (en_yf),a
        ld (en_air),a
        ld h,a
        ld l,a
        ld (en_vy),hl
        ret

en_death:                       ; obj_step6: it stands where it fell (a bounce still slides it); each pose
        ld hl,0                 ; of its death script ($4FB8) for its ticks; the last blinks its last 8
        ld (en_vx),hl           ; ticks (+$30); then it goes
        ld a,(en_dtick)
        or a
        jr nz,ed_dec
        ld a,(en_dstep)
        add a,a
        ld e,a
        ld d,0
        ld hl,death_2b
        ld a,(en_type)
        cp 002h
        jr nz,ed0
        ld hl,death_02
ed0:
        add hl,de
        ld a,(hl)
        or a
        ret z
        cp 0FFh
        jr z,ed_gone
        ld (en_frame),a
        inc hl
        ld a,(hl)
        ld (en_dtick),a
        inc hl
        ld a,(hl)
        cp 0FFh
        jr nz,ed1
        ld a,2
        ld (en_blink),a
ed1:
        ld hl,en_dstep
        inc (hl)
        ret
ed_dec:
        dec a
        ld (en_dtick),a
        cp 8
        ret nz
        ld hl,en_blink
        bit 1,(hl)
        ret z
        set 0,(hl)
        ret
ed_gone:
        xor a
        ld (en_on),a
        ret

death_2b:                       ; the street thug's death script ($512E): pose, ticks (type $01's hit,
        db 6,1, 7,5, 8,16, 0FFh,0FFh    ; falling and dead frames)
death_02:                       ; the gunman's ($4FB8): hit, falling (held while he falls: obj_02), dead
        db 3,10, 4,16, 5,16, 0FFh,0FFh

shot_boxes:                     ; his shots' boxes by kind ($CB0E, weapon 0): count, then dx, dy, half w, h
        dw sb_across, sb_across, sb_up, sb_upr, sb_upl
sb_across:
        db 1, 0,0,6,2
sb_up:
        db 1, 0,0,2,8
sb_upr:
        db 2, 2,-2,2,2, -2,2,2,2
sb_upl:
        db 2, 2,2,2,2, -2,-2,2,2

spawner:                        ; task_07: the records whose trigger x has come into view (x in [the
        ld a,(sp_idx)           ; camera, the camera + 256]; stage 1's trigger y are all in the fixed
        cp SPAWN_N              ; view), in order; a record left of the view holds the walk (as task_07)
        jr nc,sp_turn
        call sp_rec
        ld l,(ix+2)
        ld h,(ix+3)
        ld de,(cam_x)
        or a
        sbc hl,de
        ld de,256
        or a
        sbc hl,de
        jr c,sp_turn
        ld de,257
        or a
        sbc hl,de
        jr nc,sp_turn
        ld hl,sp_idx
        inc (hl)
        ld a,(ix+0)
        cp 02Bh                 ; the types ported so far: the street thug and the gunman up high (the
        jr z,sp_ok              ; others, events too, are passed over for now)
        cp 002h
        jr nz,spawner
sp_ok:
        ld a,(sp_cnt)           ; the cap (1): with the slot taken or others waiting, it waits its turn
        ld b,a
        ld a,(en_on)
        or b
        jr nz,sp_wait
        ld a,(sp_idx)
        dec a
        call en_spawn
        jr spawner
sp_wait:
        ld a,(sp_cnt)
        cp SP_WAIT
        jr nc,spawner           ; (more than SP_WAIT waiting: lost)
        ld hl,sp_head
        add a,(hl)
        and SP_WAIT-1
        ld e,a
        ld d,0
        ld hl,sp_fifo
        add hl,de
        ld a,(sp_idx)
        dec a
        ld (hl),a
        ld hl,sp_cnt
        inc (hl)
        jr spawner
sp_turn:                        ; the slot free: the oldest waiting one comes, at its own place, on the
        ld a,(en_on)            ; screen if that is in view (robocop2's rule, the user's choice there)
        or a
        ret nz
        ld a,(sp_cnt)
        or a
        ret z
        dec a
        ld (sp_cnt),a
        ld hl,sp_head
        ld e,(hl)
        ld a,e
        inc a
        and SP_WAIT-1
        ld (hl),a
        ld d,0
        ld hl,sp_fifo
        add hl,de
        ld a,(hl)
        jp en_spawn

sp_rec:                         ; A = a record: IX -> it
        ld l,a
        ld h,0
        ld e,l
        ld d,h
        add hl,hl
        add hl,de
        add hl,hl
        add hl,de
        add hl,hl               ; 14 a record
        ld de,spawn_list
        add hl,de
        push hl
        pop ix
        ret

en_spawn:                       ; A = a record: the enemy from it (obj_spawn $2822: the object from zero,
        call sp_rec             ; then the record's fields, frame 1)
        xor a
        ld (en_flash),a
        ld hl,en_xf
        ld b,en_close-en_xf
esp1:
        ld (hl),0
        inc hl
        djnz esp1
        ld a,(ix+0)
        ld (en_type),a
        ld a,(ix+1)
        ld (en_var),a
        ld l,(ix+6)
        ld h,(ix+7)
        ld (en_x),hl
        ld l,(ix+8)
        ld h,(ix+9)
        ld (en_y),hl
        ld a,(ix+10)
        ld (en_pal),a
        ld a,(ix+11)
        ld (en_hp),a
        ld a,(ix+12)
        ld (en_f1e),a
        xor a
        ld (en_fire),a
        ld (en_burst),a
        ld (en_nshot),a
        ld (en_air),a
        ld (en_face),a
        inc a
        ld (en_frame),a
        ld (en_on),a
        ret


; --- the gunman up high (obj_02 $6770, docs/ARCADE_ANALYSIS.md "The gunman up high and the enemies'
; bullets"): variant 2 aims at once, the others rise first (frames 6, 7); then his aim every 60
; ticks (+$1D) and his fire by the record's +$1E: 1 a shot every 41 ticks, 2 bursts of 4
gm_ai:
        ld a,(en_dead)
        or a
        jr z,gm_alive
        ld a,(en_frame)         ; killed: his fall's frame (4) holds while he falls (+$1B = FFh) and
        cp 4                    ; ends once he has landed (0)
        ret nz
        ld a,(en_air)
        or a
        ld a,0FFh
        jr nz,gmd1
        xor a
gmd1:
        ld (en_dtick),a
        ret
gm_alive:
        ld a,(en_act)
        or a
        jr nz,gm1
        ld a,(en_var)           ; the first tick: variant 2 is up at once, the others rise (frames 6, 7,
        cp 2                    ; 3 ticks each)
        jr z,gm_aimstart
        ld a,6
        ld (en_frame),a
        ld a,3
        ld (en_ticks),a
        ld a,0FFh
        ld (en_act),a
        ret
gm1:
        cp 0FFh
        jr nz,gm_aiming
        ld a,(en_ticks)         ; rising
        or a
        jr z,gm2
        dec a
        ld (en_ticks),a
        ret
gm2:
        ld a,3
        ld (en_ticks),a
        ld hl,en_frame
        inc (hl)
        ld a,(hl)
        cp 8
        ret c
gm_aimstart:                    ; up: +$1D and +$38 from 16, his aim (and his fire's first tick)
        ld a,16
        ld (en_anim),a
        ld (en_fire),a
        ld a,1
        ld (en_act),a
        call gm_aim
        jr gm_firing
gm_aiming:
        ld a,(en_anim)          ; +$1D counts to 60; there a new aim once +$38 is past 7
        cp 60
        jr c,gm3
        ld a,(en_fire)
        cp 8
        jr c,gm_firing
        xor a
        ld (en_anim),a
        call gm_aim
gm3:
        ld hl,en_anim
        inc (hl)
gm_firing:
        ld a,(en_f1e)           ; +$1E not 2: a shot every 41 ticks while +$1D is past 29
        cp 2
        jr z,gm_burst
        ld a,(en_fire)
        cp 40
        jr c,gm4
        ld a,(en_anim)
        cp 30
        ret c                   ; (+$38 waits at 40)
        xor a
        ld (en_fire),a
        call gm_shoot
gm4:
        ld hl,en_fire
        inc (hl)
        ret
gm_burst:                       ; +$1E 2: at +$1D 30 (or +$38 at 90) a burst, 4 shots 3 ticks apart
        ld a,(en_anim)
        cp 30
        jr z,gm5
        ret c
        ld a,(en_fire)
        cp 90
        jr nc,gm5
        inc a
        ld (en_fire),a
        jr gm6
gm5:
        xor a
        ld (en_fire),a
        ld (en_nshot),a
        ld a,8
        ld (en_burst),a
gm6:
        ld a,(en_burst)
        cp 2
        jr nc,gm7
        inc a
        ld (en_burst),a
        ret
gm7:
        xor a
        ld (en_burst),a
        ld a,(en_nshot)
        cp 4
        ret nc
        inc a
        ld (en_nshot),a
        jp gm_shoot

gm_aim:                         ; his aim (FUN_7E2A's direction / 2): 2 (down) frame 2 facing right, else
        call en_dir16           ; frame 1, facing left for 3-5
        srl a
        cp 2
        jr nz,gma1
        ld a,2
        ld (en_frame),a
        xor a
        ld (en_face),a
        ret
gma1:
        sub 2
        and 7
        cp 4
        ld a,0
        jr nc,gma2
        inc a
gma2:
        ld (en_face),a
        ld a,1
        ld (en_frame),a
        ret

gm_shoot:                       ; FUN_6B4A + FUN_6FB2: a bullet from his muzzle ($6BB6 by +$1E and
        ld a,(en_f1e)           ; frame: dx and the direction mirrored when he faces left), of type
        dec a                   ; +$1E, speed 22
        and 1
        add a,a
        add a,a
        add a,a                 ; 8 bytes a +$1E: frames 1 and 2 (dx, dy, direction, -)
        ld e,a
        ld a,(en_frame)
        dec a
        and 1
        add a,a
        add a,a
        add a,e
        ld e,a
        ld d,0
        ld hl,gm_muzzle
        add hl,de
        ld c,(hl)               ; dx
        inc hl
        ld b,(hl)               ; dy
        inc hl
        ld a,(hl)               ; the direction
        push af
        ld a,(en_face)
        or a
        jr z,gs1
        ld a,c
        neg
        ld c,a
        pop af
        neg
        add a,8
        and 0Fh
        push af
gs1:
        ld a,c                  ; HL = x + dx
        ld e,a
        rla
        sbc a,a
        ld d,a
        ld hl,(en_x)
        add hl,de
        push hl
        ld a,b                  ; DE = y + dy
        ld e,a
        rla
        sbc a,a
        ld d,a
        ld hl,(en_y)
        add hl,de
        ex de,hl
        pop hl
        ld a,(en_f1e)
        ld c,a
        pop af
        jp eb_fire

gm_muzzle:                      ; $6BB6 for type 2: +$1E 1 frame 1, frame 2; +$1E 2 frame 1, frame 2
        db 15,7,2,0, 1,22,4,0, 18,10,2,0, 0,19,4,0

en_dir16:                       ; A = his direction from it in 16 steps (FUN_7E2A: 0 right, 4 down, 8 left,
        ld hl,(rx)              ; 12 up): k = the thresholds at $7EC2 that |dy| x 256 / |dx| passes, then
        ld de,(en_x)            ; the quadrant ($7ECC): right-down k, right-up 16 - k, left-down 8 - k,
        or a                    ; left-up 8 + k; dx 0: down 4, up 12 (anchors: their feet)
        sbc hl,de
        ld c,0                  ; bit 1: he is left of it, bit 0: above it
        jr nc,ed16a
        set 1,c
        call neg_hl
ed16a:
        push hl                 ; |dx|
        ld hl,(ry)
        ld de,(en_y)
        or a
        sbc hl,de
        jr nc,ed16b
        set 0,c
        call neg_hl
ed16b:
        pop de                  ; DE = |dx|, HL = |dy|
        ld a,d
        or e
        jr nz,ed16c
        ld a,4
        bit 0,c
        ret z
        ld a,12
        ret
ed16c:
        push bc
        ld a,h                  ; |dy| x 256 / |dx| (|dy| past 255: past every threshold; none on the
        or a                    ; screen)
        ld bc,0FFFFh
        jr nz,ed16d
        ld b,l
        ld c,0
        call div16
ed16d:
        ld hl,dir_thr
        ld e,0                  ; k
ed16e:
        ld a,(hl)
        inc hl
        push hl
        ld h,(hl)
        ld l,a
        or a
        sbc hl,bc               ; the threshold - the ratio: carry when the ratio is past it
        pop hl
        inc hl
        jr nc,ed16f
        inc e
        ld a,e
        cp 4
        jr c,ed16e
ed16f:
        pop bc
        ld a,c                  ; left xor above: 4 - k
        srl a
        xor c
        and 1
        ld a,e
        jr z,ed16g
        neg
        add a,4
ed16g:
        ld e,a
        ld a,c
        and 3
        ld c,a
        ld b,0
        ld hl,dir_quad
        add hl,bc
        ld a,(hl)
        add a,e
        and 0Fh
        ret

dir_thr:                        ; $7EC2: tan 11.25, 33.75, 56.25 and 78.75 degrees in 1/256
        dw 50, 171, 383, 1287
dir_quad:                       ; $7ECC by (left, above): right-down, right-up, left-down, left-up
        db 0, 12, 4, 8

neg_hl:
        ld a,h
        cpl
        ld h,a
        ld a,l
        cpl
        ld l,a
        inc hl
        ret

div16:                          ; BC = BC / DE (unsigned; HL = the remainder)
        ld hl,0
        ld a,b
        ld b,8
dv1:
        rla
        adc hl,hl
        sbc hl,de
        jr nc,dv2
        add hl,de
dv2:
        djnz dv1
        rla
        cpl
        ld b,a
        ld a,c
        ld c,b
        ld b,8
dv3:
        rla
        adc hl,hl
        sbc hl,de
        jr nc,dv4
        add hl,de
dv4:
        djnz dv3
        rla
        cpl
        ld b,c
        ld c,a
        ret

; --- the enemies' bullets ($FF983C's projectiles): made by FUN_6FB2, moved by task_17, drawn by
; task_14 behind RoboCop; their hits on him are the HuC6280's (docs/ARCADE_ANALYSIS.md)
eb_fire:                        ; A = the direction (0-15), C = the type, HL = x, DE = y: a bullet when
        push af                 ; its muzzle is in the camera's view (x and y within 256 of it), he is
        ld a,(r_state)          ; in play ($FF8FB9 bit 0: not while he dies, inferred) and one is free
        cp 6
        jr z,ebf_no0
        push hl
        push de
        ld de,(cam_x)           ; x - the camera (cam_x + 256) in 0-255
        or a
        sbc hl,de
        ld de,256
        or a
        sbc hl,de
        jr c,ebf_no
        ld a,h
        or a
        jr nz,ebf_no
        pop de
        push de
        ld hl,-256              ; y - the camera's (256) in 0-255
        add hl,de
        ld a,h
        or a
        jr nz,ebf_no
        ld ix,eb_tab
        ld b,EB_N
ebf1:
        ld a,(ix+0)
        or a
        jr z,ebf2
        ld de,EB_LEN
        add ix,de
        djnz ebf1
ebf_no:
        pop de
        pop hl
ebf_no0:
        pop af
        ret
ebf2:
        pop de
        pop hl
        pop af
        ld (ix+0),c
        ld (ix+1),a
        ld (ix+2),0
        ld (ix+3),l
        ld (ix+4),h
        ld (ix+5),0
        ld (ix+6),e
        ld (ix+7),d
        ld (ix+12),0
        ld (ix+13),0
        add a,a                 ; its speed: 22 x the direction's unit ($70D2), 8.8
        add a,a
        ld e,a
        ld d,0
        ld hl,eb_vel
        add hl,de
        ld a,(hl)
        ld (ix+8),a
        inc hl
        ld a,(hl)
        ld (ix+9),a
        inc hl
        ld a,(hl)
        ld (ix+10),a
        inc hl
        ld a,(hl)
        ld (ix+11),a
        ret

eb_update:                      ; task_17, each bullet: its spark's ticks (+$1F), else its move; gone 8 px
        ld a,(r_seq)            ; out of the camera's view; on the street's ground the spark (3 ticks);
        and 3                   ; against his body (the HuC6280's test) the spark (4 ticks) and his loss
        ret nz                  ; ($2335 by type, x DAMAGE_X); all wait while he draws his gun
        ld ix,eb_tab
        ld b,EB_N
ebu1:
        push bc
        ld a,(ix+0)
        or a
        jp z,ebu9
        ld a,(ix+12)
        or a
        jr z,ebu2
        dec a
        ld (ix+12),a
        jp nz,ebu9
        ld (ix+0),0             ; the spark is over
        jp ebu9
ebu2:
        ld e,(ix+8)             ; x += vx
        ld d,(ix+9)
        ld a,d
        rla
        sbc a,a
        ld b,a
        ld c,d
        ld a,(ix+2)
        add a,e
        ld (ix+2),a
        ld l,(ix+3)
        ld h,(ix+4)
        adc hl,bc
        ld (ix+3),l
        ld (ix+4),h
        ld e,(ix+10)            ; y += vy
        ld d,(ix+11)
        ld a,d
        rla
        sbc a,a
        ld b,a
        ld c,d
        ld a,(ix+5)
        add a,e
        ld (ix+5),a
        ld l,(ix+6)
        ld h,(ix+7)
        adc hl,bc
        ld (ix+6),l
        ld (ix+7),h
        ld l,(ix+3)             ; gone at or left of the camera - 8, or right of it + 264
        ld h,(ix+4)
        ld de,(cam_x)
        or a
        sbc hl,de               ; x - the camera + 256
        jp c,ebu_gone
        ld de,249
        or a
        sbc hl,de
        jp c,ebu_gone
        ld de,272
        or a
        sbc hl,de
        jp nc,ebu_gone
        ld l,(ix+6)             ; y at or above the camera's (256) - 8: gone
        ld h,(ix+7)
        ld de,249
        or a
        sbc hl,de
        jp c,ebu_gone
        ld de,FLOOR_Y-249       ; the street's ground (FUN_1C32; the ledges' walls come with the ground
        or a                    ; probes): the spark, 3 ticks
        sbc hl,de
        jr c,ebu3
        ld (ix+12),3
        jr ebu9
ebu3:
        ld a,(r_state)          ; (not while he dies)
        cp 6
        jr z,ebu9
        call robo_body          ; his body against the bullet's box by direction ($24DA)
        ld a,(ix+1)
        add a,a
        add a,a
        ld e,a
        ld d,0
        ld hl,eb_box
        add hl,de
        ld a,(hl)               ; dx
        ld e,a
        rla
        sbc a,a
        ld d,a
        push hl
        ld l,(ix+3)
        ld h,(ix+4)
        add hl,de
        ld (bx_b),hl
        pop hl
        inc hl
        ld a,(hl)               ; dy
        ld e,a
        rla
        sbc a,a
        ld d,a
        push hl
        ld l,(ix+6)
        ld h,(ix+7)
        add hl,de
        ld (bx_b+2),hl
        pop hl
        inc hl
        ld a,(hl)
        ld (bx_b+4),a
        inc hl
        ld a,(hl)
        ld (bx_b+5),a
        call box_hit
        jr z,ebu9
        ld (ix+12),4            ; a hit: the spark, his loss
        ld e,(ix+0)
        ld d,0
        ld hl,eb_damage
        add hl,de
        ld a,(hl)
        call robo_loss
        jr ebu9
ebu_gone:
        ld (ix+0),0
ebu9:
        ld de,EB_LEN
        add ix,de
        pop bc
        dec b
        jp nz,ebu1
        ret

eb_place:                       ; each bullet's sprite: y = its page line - 9 (centred; 216 moves up a
        xor a                   ; line), x = its x - 8 on the plane (-32..-1: EC and x + 32); on the
        ld (eb_cnt),a           ; plane when its lines reach the display's (+13 bit 0)
        ld ix,eb_tab
        ld b,EB_N
epl1:
        ld (ix+13),0
        ld a,(ix+0)
        or a
        jr z,epl9
        ld l,(ix+6)             ; its top line: y - 264, from VIEW_Y - 15 to VIEW_Y + 211
        ld h,(ix+7)
        ld de,-264
        add hl,de
        ld a,h
        or a
        jr nz,epl9
        ld a,l
        cp VIEW_Y-15
        jr c,epl9
        cp VIEW_Y+212
        jr nc,epl9
        dec a
        cp 216
        jr nz,epl2
        dec a
epl2:
        ld (ix+14),a
        ld l,(ix+3)             ; x - 8 - WORLD_X0 - the plane's left
        ld h,(ix+4)
        ld de,-WORLD_X0-8
        add hl,de
        ld de,(spr_base)
        or a
        sbc hl,de
        ld c,1
        ld a,h
        or a
        jr z,epl3
        inc a
        jr nz,epl9
        ld a,l
        cp 0E0h
        jr c,epl9
        add a,32
        ld l,a
        ld c,081h
epl3:
        ld (ix+15),l
        ld (ix+13),c
        ld hl,eb_cnt
        inc (hl)
epl9:
        ld de,EB_LEN
        add ix,de
        djnz epl1
        ret

eb_rows:                        ; DE -> after his rows: a row for each bullet kept, within the table's 32
        xor a                   ; (one past it is left out); DE -> after them
        ld (n_eb),a
        ld a,(n_en)
        ld b,a
        ld a,(n_robo)
        add a,b
        add a,SPR0
        ld b,a
        ld a,32
        sub b
        ld c,a                  ; the room
        jr nc,ebr0
        ld c,0
ebr0:
        ld ix,eb_tab
        ld b,EB_N
ebr1:
        ld a,(ix+13)
        and 3
        cp 1
        jr nz,ebr9
        ld a,c
        or a
        jr nz,ebr2
        set 1,(ix+13)           ; no room left: left out
        jr ebr9
ebr2:
        dec c
        ld a,(ix+14)
        ld (de),a
        inc de
        ld a,(ix+15)
        ld (de),a
        inc de
        call eb_kind
        add a,EB_SLOT-5
        add a,a
        add a,a
        ld (de),a
        inc de
        xor a
        ld (de),a
        inc de
        ld hl,n_eb
        inc (hl)
ebr9:
        push de
        ld de,EB_LEN
        add ix,de
        pop de
        djnz ebr1
        ret

eb_kind:                        ; IX -> a bullet: A = its sprite kind (tools/msxsprites.py: 5-12 by its
        ld a,(ix+12)            ; direction, 13 the spark)
        or a
        ld a,13
        ret nz
        push hl
        push de
        ld e,(ix+1)
        ld d,0
        ld hl,eb_kinds
        add hl,de
        ld a,(hl)
        pop de
        pop hl
        ret

eb_colours:                     ; E = the set: the bullets' colour rows (SPR_SHOTS' records), after his;
        ld a,(n_eb)             ; EC: bit 7 on every line
        or a
        ret z
        ld a,(n_en)
        ld b,a
        ld a,(n_robo)
        add a,b
        add a,RSPR0
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld a,e
        or a
        ld bc,03800h            ; 1F800h
        jr z,ebc1
        ld bc,02800h            ; 1E800h
ebc1:
        add hl,bc
        di
        ld a,7
        call vram_at
        ei
        ld a,SPR_BANK
        ld (BANK_8000),a
        ld ix,eb_tab
        ld b,EB_N
ebc2:
        push bc
        ld a,(ix+13)
        and 3
        cp 1
        jr nz,ebc4
        call eb_kind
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
        ld a,(ix+13)
        and 080h
        ld c,a
        ld b,16
ebc3:
        ld a,(hl)
        or c
        out (VDP_DATA),a
        inc hl
        djnz ebc3
ebc4:
        ld de,EB_LEN
        add ix,de
        pop bc
        djnz ebc2
        ret

sh_rows:                        ; DE -> after the bullets: a row for each shot on the plane the budget
        xor a                   ; keeps, within the table's 32 (one past it is left out: shot_hid); DE ->
        ld (n_sh),a             ; after them
        ld a,(n_en)
        ld b,a
        ld a,(n_robo)
        add a,b
        ld b,a
        ld a,(n_eb)
        add a,b
        add a,SPR0
        ld b,a
        ld a,32
        sub b
        ld c,a                  ; the room
        jr nc,shr0
        ld c,0
shr0:
        ld ix,sh_tab
        ld b,NSHOTS
        ld h,1                  ; the shot's bit
shr1:
        ld a,(ix+0)
        cp HIDE_Y
        jr z,shr9
        ld a,c
        or a
        jr nz,shr2
        ld (ix+0),HIDE_Y        ; no room left: left out this tick
        ld a,(shot_hid)
        or h
        ld (shot_hid),a
        jr shr9
shr2:
        dec c
        ld a,(ix+0)
        ld (de),a
        inc de
        ld a,(ix+1)
        ld (de),a
        inc de
        ld a,(ix+2)
        ld (de),a
        inc de
        xor a
        ld (de),a
        inc de
        ld a,(n_sh)
        inc a
        ld (n_sh),a
shr9:
        inc ix
        inc ix
        inc ix
        inc ix
        sla h
        djnz shr1
        ret

sh_count:                       ; A = the shots on the plane not left out (sh_tab's rows; B kept)
        push hl
        push bc
        ld hl,sh_tab
        ld bc,NSHOTS*256
shn1:
        ld a,(hl)
        cp HIDE_Y
        jr z,shn2
        inc c
shn2:
        inc hl
        inc hl
        inc hl
        inc hl
        djnz shn1
        ld a,c
        pop bc
        pop hl
        ret

sh_colours:                     ; E = the set: the shots' colour rows (SPR_SHOTS by kind), after the
        ld a,(n_sh)             ; bullets'
        or a
        ret z
        ld a,(n_en)
        ld b,a
        ld a,(n_robo)
        add a,b
        ld b,a
        ld a,(n_eb)
        add a,b
        add a,SPR0
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld a,e
        or a
        ld bc,03800h            ; 1F800h
        jr z,shc1
        ld bc,02800h            ; 1E800h
shc1:
        add hl,bc
        di
        ld a,7
        call vram_at
        ei
        ld a,SPR_BANK
        ld (BANK_8000),a
        ld ix,sh_tab
        ld b,NSHOTS
shc2:
        push bc
        ld a,(ix+0)
        cp HIDE_Y
        jr z,shc3
        ld l,(ix+3)             ; the kind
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
shc3:
        inc ix
        inc ix
        inc ix
        inc ix
        pop bc
        djnz shc2
        ret

eb_vel:                         ; by direction: vx, vy in 8.8 (speed 22 x $70D2's units; its quirk kept:
        dw 1056,0, 990,528, 748,990, 528,1298, 0,1408, -418,1298, -748,990, -990,528 ; direction 5's
        dw -1056,0, -990,-528, -748,-990, -418,-1298, 0,-1408, 418,-1298, 748,-990, 990,-528 ; x)
eb_box:                         ; by direction: dx, dy, half w, half h ($24DA's boxes for types 1, 2)
        db 0,0,8,2, 4,4,4,4, 4,4,4,4, 4,4,4,4, 0,0,2,8, -4,4,4,4, -4,4,4,4, -4,4,4,4
        db 0,0,8,2, -4,-4,4,4, -4,-4,4,4, -4,-4,4,4, 0,0,2,8, 4,-4,4,4, 4,-4,4,4, 4,-4,4,4
eb_kinds:                       ; by direction: the sprite kind ($3893E's cells, $70DA's flips)
        db 5, 7, 7, 7, 11, 8, 8, 8, 6, 9, 9, 9, 12, 10, 10, 10
eb_damage:                      ; his loss by the bullet's type ($2335), x DAMAGE_X
        db 0, 2*DAMAGE_X, 2*DAMAGE_X, 30*DAMAGE_X, 2*DAMAGE_X, 4*DAMAGE_X, 10*DAMAGE_X, 6*DAMAGE_X
        db 10*DAMAGE_X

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
        ld a,e                  ; a new composition: its patterns, slot 0 on: the n main entries (his
        or a                    ; pairs are never cut: no one-layer versions)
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
        pop de
ru_rows:                        ; his colour rows again only when they differ from the set's
        ld hl,set_rows
        ld a,e
        or a
        jr z,ru_r0
        ld hl,set_rows+SET_ROWS
ru_r0:
        push hl
        call ru_place           ; their place (after the enemy's rows) and the flash (bit 7)
        cp (hl)
        jr nz,ru_col
        inc hl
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
        call ru_place
        ld (de),a
        inc de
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
        ld a,(n_en)             ; his first colour row: RSPR0 + the enemy's rows
        add a,RSPR0
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld a,e
        or a
        ld bc,03800h            ; 1F800h
        jr z,ru2a
        ld bc,02800h            ; 1E800h
ru2a:
        add hl,bc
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
        ld c,a
        ld a,(r_hurt)           ; a hit's flash: every line FLASH_COL (CC kept: A|B is FLASH_COL too)
        or a
        jr z,ru_c1b
        ld a,c
        or FLASH_COL
        ld c,a
        ld b,16
ru_c1a:
        ld a,(hl)
        and 040h
        or c
        out (VDP_DATA),a
        inc hl
        djnz ru_c1a
        jr ru_c4
ru_c1b:
        ld a,c
        or a
        jr nz,ru_c2
        ld bc,01000h+VDP_DATA
        otir
        jr ru_c4
ru_c2:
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

ru_place:                       ; A = his rows' place (the enemy's rows) | 80h during a hit's flash
        ld a,(r_hurt)
        or a
        ld a,(n_en)
        ret z
        or 080h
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
        ld (e_set_rows),a
        ld (e_set_rows+E_SET_ROWS),a
        xor a
        ld (en_on),a
        ld (n_en),a
        ld (sp_idx),a
        ld (sp_cnt),a
        ld (sp_head),a
        ld (en_hid),a
        ld (en_close),a
        ld (e_n),a
        ld (e_nb),a
        ld (en_cut),a
        ld (n_eb),a
        ld (eb_cnt),a
        ld hl,eb_tab            ; no bullets
        ld b,EB_N*EB_LEN
si_eb:
        ld (hl),a
        inc hl
        djnz si_eb
        ld hl,0
        ld (cut_mask),hl
        xor a
        ld (spr_set),a
        ld hl,03000h+SHOT_SLOT*32   ; the shots' patterns, set 0
        ld de,SPR_SHOTS
        ld b,5
        call si_shots
        ld hl,02000h+SHOT_SLOT*32   ; set 1
        ld de,SPR_SHOTS
        ld b,5
        call si_shots
        ld hl,03000h+EB_SLOT*32 ; the bullets' (kinds 5-13), set 0
        ld de,SPR_SHOTS+5*48
        ld b,9
        call si_shots
        ld hl,02000h+EB_SLOT*32 ; set 1
        ld de,SPR_SHOTS+5*48
        ld b,9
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
        ld bc,04000h+TAG_BG     ; (the darkest entry: the text without bars, 4 sprites)
        call tg_fill
        pop hl
        ld a,7
        call vram_at
        ld hl,tag_sat
        ld bc,01000h+VDP_DATA
        otir
        ld a,216
        out (VDP_DATA),a
        ei
        ret
si_shots:                       ; B patterns from SPR_SHOTS' 48-byte records at DE (offset in its bank)
        push bc                 ; to HL on
        push de
        di
        ld a,7
        call vram_at
        ei
        ld a,SPR_BANK
        ld (BANK_8000),a
        pop hl
        ld de,08000h
        add hl,de
        pop bc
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
tag_energy:                     ; a test build: his energy in the tag's fourth sprite (pattern slot 63, both
        ld a,(r_energy)         ; sets) when it changes
        ld hl,tag_e
        cp (hl)
        ret z
        ld (hl),a
        ld c,0                  ; tens
te1:
        cp 10
        jr c,te2
        sub 10
        inc c
        jr te1
te2:
        ld b,a                  ; units
        ld a,c
        ld hl,tag_buf
        call te_glyph
        ld a,b
        call te_glyph
        ld hl,03000h+63*32      ; 1F7E0h
        call te_put
        ld hl,02000h+63*32      ; 1E7E0h
te_put:
        di
        ld a,7
        call vram_at
        ei
        ld hl,tag_buf
        ld bc,02000h+VDP_DATA
        otir
        ret
te_glyph:                       ; A = a digit: its 16 rows at HL (4 blank, 7 of the glyph, 5 blank)
        push bc
        ld e,a
        add a,a
        add a,a
        add a,a
        sub e                   ; 7 digit
        ld e,a
        ld d,0
        ex de,hl
        ld bc,tag_digits
        add hl,bc
        ex de,hl
        xor a
        ld b,4
tg1:
        ld (hl),a
        inc hl
        djnz tg1
        ld b,7
tg2:
        ld a,(de)
        ld (hl),a
        inc hl
        inc de
        djnz tg2
        xor a
        ld b,5
tg3:
        ld (hl),a
        inc hl
        djnz tg3
        pop bc
        ret

tg_fill:                        ; B bytes of colour C to VRAM
        ld a,c
        out (VDP_DATA),a
        djnz tg_fill
        ret
tag_sat:                        ; y = the line + R#23 - 1; patterns 240-252 (slots 60-63): the text, his
        db 4+VIEW_Y-1,16,240,0, 4+VIEW_Y-1,32,244,0, 4+VIEW_Y-1,48,248,0, 4+VIEW_Y-1,72,252,0  ; energy

        include "pal.inc"
        include "tag.inc"
        include "spawn1.inc"
