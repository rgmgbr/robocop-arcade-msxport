; msx/far6.asm: the sixth far bank (FAR6_BANK: tools/mkrom.py's sixth --far), the type bank: the new types
; of maps 2-7 (docs/F5_DESIGN.md 4; F5a's a7). A map's st_xbank names its type bank; ty_init (FAR2's
; set-up, through far_go) writes ty_idx, the types the bank plays there, and the fixed code's one-line
; hooks (msx/enemies.asm tyx) run the entries below for those types only, mapped at A000h, the jump table
; first at the offsets every type bank keeps (msx/equ.inc ty_init ..., mkrom checks). A hook leaves this
; bank at A000h. Nothing here maps A000h, nor the sound's bank 3Fh at 8000h itself (en_sfx's snd_far
; maps 8000h back before it returns): the MSX Pico+ rule (B800h-BFFFh) holds for code anywhere here. The
; fixed routines called from here map at most 8000h and put it back (gnd_probe's map_word, snd_far),
; or come back here through a hook (en_damage's score_add and hop: tyx maps this same bank).
;
; A type's record (TR_*, read here only; docs/F5_DESIGN.md 4.4): the arcade's numbers by type. ty_rp
; lists them; ty_maps gives each map's (type, record) pairs. F5a ships an empty list: map 2's types come
; with F5. Lab 93 (LAB=93, never shipped) plays the street thug $2B here in every map, its record the
; fixed code's own numbers, so that its run equals the product's tick by tick.
        include "main_labels.inc"
        org FAR_AT
j_ty_init:   jp x_ty_init       ; (x_game_init, the map's set-up) ty_idx
j_ty_queue:  jp x_ty_queue      ; (sp_slot) its queue
j_ty_spawn:  jp x_ty_spawn      ; (en_spawn) its first action, its own set-up
j_ty_ai:     jp x_ty_ai         ; (x_ai3's end) its tick
j_ty_move:   jp x_ty_move       ; (en_move) its move and removal
j_ty_hits:   jp x_ty_hits       ; (en_hits) his shots, his punch, its touch
j_ty_death:  jp x_ty_death      ; (en_death) its death script
j_ty_hop:    jp x_ty_hop        ; (x_hop's end) its hop at its death
j_ty_pts:    jp x_ty_pts        ; (score_add's end) its points
j_ty_o1:     jp x_ty_o1         ; (o1_ai, map 2's rules) type $01's doorway and the van's riders
j_ty_o1s:    jp x_ty_o1s        ; (en_spawn, type $01) its first action
j_ty_o1k:    jp x_ty_o1k        ; (o1_ai's action 7) the kneel

; a record's fields
TR_QUEUE:  equ 0                ; the spawner's queue: 0 the street, 1 up high, 2 the field slots; FFh none
TR_FLAGS:  equ 1                ; TF_*
TF_CLASS:  equ 1                ;   its hit class in en_burst (the arcade's +$27, docs/F5_DESIGN.md 4.5: bits
TFB_CLASS: equ 0                ;   0, 1, 3 his shots and his punch, bit 1 its touch), set by its tick; else
TF_ARMOUR: equ 2                ;   always a target. Armoured ($4B74): of the shots, weapon 3 alone damages it
TFB_ARMOUR: equ 1
TF_NOPUNCH: equ 4               ;   his punch never reaches it
TFB_NOPUNCH: equ 2
TF_NOTOUCH: equ 8               ;   it never touches him
TFB_NOTOUCH: equ 3
TR_TICK:   equ 2                ; word: its tick (ty_ai jumps there; the fixed code or this bank)
TR_SPAWN:  equ 4                ; word: its own set-up at its spawn (0: none)
TR_HITS:   equ 6                ; word: its hit boxes ($D334): words by frame - 1, each -> a list (count, then
                                ;   dx, dy, half w, half h each; dx as it faces right, negated when en_face
                                ;   is 1: the arcade's +$14)
TR_TOUCH:  equ 8                ; word: its touch boxes ($CCD0) the same way (0: its hit boxes)
TR_NF:     equ 10               ; its frames in those tables (a later frame takes the last one's)
TR_TLOSS:  equ 11               ; his loss at its touch ($599C) x DAMAGE_X
TR_OLOSS:  equ 12               ; its own loss at its touch ($4D24; 0: none, as $09)
TR_KNOCK:  equ 13               ; his knock-back's distance ($596E when $585A >= 0; 0: none; msx/knock.asm)
TR_BOUNCE: equ 14               ; word: its bounce off him, 8.8 ($58B6 when $585A <= 0; 0: none)
TR_DEATH:  equ 16               ; word: its death script (pose, ticks pairs; FFh the end; $4FB8)
TR_HOPX:   equ 18               ; word: its hop's x speed away from him, 8.8 ($5CA8)
TR_HOPY:   equ 20               ; word: its y speed ($5D60; 0: no hop)
TR_PTS:    equ 22               ; word: its points, BCD, as pts_tab's (D the high byte; $1DBA)
TR_MX:     equ 24               ; word: its removal margin across ($78EA)
TR_MY:     equ 26               ; word: up and down
TR_LEN:    equ 28

tr_of:                          ; A = a type the bank plays: HL -> its record (A, DE spent)
        add a,ty_idx&255
        ld l,a
        ld h,ty_idx/256
        ld a,(hl)               ; (its index + 1)
        add a,a
        ld l,a
        ld h,0
        ld de,ty_rp-2
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ret
tr_word:                        ; DE = a field's offset: HL -> the working slot's record's word there: HL = it
        ld a,(en_type)          ; (A spent)
        push de
        call tr_of
        pop de
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ret

x_ty_init:                      ; (x_game_init, ty_idx zeroed by restart) the map's (type, record) pairs
        ld a,(st_map)           ; into ty_idx; o1_new, type $01's map 2 rules there (o1_maps)
        dec a
        ld e,a
        ld d,0
        ld hl,o1_maps
        add hl,de
        ld b,(hl)
        ld hl,o1_new
        ld (hl),b
        add a,a
        ld l,a
        ld h,0
        ld de,ty_maps
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
tyi1:
        ld a,(hl)               ; a type (0: the list's end)
        or a
        ret z
        ld (ty_any),a           ; (some type: the hot hooks' test, en_move and en_hits)
        inc hl
        add a,ty_idx&255
        ld e,a
        ld d,ty_idx/256
        ld a,(hl)               ; its record's index + 1
        inc hl
        ld (de),a
        jr tyi1

x_ty_queue:                     ; (sp_slot, IX -> its record at 8000h) C = its queue, NC; carry: none
        ld a,(ix+0)             ; (props, solids, a hostage: docs/F5_DESIGN.md 4.1)
        call tr_of
        ld a,(hl)               ; (TR_QUEUE)
        ld c,a
        cp 3
        ccf
        ret

x_ty_spawn:                     ; (en_spawn's end, IX -> its record at 8000h, B the record as queued) its
        ld a,(ix+13)            ; first action (+$18) and its delay (+$1A's low byte) as its action and its
        ld (en_act),a           ; action's ticks (docs/F5_DESIGN.md 5.2; its tick reads them), then its own
        ld a,(ix+14)            ; set-up
        ld (en_ticks),a
        ld de,TR_SPAWN
        call tr_word
        ld a,h
        or l
        ret z
        jp (hl)

; --- type $01 on map 2's rules (F5's b1; docs/F5_DESIGN.md 7.5; MAP2_TRUTH.md 4.3, 7.6): o1_maps by map
; 1-7 (1: o1_new; maps 3 and 5 keep stage 1's ways until their own steps)
o1_maps:
        db 0, 1, 0, 0, 0, 0, 0
x_ty_o1s:                       ; (en_spawn, IX -> its record at 8000h) a first action FFh (a doorway, +$18)
        ld a,(o1_new)           ; with its wait (+$1A's low byte, +$1B) as its action and ticks
        or a
        ret z
        ld a,(ix+13)
        cp 0FEh
        ret c
        ld (en_act),a
        ld a,(ix+14)
        ld (en_ticks),a
        if LAB == 97            ; (lab 97, never shipped: map 2's doorway thugs kneel, variant 2: T1-04)
        ld a,2
        ld (en_var),a
        endif
        ret
x_ty_o1:                        ; (o1_ai: +$18 FFh or FEh, or variant 5)
        ld a,(en_act)
        cp 0FEh
        jr nc,o1_door
        ld hl,(en_vx)           ; a rider (the van's +$23 bit 0: variant 5): its script with the speeds it
        push hl                 ; came with put back after it (the van gives them every tick: b6), no gravity
        ld hl,(en_vy)           ; (msx/enemies.asm en_move), a target and a touch as any $01 (+$27 3)
        push hl
        call o1_tick
        pop hl
        ld (en_vy),hl
        pop hl
        ld (en_vx),hl
        ret
o1_door:                        ; FFh: hidden, no target, no touch (msx/enemies.asm en_hits), +$1B counting
        inc a                   ; its wait down; when it is or becomes 0, FEh (still hidden this tick)
        jr nz,o1d_out
        inc a
        ld (en_hid),a
        ld hl,en_ticks
        ld a,(hl)
        or a
        jr z,o1d_fe
        dec (hl)
        ret nz
o1d_fe:
        ld a,0FEh
        ld (en_act),a
        xor a
        ld (en_anim),a
        ret
o1d_out:                        ; FEh ($61E2): frames 13, 14, 15, 16, five ticks each, facing right, no
        xor a                   ; target; then its script from its start, in this tick (o1_tick loads the
        ld (en_face),a          ; first pair: turned to him, a target)
        ld hl,en_anim
        or (hl)
        jr nz,o1d2
        ld a,(en_frame)
        cp 13
        jr nc,o1d1
        ld a,12
o1d1:
        inc a
        cp 17
        jr nc,o1d_go
        ld (en_frame),a
        ld (hl),5
o1d2:
        dec (hl)
        ret
o1d_go:
        xor a
        ld (en_act),a
        ld (en_ticks),a
        ld (en_scr),a
        ld (en_ph),a
        ld (hl),a
        jp o1_tick
x_ty_o1k:                       ; (action 7, variant 2) the kneel: on its first tick still, frame 5, turned to
        ld a,(o1_new)           ; him; nothing more (MAP2_TRUTH.md 4.3; map 1, 3 and 5: none, as before)
        or a
        ret z
        ld a,(en_ph)
        or a
        ret nz
        inc a
        ld (en_ph),a
        ld a,5
        ld (en_frame),a
        ld hl,0
        ld (en_vx),hl
        jp o_face

x_ty_ai:                        ; (x_ai3's end) its tick
        ld de,TR_TICK
        call tr_word
        jp (hl)

x_ty_death:                     ; (en_death, DE = its step x 2) HL -> its death script (here: en_death reads it
        push de                 ; at once), DE kept
        ld de,TR_DEATH
        call tr_word
        pop de
        ret

x_ty_pts:                       ; (score_add, from en_damage: the working slot's type) its points to the score
        ld de,TR_PTS
        call tr_word
        ex de,hl
        jp score_de

x_ty_hop:                       ; (x_hop, its death: en_damage cleared its speeds) its hop (FUN_5C64): the x
        ld a,(en_type)          ; speed away from him ($5CA8; right when its x is his or more, as x_hop's),
        call tr_of              ; the y speed ($5D60), in the air; none when the y speed is 0
        ld de,TR_HOPX
        add hl,de
        ld c,(hl)
        inc hl
        ld b,(hl)               ; BC = its x speed
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)               ; DE = its y speed
        ld a,d
        or e
        ret z
        ld hl,(en_x)
        push de
        ld de,(rx)
        or a
        sbc hl,de
        pop de
        jr nc,tho1
        xor a                   ; (left of him: to the left)
        sub c
        ld c,a
        sbc a,a
        sub b
        ld b,a
tho1:
        ld (en_vx),bc
        ld (en_svx),bc          ; (its tick gives en_vx back from en_svx while it flies: x_dh's)
        ld (en_vy),de
        ld a,1
        ld (en_air),a
        ret

; --- its move and removal (obj_after; en_move's for the fixed code's types, with its own margins)
x_ty_move:                      ; (en_move) x by its bounce while it has one, else by its speed (8.8); gone
        ld a,(en_type)          ; when x - the view's left is -TR_MX or less or past 256 + TR_MX, or y - cam_y
        call tr_of              ; -TR_MY or less or past 256 + TR_MY ($78EA: en_move's are 128); a killed one
        push hl                 ; in the air falls to the street in maps 1 and 5 (en_fall), and on the
        pop iy                  ; vertical maps anyone in the air has type $01's gravity and probes (o1_phys)
        ld a,(st_flags)
        rrca
        jr c,tm0
        ld a,(en_air)
        or a
        call nz,en_fall
tm0:
        ld de,(en_bounce)
        ld a,d
        or e
        jr nz,tm1
        ld de,(en_vx)
tm1:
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
        ld de,(cam_x)           ; (x - cam_x is x - the view's left + 256)
        or a
        sbc hl,de
        ld de,-257
        add hl,de
        ld e,(iy+TR_MX)
        ld d,(iy+TR_MX+1)
        call tm_win
        jr nc,tm_gone
        ld a,(st_flags)
        rrca
        jr nc,tm_y
        ld a,(en_air)
        or a
        call nz,o1_phys
tm_y:
        ld hl,(en_y)
        ld de,(cam_y)
        or a
        sbc hl,de
        dec hl
        ld e,(iy+TR_MY)
        ld d,(iy+TR_MY+1)
        call tm_win
        ret c
tm_gone:
        xor a
        ld (en_on),a
        ret
tm_win:                         ; HL = the distance - 1 past the window's near edge (without the margin),
        add hl,de               ; DE = the margin: carry when HL + DE is 0 to 255 + 2 DE (unsigned: a place
        ex de,hl                ; before the window wraps past it), as en_move's and en_ywin's tests
        add hl,hl
        inc h
        ex de,hl
        or a
        sbc hl,de
        ret

; --- his shots, his punch and its touch (task_19's obj_step3-5; en_hits's for the fixed code's types,
; with its record's boxes, classes and numbers: docs/F5_DESIGN.md 4.4). IY -> its record throughout
; (nothing called here spends IY).
x_ty_hits:
        ld a,(en_type)
        call tr_of
        push hl
        pop iy
        call th_cls             ; 1. his shots (obj_step3), while its classes (bits 0, 1, 3) let them:
        and 0Bh                 ; against each of its hit boxes for its frame
        jr z,th_p
        call th_hl
        ld b,(hl)
        inc hl
th1:
        push bc
        push hl
        call th_box
        call th_scan
        pop hl
        pop bc
        jr c,th_p               ; (dead: obj_step3 stops there; obj_step4 and 5 still run)
        inc hl
        inc hl
        inc hl
        inc hl
        djnz th1
th_p:                           ; 2. his punch (obj_step4): its classes 0, 1, 3, not while he aims up (r_aim
        bit TFB_NOPUNCH,(iy+TR_FLAGS)   ; 0): his fist against its hit boxes; not punching, within it
        jr nz,th_t              ; (en_close: his attack punches); punching in his states 0-1, once a
        call th_cls             ; punch: the sound by class, damage 4
        and 0Bh
        jr z,th_t
        ld a,(r_aim)
        or a
        jr z,th_t
        call fist_box
        call th_hl
        call th_any
        push af
        ld a,(r_f236)
        bit 1,a
        jr z,thp3
        ld a,(r_state)
        cp 2
        jr c,thp4
thp3:
        xor a
        ld (en_hitp),a
        pop af
        jr z,th_t
        ld a,1
        ld (en_close),a
        jr th_t
thp4:
        pop af
        jr z,th_t
        ld a,(en_hitp)
        or a
        jr nz,th_t              ; (this punch has hit it already)
        inc a
        ld (en_hitp),a
        ld a,3
        call en_sfx
        ld a,4
        call en_damage
th_t:                           ; 3. its touch (obj_step5): not while he draws his gun; its 24 ticks' pause
        ld a,(r_seq)            ; cleared while its touch class (bit 1) is off, not counted in his states 4
        and 3                   ; and 6 nor while it bounces; its touch boxes against his body: his loss,
        ret nz                  ; its own, his knock-back, its bounce away from him
        bit TFB_NOTOUCH,(iy+TR_FLAGS)
        ret nz
        call th_cls
        and 2
        jr nz,tht0
        ld (en_cool),a
        ret
tht0:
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
        jr z,tht1
        dec a
        ld (en_cool),a
        ret
tht1:
        call robo_body
        ld l,(iy+TR_TOUCH)
        ld h,(iy+TR_TOUCH+1)
        ld a,h
        or l
        jr nz,tht_l
        call th_hl
        jr tht_b
tht_l:
        call th_fr
tht_b:
        call th_any
        ret z
        ld a,24
        ld (en_cool),a
        ld a,(iy+TR_TLOSS)
        call robo_loss
        ld a,(iy+TR_OLOSS)
        or a
        call nz,en_damage
        ld a,(iy+TR_KNOCK)
        or a
        jr z,tht2
        ld (r_knock),a
        ld hl,(en_x)
        ld (r_kfrom),hl
tht2:
        ld e,(iy+TR_BOUNCE)
        ld d,(iy+TR_BOUNCE+1)
        ld a,d
        or e
        ret z
        ld hl,(en_x)            ; (right of him or on him: to the right, as en_hits')
        ld bc,(rx)
        or a
        sbc hl,bc
        ex de,hl
        jp p,tht3
        xor a
        sub l
        ld l,a
        sbc a,a
        sub h
        ld h,a
tht3:
        ld (en_bounce),hl
        ret

th_cls:                         ; A = its classes now: en_burst (TF_CLASS), else every one (0Bh)
        bit TFB_CLASS,(iy+TR_FLAGS)
        ld a,0Bh
        ret z
        ld a,(en_burst)
        ret
th_hl:                          ; HL -> its hit boxes for its frame
        ld l,(iy+TR_HITS)
        ld h,(iy+TR_HITS+1)
th_fr:                          ; HL -> a table of words by frame - 1: HL -> its frame's list
        ld a,(en_frame)
        dec a
        cp (iy+TR_NF)
        jr c,thf1
        ld a,(iy+TR_NF)
        dec a
thf1:
        add a,a
        ld e,a
        ld d,0
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ret
th_box:                         ; HL -> a box (dx, dy, half w, half h): bx_b, at its place (HL kept)
        push hl
        ld a,(en_face)
        rrca
        ld a,(hl)
        jr nc,thb1
        neg
thb1:
        ld e,a
        rla
        sbc a,a
        ld d,a
        ld bc,(en_x)
        ex de,hl
        add hl,bc
        ld (bx_b),hl
        ex de,hl
        inc hl
        ld a,(hl)
        ld e,a
        rla
        sbc a,a
        ld d,a
        ld bc,(en_y)
        ex de,hl
        add hl,bc
        ld (bx_b+2),hl
        ex de,hl
        inc hl
        ld a,(hl)
        ld (bx_b+4),a
        inc hl
        ld a,(hl)
        ld (bx_b+5),a
        pop hl
        ret
th_any:                         ; HL -> a box list: bx_a against each box: NZ on one (bx_b the last tried)
        ld b,(hl)
        inc hl
tha1:
        push bc
        call th_box
        push hl
        call box_hit
        pop hl
        pop bc
        ret nz
        inc hl
        inc hl
        inc hl
        inc hl
        djnz tha1
        xor a
        ret
th_scan:                        ; his shots against bx_b, in their order: each that meets it is spent (weapons
        ld ix,shots             ; 0 and 1, with the sound) or goes on through it (2 and 3: once a slot, sh_hit),
        ld b,NSHOTS             ; and damages it by its weapon ($4B70; armoured: weapon 3 alone); carry: it
ths1:                           ; died (no more)
        push bc
        ld a,(ix+0)
        cp 0FFh
        jr z,ths5
        cp 32                   ; (weapons 2 and 3: not twice through this slot)
        jr c,ths2
        call th_shbit
        and (hl)
        jr nz,ths5
ths2:
        call th_sboxes
        jr z,ths5
        call th_hit
        ld a,(en_dead)
        or a
        jr z,ths5
        pop bc
        scf
        ret
ths5:
        ld de,SHOT_LEN
        add ix,de
        pop bc
        djnz ths1
        or a
        ret
th_sboxes:                      ; IX -> a shot: NZ when one of its kind's boxes ($CB0E: shot_boxes by
        ld e,(ix+0)             ; shot_kind3) meets bx_b (shot_hit's test)
        ld d,0
        ld hl,shot_kind3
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
tsb1:
        push bc
        ld a,(hl)               ; dx
        ld e,a
        rla
        sbc a,a
        ld d,a
        ld c,(ix+2)
        ld b,(ix+3)
        ex de,hl
        add hl,bc
        ld (bx_a),hl
        ex de,hl
        inc hl
        ld a,(hl)               ; dy
        ld e,a
        rla
        sbc a,a
        ld d,a
        ld c,(ix+5)
        ld b,(ix+6)
        ex de,hl
        add hl,bc
        ld (bx_a+2),hl
        ex de,hl
        inc hl
        ld a,(hl)
        ld (bx_a+4),a
        inc hl
        ld a,(hl)
        ld (bx_a+5),a
        inc hl
        push hl
        call box_hit
        pop hl
        pop bc
        ret nz
        djnz tsb1
        xor a
        ret
th_hit:                         ; IX -> his shot on it: its weapon (the code's bits 4-5)
        ld a,(ix+0)
        rrca
        rrca
        rrca
        rrca
        and 3
        push af
        cp 2
        jr nc,tsh_go
        ld (ix+0),0FFh          ; weapons 0 and 1: the shot spent, one shot less on the screen, the sound
        ld hl,r_nshots          ; (x_en_snd's event 4: $1D for the armoured class)
        ld a,(hl)
        or a
        jr z,tsh1
        dec (hl)
tsh1:
        ld a,4
        call en_sfx
        jr tsh2
tsh_go:
        call th_shbit           ; weapons 2 and 3 go on: this slot's bit
        or (hl)
        ld (hl),a
tsh2:
        pop af
        bit TFB_ARMOUR,(iy+TR_FLAGS)
        jr z,tsh3
        cp 3
        ret c
tsh3:
        ld e,a
        ld d,0
        ld hl,th_wdmg
        add hl,de
        ld a,(hl)
        jp en_damage
th_wdmg:                        ; the damage by weapon ($4B70)
        db 1, 1, 4, 12
th_shbit:                       ; IX -> shot k: HL -> sh_hit + k, A = the working slot's bit (DE spent)
        push ix
        pop hl
        ld de,-shots
        add hl,de
        ld a,l
        rrca
        rrca
        rrca
        if SHOT_LEN-8
        error "msx/far6.asm th_shbit: a shot is not 8 bytes"
        endif
        ld e,a
        ld d,0
        ld hl,sh_hit
        add hl,de
        ld a,(cur_slot)
        ld e,a
        inc e
        ld a,080h
thsb1:
        rlca
        dec e
        jr nz,thsb1
        ret

; --- the types this bank plays, by map, and their records
        if LAB == 93
ty_maps:                        ; lab 93: the street thug $2B in every map, record 1
        dw ty_l93, ty_l93, ty_l93, ty_l93, ty_l93, ty_l93, ty_l93
ty_l93:
        db 02Bh, 1, 0
ty_rp:
        dw tr_2b
tr_2b:                          ; the fixed code's numbers for $2B (msx/enemies.asm en_move, en_hits, death_2b;
        db 0, 0                 ; msx/thrower.asm x_hop; msx/hud.asm pts_tab): the street, no class
        dw ai_2b, 0             ; its walk, no set-up
        dw tb_2b, 0             ; its boxes by frame, touching with them
        db 16                   ; frames
        db 3*DAMAGE_X, 1, 0     ; his loss 3, its own 1, no knock-back
        dw 0C00h                ; its bounce at 12.0
        dw td_2b                ; its death
        dw 00300h, 0F600h       ; its hop: 3.0 across, -10.0 up
        dw 00100h               ; 100 points
        dw 128, 128             ; the margins
        if $-tr_2b-TR_LEN
        error "msx/far6.asm: tr_2b is not TR_LEN bytes"
        endif
tb_2b:                          ; by frame: 5 crouched, 9 in the air, the others standing
        dw tbx_s, tbx_s, tbx_s, tbx_s, tbx_c, tbx_s, tbx_s, tbx_s
        dw tbx_a, tbx_s, tbx_s, tbx_s, tbx_s, tbx_s, tbx_s, tbx_s
tbx_s:
        db 1, 0,-30,8,30
tbx_c:
        db 1, 0,-17,8,17
tbx_a:
        db 1, 0,-24,8,24
td_2b:
        db 6,1, 7,5, 8,16, 0FFh,0FFh
        else
ty_maps:                        ; by map 1-7: its (type, record index + 1) pairs, 0 the end (F5a: none yet;
        dw ty_m0, ty_m0, ty_m0, ty_m0, ty_m0, ty_m0, ty_m0      ; map 2's come with F5)
ty_m0:
        db 0
ty_rp:                          ; the records by index (TR_*)
        endif
