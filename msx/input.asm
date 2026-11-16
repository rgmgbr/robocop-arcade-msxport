; msx/input.asm (included by msx/game.asm): the inputs: joystick 1 or the keyboard.

; --- inputs: joystick 1 or the keyboard (cursor keys, SPACE attacks, M jumps); joystick button A
; attacks, B jumps. As read_inputs ($18A2): joy_new = newly pressed, attack held 48 ticks repeats.
        if TAG
grade_keys:                     ; a test build: keys 9 and 0, the HUD's diagnosis on the MSX2 on and off
        ld a,1                  ; (hud_diag: msx/isr.asm); keys 1-3 (keyboard row 0 bits 1-3, 0 =
        call kb_row             ; pressed) choose the colour grade, to compare them on a real display;
        bit 1,a                 ; keys 6, 7 and 8
        jr nz,gk_d1
        ld a,1
        ld (hud_diag),a
gk_d1:
        xor a
        call kb_row
        bit 0,a
        jr nz,gk_d2
        xor a
        ld (hud_diag),a
gk_d2:
        xor a
        call kb_row             ; the gunmen up high at once (fo_lim: 1, 3, FO_N), to weigh the
        ld c,1                  ; arcade's number against the Z80's speed on a real machine
        bit 6,a
        jr z,gk_fo
        ld c,3
        bit 7,a
        jr z,gk_fo
        push af
        ld a,1
        call kb_row
        rrca
        pop bc
        ld a,b
        ld c,FO_N
        jr c,gk_g
gk_fo:
        push af
        ld a,c
        ld (fo_lim),a
        pop af
gk_g:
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

        if CHEAT
cheat_far:                      ; (a cheat build, tools/mkrom.py --cheat) F5 and F4: msx/far3.asm
        ld a,(sh_a)             ; x_cheat_keys, the bank at A000h kept
        push af
        ld a,FAR3_BANK
        call mapa
        call cheat_keys
        pop af
        jp mapa
        endif

read_input:
        if TAG
        call grade_keys
        endif
        if CHEAT
        call cheat_far
        endif
        ld a,15                 ; joystick 1 straight from the PSG (the VBL's music writes the PSG: the
        di                      ; BIOS's GTSTCK and GTTRIG select a register with interrupts on); the
        out (0A0h),a            ; interrupts off for each register's select and access only (the music
        in a,(0A2h)             ; selects others, never 14 or 15, in between; F4b-1: the split's display
        and 0BFh                ; off waited 99 T-states for both)
        out (0A1h),a            ; (port 1)
        ei
        ld a,14
        di
        out (0A0h),a
        in a,(0A2h)             ; its pins, 0 pressed: bits 0-3 up, down, left, right; 4 A; 5 B
        ei
        cpl
        ld b,a
        and 00Fh                ; (up 1, down 2, left 4, right 8)
        ld c,a
        ld a,8                  ; (cf2i) the cursor keys and SPACE from row 8 (kb_row), not the BIOS's
        call kb_row             ; GTSTCK and GTTRIG: their matrix read held the interrupts off up to 93
        bit 0,a                 ; T-states (C-BIOS), the split's interrupt 89 T late (cf2h's gate)
        jr nz,ri_sp
        set 4,b                 ; (SPACE: an attack, as the joystick's A)
ri_sp:
        inc c
        dec c
        jr nz,ri1               ; (the joystick's directions first, as before)
        cpl
        rrca
        rrca
        rrca
        rrca
        and 00Fh                ; bits 0-3 left, up, down, right (1 pressed)
        ld e,a
        ld d,0
        ld hl,kb_dir
        add hl,de
        ld c,(hl)
ri1:
        bit 4,b
        jr z,ri2
        set 4,c
ri2:
        bit 5,b
        jr nz,ri_jmp
        ld a,4
        call kb_row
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
kb_dir:                         ; row 8's cursor keys (bits 0-3 left, up, down, right) -> up 1, down 2,
        db 0, 4, 1, 1+4, 2, 2+4, 0, 4       ; left 4, right 8: GTSTCK's keyboard table (C-BIOS 0.31's
        db 8, 0, 1+8, 1, 2+8, 2, 8, 0       ; at 1820h; opposite keys cancel) through its 0-8 to the bits

