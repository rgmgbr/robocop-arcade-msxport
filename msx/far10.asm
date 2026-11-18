; msx/far10.asm: the tenth far bank (FAR10_BANK: tools/mkrom.py's tenth --far, bank 56; F7b's room, 2026-11-18), mapped
; at A000h while its code runs: code moved out of the full banks FAR5 (RoboCop on the arcade's ground) and FAR6 (weapon
; 2's pictures for item D), and the lifts' pictures loaded at a map's start. Its jump table first, in msx/equ.inc's order
; (mkrom checks it). Its callers: the fixed code's stubs (msx/robocop.asm pg_*_w) and x_game_init's far_go (msx/
; gameinit_far.asm). Nothing here maps A000h, nor the sound's bank 3Fh at 8000h itself (sfx and the fixed routines put
; back what they map): the MSX Pico+ rule (B800h-BFFFh) holds for code anywhere in this bank.
        include "main_labels.inc"
        org FAR_AT
j_w2pv10:    jp x_w2pv10        ; (x_game_init, after D's pictures) weapon 2's pictures for D, the lifts' pictures
j_pg_aim:    jp pg_aim_x        ; (msx/robocop.asm pg_*_w: RoboCop on the arcade's ground, maps 2-7)
j_pg_ground: jp pg_ground_x
j_pg_air:    jp pg_air_x
j_kb_hit:    jp x_kb_hit        ; (msx/robocop.asm kb_far: RoboCop knocked back, msx/knock.asm)
j_kb_tick:   jp x_kb_tick

x_w2pv10:                       ; the lifts' pictures (map 4's platform: msx/liftvdp.asm), then weapon 2's for D
        call lv_load
        jp w2pv

; --- (F7b) the lifts' pictures into VRAM at the map's start: a map whose lifts are map 4's platform (look 0) has its
; picture (tools/msxlift.py's liftpic.inc: rows LVP_R0 on, 16 bytes each) at x 0-31 of page 3's lines LV_PY + LVP_R0
; on (msx/equ.inc LV_*); the screen is off, the VDP idle (x_game_init, before the first picture)
        include "liftpic.inc"
        if LVP_R0-LV_R0
        error "msx/far10.asm: liftpic.inc's first row is not msx/equ.inc's LV_R0 (tools/msxlift.py)"
        endif
        if LVP_ROWS-LV_ROWS
        error "msx/far10.asm: liftpic.inc's rows are not msx/equ.inc's LV_ROWS (tools/msxlift.py)"
        endif
        if (LV_PY+LV_R0)/128 - (LV_PY+LV_R0+LV_ROWS-1)/128
        error "msx/far10.asm: the lift's picture crosses a 16 KB block"
        endif
lv_load:
        ld a,(lf_n)
        or a
        ret z
        ld a,(LF_RAM+1)         ; (the first lift's look: 0 map 4's platform; the cage of maps 6-7 not yet)
        or a
        ret nz
        ld hl,lv_pic
        ld de,(LV_PY+LV_R0)*128-(LV_PY+LV_R0)/128*16384
        ld b,LV_ROWS
lvl1:
        push bc
        ex de,hl
        ld a,(LV_PY+LV_R0)/128
        call vram_ati
        ex de,hl
        ld bc,16*256+VDP_DATA
        otir
        push hl
        ld hl,128
        add hl,de
        ex de,hl
        pop hl
        pop bc
        djnz lvl1
        ret

; --- (b4f; msx/solids.asm's in FAR6 until F7b) weapon 2's ten pictures for item D (x_game_init, after msx/pvdp.asm's
; own: the atlases are in VRAM). On
; map 2 each sprite of each aim (w2_tab) goes into page 3 at msx/pvw2.inc's place, its rows with pixels, 4 bpp in
; its colour rows' colours (W2-06's; D draws them LMMM TIMP: no entry 0). The across aims' sprite 2 leaves out its
; columns 0-2, which sprite 1 covers (x_sd_w2d's offsets 13 and 3 px apart: 18 pixels of other colours), so that D
; shows the sprites' look with the shot's own row first, whatever order D draws them in. pv_w2k 0 then; else FFh: D
; leaves weapon 2's sprites out (maps 1 and 3-7 have no weapon 2 today; docs/F5_DESIGN.md 6.8a).
; (b4g) The rows come 4 bpp from tools/msxw2.py (w2_pv.inc, in pvw2.inc's order; it checks the places and that no
; picture crosses a 16 KB block): a picture's first row's address through vram_ati (R#14), then each row 8 OUTIs and
; the next line's address (+128) in two writes; b4f's pixel-pair loop made map 2's start 50 ms (3 VBLs) longer.
w2pv:
        ld a,0FFh
        ld (pv_w2k),a
        ld a,(st_map)
        cp 2
        ret nz
        xor a
        ld (pv_w2k),a
        ld ix,pvw2_tab
        ld hl,w2_pv
        ld c,VDP_DATA
        ld a,10
w2v1:
        push af                 ; (the pictures left)
        ld a,(ix+0)             ; its first row's line - 768
        add a,(ix+3)
        ld e,a
        srl a
        ld d,a                  ; (D: A14-A8, the carry A7)
        ld a,0
        rra
        ld b,a
        ld a,(ix+2)
        rrca
        or b
        ld b,a                  ; (B: A7-A0)
        ld a,d
        and 03Fh
        or 040h
        ld d,a                  ; D: A13-A8 with the write bit
        ld a,e
        rlca
        and 1
        add a,6                 ; A: A16-A14
        ld e,b                  ; E: A7-A0
        ex de,hl
        call vram_ati
        ex de,hl
        ld a,(ix+1)             ; B: its bytes, 8 a row
        add a,a
        add a,a
        add a,a
        ld b,a
w2v2:
        outi
        outi
        outi
        outi
        outi
        outi
        outi
        outi
        jr z,w2v4               ; (B 0: its last row done)
        ld a,e                  ; the next line's address
        add a,128
        ld e,a
        jr nc,w2v3
        inc d
w2v3:
        di
        out (VDP_CTRL),a
        ld a,d
        out (VDP_CTRL),a
        ei
        jr w2v2
w2v4:
        ld de,4
        add ix,de
        pop af
        dec a
        jr nz,w2v1
        ret
        include "w2_pv.inc"     ; (tools/msxw2.py: w2_pv, W2PV_LEN)
        if W2PV_LEN-8*(7+7+7+7+15+16+12+12+12+12)
        error "msx/far10.asm: w2_pv.inc's rows are not msx/pvw2.inc's (tools/msxw2.py)"
        endif
pvw2_tab:
        include "pvw2.inc"      ; (D's places, msx/pvdp.asm pv_ktab's kinds 14-23)

; --- RoboCop on the arcade's ground and knocked back (FAR5's until F7b: the room for the lifts' pictures there)
        include "pground_far.asm"
        include "knock.asm"
