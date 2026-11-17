; msx/van.asm (included by msx/far8.asm, run from FAR8_BANK at A000h; F5's b6, FAR8 since b6b): map 2's boss point and its
; boss, the van $0C (t02_map2 $95EE, van_spawn $9FDA, obj_0c $1D394; MAP2_TRUTH.md 1.6, 1.7 and 7;
; docs/F5_DESIGN.md 6.7, 6.8a, 7.6, 7.7). msx/ed209.asm (FAR) sends a map with a boss bank (st_bbank) here
; through the fixed code's bb_call: its tick (x_ed_tick, after the grenades, the motorcycle's picture and,
; before T, the crates' explosion) and its picture's job steps (x_ed_feed, ex_job).
;
; The boss point: the camera's x at st_cam_max (the arcade's 1280) is T. From then the camera never scrolls
; left (cam_blk bit 2 each tick: $FFB540 |= 4), the tune fades (MQ_FADE) and, once the play field's work is
; over, the set-up runs: the background of the van's band built from the tile cache into the display page
; the view does not show (FP: the V9958's ring half, page 1; the V9938's page not shown), then the van's
; pieces (tools/msxvan.py, the blob VAN27) loaded into FP and page 2's tile rows 4-5. The tile cache's RAM
; then holds the van (VN, as ED-209's EDO). T + 63: the boss tune ($38, the MSX's 2) and the van at (1616,
; 735); its first tick T + 64 (its age 1), its drive, gun, hits, fall, stop and door as the arcade's.
; Its picture (ED-209's pattern, ex_job): the old and new boxes' union's background (FP's copy) into the
; scratch, its pieces over it (LMMM TIMP; while it flashes TNOT then TOR: every pixel 15), the scratch onto
; the shown page in one HMMM. At 100 % (the user's "fidelity always").

VQ_T:      equ ED_PH+3          ; word: the ticks since T (T: 0)
VQ_SET:    equ ED_PH+5          ; the set-up: 0 the background's tiles, 1 the pieces' lines, 2 done
VQ_R:      equ ED_PH+7          ; the background's next map row and column
VQ_C:      equ ED_PH+8
VQ_PC:     equ ED_PH+9          ; the loader's piece (van_tab's row) and next line
VQ_PL:     equ ED_PH+10
VQ_RND:    equ ED_PH+17         ; word: the coin's generator (never 0)
VQ_PH:     equ ED_PH+20         ; 1: this punch of his has hit the window
; (kept: ED_PH+2 bm_on, +6 ed_job, +11-16 the explosion's requests, +19 ex_job, +24 on the motorcycle's)

VN:        equ tc_slot+64       ; the van (the tile cache's RAM, free from the set-up's end; tc_slot+43-52
vn_on:     equ VN               ;   are the clear's): 0 none, 1 driving, 2 fallen and rolling, 3 stopped
vn_xf:     equ VN+1             ; x: its fraction (1/256) and pixels (word)
vn_x:      equ VN+2
vn_v:      equ VN+4             ; word: +$40, 8.8 signed
vn_vx:     equ VN+6             ; word: this tick's speed, 8.8
vn_age:    equ VN+8             ; word: its ticks (1 at T + 64)
vn_gc:     equ VN+10            ; $FFB76C: the gun's countdown (signed)
vn_gd:     equ VN+11            ; $FFB76D: the gunman's frame (low nibble), his flash's (high)
vn_ge:     equ VN+12            ; $FFB76E: their timer (FFh: none)
vn_wh:     equ VN+13            ; +$38: the wheels' frame 1-2, +$3E their timer
vn_wt:     equ VN+14
vn_rock:   equ VN+15            ; word: its turning line, +$3C (x0 - 72)
vn_hp:     equ VN+17            ; its energy
vn_fl:     equ VN+18            ; the hit's flash: ticks left
vn_cool:   equ VN+19            ; ticks before its touch costs him again
vn_sm:     equ VN+20            ; the smoke's frame 1-4 (0: none), its timer
vn_smt:    equ VN+21
vn_door:   equ VN+22            ; the door's frame (0: none)
vn_st:     equ VN+23            ; word: the ticks since its stop (S: 0)
vn_np:     equ VN+25            ; $FFB76F: the passengers made
vn_d1:     equ VN+26            ; 1: D + 1 next (its last step of the drive, then the fall)
vd_x:      equ VN+27            ; the picture drawn: x (word, 0: none), wheels, gunman, his flash, the hit's
vd_wh:     equ VN+29            ; flash, smoke, door (tools/checkframe.py reads them)
VD_N:      equ 6
vj_x:      equ VN+35            ; the job's picture (the same layout)
vj_wh:     equ VN+37
vj_ux:     equ VN+43            ; the job: the union's page x (even), width (even), first page line, lines;
vj_uw:     equ VN+44            ; the piece being drawn and the pieces
vj_uy:     equ VN+45
vj_uh:     equ VN+46
vj_k:      equ VN+47
vj_n:      equ VN+48
vj_l:      equ VN+49            ; 24 x (van_tab's row, dx, dy, op)
VN_LEN:    equ 49+4*24
VC_R1:     equ 68               ; its children's first record (tools/spawnlist.py: the riders, then the eight
                                ; passengers)
VAN_X0:    equ 1616             ; van_spawn's place (its y: VAN_Y's page line VAN_PY on map 2's ring)
VAN_Y:     equ 735
VAN_PY:    equ VAN_Y&255
VAN_HP:    equ 12               ; its energy, Normal and Hard (energy_by_difficulty: Easy 6, Hardest 18)
VAN_STOP:  equ 1440             ; the camera's x + 160: its stop
VB_R0:     equ 23               ; the background's map rows and columns: the band y 637-740 (page lines
VB_R1:     equ 30               ; 125-228) and x 1352-1535 (page x 72-255) at the camera's last place
VB_C0:     equ 68
VB_X0:     equ 72               ; (the band's page x and lines: FP holds the same there)
VB_Y0:     equ 125
VB_Y1:     equ 229
VB_LINES:  equ 32               ; the pieces' lines loaded a tick (544 lines, 13.7 KB: 17 ticks)
VN_WT:     equ VN_PS+2          ; (b6b) the ticks the passengers have waited for an enemy of the arena in the
VN_WAIT:   equ 200              ;   street slot, in the view; at VN_WAIT it goes (the map's end never waits on it)
        if VN_LEN+64 > 512
        error "msx/van.asm: the van's state past tc_slot's 512 bytes"
        endif

; --- the tick (bb_call from msx/ed209.asm x_ed_tick)
x_vb_tick:
        ld a,(ED_PH)
        or a
        jr nz,vt_on
        ld hl,(cam_x)           ; (phase 0) the boss point: the camera at its last x
        ld de,(st_cam_max)
        or a
        sbc hl,de
        ret c
        ld a,1
        ld (ED_PH),a
        ld a,MQ_FADE
        ld (mus_q),a
        ld hl,0
        ld (VQ_T),hl
        xor a
        ld (VQ_SET),a
        ld (VQ_PH),a
        ld a,VB_R0
        ld (VQ_R),a
        ld a,VB_C0
        ld (VQ_C),a
        ld hl,(st_cam_max)      ; (the V9958's ring left of the view given up, as ED-209's)
        srl h
        rr l
        srl h
        rr l
        srl h
        rr l
        srl h
        rr l
        dec l
        ld a,l
        ld (col_lo),a
        ld a,(vbl_count)
        or 1
        ld (VQ_RND),a
        ld (VQ_RND+1),a
        jr vt_lock
vt_on:
        cp 3
        jr nz,vt_lock
        ld hl,cam_blk           ; (the clear: no scroll to the left still, t02_map2's every tick; the van's
        set 2,(hl)              ; smoke and picture go on)
        call van_life
        jp clear_far2
vt_lock:
        ld hl,cam_blk           ; no scroll to the left
        set 2,(hl)
        ld hl,(VQ_T)
        inc hl
        ld (VQ_T),hl
        ld a,(VQ_SET)
        cp 2
        jr z,vt_set
        call vq_load            ; (the pieces' lines, once the background is built)
        ld hl,(VQ_T)            ; (the van waits for its set-up: none before it is in VRAM)
        ld de,63
        or a
        sbc hl,de
        ret c
        ld hl,62
        ld (VQ_T),hl
        ret
vt_set:
        ld hl,(VQ_T)
        ld de,63
        or a
        sbc hl,de
        jr c,vt_wait
        jr nz,van_life
        ld a,2                  ; T + 63: the boss tune and the van with its riders
        ld (ED_PH),a
        ld (mus_q),a
        call vn_init
        ret
vt_wait:
        ret

vn_init:                        ; van_spawn: the van at (1616, 735), energy 12, its riders queued
        ld hl,VN
        ld b,49
vi1:
        ld (hl),0
        inc hl
        djnz vi1
        ld a,1
        ld (vn_on),a
        ld hl,VAN_X0
        ld (vn_x),hl
        ld a,VAN_HP
        ld (vn_hp),a
        ld a,1
        ld (vn_gd),a
        ld a,0FFh
        ld (vn_ge),a
        xor a
        ld (VN_PS),a
        ld (VN_PS+1),a
        ld (VN_WT),a
        ld (VN_WO),a
        ld (sp_q),a             ; (b6b, the crew's rule) the arena's enemies still waiting for a sprite slot
        ld (sp_q+SPQ_LEN),a     ; never come (none may start a mover: its home's hold writes the tile cache's
        ld bc,1*256+VC_R1       ; RAM, the van's); its two riders (van_spawn) wait for the slot up high, the
        call vn_queue           ; first then the second (one rider on the roof at a time; the street slot is
        ld bc,1*256+VC_R1+1     ; the passengers': a rider there would hold it for good, the map's end with
        jp vn_queue             ; it), placed from the van when they come

vn_queue:                       ; C = a child's record, B = its sprite slot: into the slot's queue (sq_push,
        push bc                 ; the camera of the moment)
        ld c,b
        call spq_of
        pop bc
        ld b,c
        jp sq_push

; --- its life, a tick: the drive ($1D450), the gun, the wheels, its hits, its fall, its stop and door, its
; voice, then its picture's job when it differs from the one drawn
van_life:
        ld a,(vn_on)
        or a
        ret z
        ld c,1                  ; (b6b, the crew's rule) each sprite slot the crew waits for: the slot up high,
        call vn_evict           ; then the street slot, where the passengers (the map's end) wait VN_WT ticks
        ld c,0                  ; at most for an enemy of the arena that stays in the view (the arcade's own:
        call vn_evict           ; a street thug that bounced off him on Hard stands for good, vx 0; obj_run_c
        ld hl,VN_WT             ; $59CA clears +$A at the bounce's end)
        jr z,vl_w0
        inc (hl)
        ld a,(hl)
        cp VN_WAIT
        jr c,vl_w1
        xor a
        ld (sl_blk),a           ; (its en_on 0)
vl_w0:
        ld (hl),0
vl_w1:
        ld hl,vn_fl             ; (the hit's flash: the damage's tick and the next)
        ld a,(hl)
        or a
        jr z,vl_a
        dec (hl)
vl_a:
        ld hl,(vn_age)
        inc hl
        ld (vn_age),hl
        ld a,h
        or a
        jr nz,vl_go
        ld a,l
        dec a
        jr nz,vl_v
        ld (vn_wt),a            ; ($1D3EC at its first tick: wheels 1, +$3C = x - 72, +$40 = -12.0,
        inc a                   ; the gun's countdown 96; the ENEMY bar)
        ld (vn_wh),a
        ld (b_on),a
        ld (b_step),a           ; (hud_enemy_init: 12 >> 3)
        ld a,VAN_HP
        ld (b_hp),a
        ld hl,(vn_x)
        ld de,-72
        add hl,de
        ld (vn_rock),hl
        ld hl,-12*256
        ld (vn_v),hl
        ld a,96
        ld (vn_gc),a
vl_v:
        ld a,l                  ; its voice $4D at its ages 48, 112 and 240 (vehicle_voice $3494)
        cp 48
        jr z,vl_vo
        cp 112
        jr z,vl_vo
        cp 240
        jr nz,vl_go
vl_vo:
        ld a,04Dh
        call sfx
vl_go:
        ld a,(vn_on)
        dec a
        jp nz,vl_down
        call vl_drive
        ld a,(vn_d1)            ; (D + 1: its last step of the drive, then the fall: the gunman gone, the
        or a                    ; smoke on)
        jr z,vl_hits
        ld a,2
        ld (vn_on),a
        xor a
        ld (vn_gd),a
        dec a
        ld (vn_ge),a
        ld a,1
        ld (vn_sm),a
        ld a,2
        ld (vn_smt),a
        jp vn_want
vl_hits:
        call vn_hits
        jp vn_want
vl_drive:
        ld a,(vn_gc)            ; a sign flip on a coin at the countdown's 80, 64, 16 and 0
        and 02Fh
        jr nz,vd1
        call vn_coin
        jr nz,vd1
        ld hl,(vn_v)
        call vn_neg
        ld (vn_v),hl
vd1:
        ld hl,(vn_x)            ; at its turning line: -10.0
        ld de,(vn_rock)
        or a
        sbc hl,de
        jr c,vd2
        ld hl,-10*256
        ld (vn_v),hl
vd2:
        ld hl,(vn_v)            ; + 0.1875; its speed: +-2.0 by its sign while the integer part (floor) is
        ld de,030h              ; 2 or more either way, else +$40
        add hl,de
        ld (vn_v),hl
        ld a,h
        add a,2
        cp 1
        jr c,vd_clamp
        cp 4
        jr c,vd3b
vd_clamp:
        bit 7,h
        ld hl,0200h
        jr z,vd3b
        ld hl,0FE00h
vd3b:
        ld (vn_vx),hl
        ld a,(vn_ge)            ; the gunman's timer: his flash off at 5, his frame 1 again at its end
        inc a
        jr z,vd4
        dec a
        cp 5
        jr nz,vd3c
        ld hl,vn_gd
        ld a,(hl)
        and 0Fh
        ld (hl),a
        ld a,5
vd3c:
        dec a
        ld (vn_ge),a
        inc a
        jr nz,vd4
        ld hl,vn_gd
        ld a,(hl)
        and 0F0h
        or 1
        ld (hl),a
vd4:
        ld hl,vn_gc             ; the gun: its countdown's borrow fires a shell (type 5, direction 7, from
        dec (hl)                ; x - 80, y - 48; proj_spawn: sound $28), every 81 ticks
        jp p,vd5
        ld (hl),80
        ld a,012h
        ld (vn_gd),a
        ld a,8
        ld (vn_ge),a
        ld hl,(vn_x)
        ld de,-80
        add hl,de
        ld de,VAN_Y-48
        ld a,7
        ld c,5
        call eb_fire
vd5:
        ld hl,vn_wt             ; the wheels: a frame every 3 ticks
        dec (hl)
        jp p,vn_move
        ld (hl),2
        ld hl,vn_wh
        ld a,(hl)
        xor 3
        ld (hl),a
vn_move:                        ; obj_after: x += vx (16.8); its riders on the roof by as much (they never come
        ld hl,(vn_x)            ; down by themselves: obj_0c_riders $1D6F0 gives them its speeds every tick)
        push hl
        call vn_mv
        pop de
        ld hl,(vn_x)
        or a
        sbc hl,de
        ret z
        ex de,hl                ; DE = the pixels moved
        ld b,2
        ld ix,sl_blk
vmr1:
        ld a,(ix+0)             ; (a live rider: $01 variant 5)
        or a
        jr z,vmr2
        ld a,(ix+en_type-en_on)
        dec a
        jr nz,vmr2
        ld a,(ix+en_var-en_on)
        cp 5
        jr nz,vmr2
        ld a,(ix+en_dead-en_on)
        or a
        jr nz,vmr2
        ld l,(ix+en_x-en_on)
        ld h,(ix+en_x+1-en_on)
        add hl,de
        ld (ix+en_x-en_on),l
        ld (ix+en_x+1-en_on),h
vmr2:
        push de
        ld de,SL_LEN
        add ix,de
        pop de
        djnz vmr1
        ret
vn_mv:
        ld hl,(vn_vx)
        ld a,h
        ld e,a
        rla
        sbc a,a
        ld d,a                  ; DE = the pixels, sign-extended
        ld a,(vn_xf)
        add a,l
        ld (vn_xf),a            ; (the fraction's carry into the pixels)
        ld hl,(vn_x)
        adc hl,de
        ld (vn_x),hl
        ret

vl_down:                        ; (vn_on 2-3) fallen: rolling left at 1.0, the wheels turning, till its x is
        dec a                   ; under 1440 (S: it stops, $19 and $1A, the door), then still; its smoke for
        jr nz,vdn_s             ; good, the door open 8 ticks after S
        ld hl,-0100h
        ld (vn_vx),hl
        call vn_wheels
        call vn_smoke
        call vn_move
        ld hl,(vn_x)
        ld de,VAN_STOP
        or a
        sbc hl,de
        jp nc,vn_want
vdn_stop:
        ld a,3
        ld (vn_on),a
        ld a,1
        ld (vn_door),a
        ld a,019h
        call sfx
        ld a,01Ah
        call sfx
        ld hl,0
        ld (vn_st),hl
        ld (vn_vx),hl
        jp vn_want
vdn_s:
        ld hl,(vn_st)
        inc hl
        ld (vn_st),hl
        ld a,l
        cp 8
        jr nz,vdn_p
        ld a,h
        or a
        jr nz,vdn_p
        ld a,2
        ld (vn_door),a
vdn_p:
        call vn_unload
vdn_t:
        call vn_smoke
        jp vn_want

vn_unload:                      ; obj_0c_unload: a passenger every 33 ticks from S + 40 (van_unload_one's table,
        ld a,(vn_np)            ; records VC_R1 + 2 on; $FFB76F counts them); then the end ($95EE): the eighth
        cp 8                    ; made and none left in a queue or a sprite slot
        jr nc,vu_end
        ld hl,(vn_st)
        ld de,-40
        add hl,de
        ret nc
        ld e,a                  ; (S + 40 + 33 n)
        ld d,0
        ld b,33
        ld c,0
vun1:
        ld a,e
        or a
        jr z,vun2
        ld a,c
        add a,b
        ld c,a
        dec e
        jr vun1
vun2:
        ld a,h
        or a
        ret nz
        ld a,l
        cp c
        ret nz
        ld a,(vn_np)
        inc a
        ld (vn_np),a
        add a,VC_R1+1
        ld c,a                  ; C = its record, B = the street slot (every passenger, $01 v4's too: the
        ld b,0                  ; slot up high is the riders')
        jp vn_queue
vu_end:
        ld a,(ED_PH)            ; (once)
        cp 3
        ret z
        ld hl,VN_PS             ; a passenger's slot freed: unmarked
        ld de,sl_blk
        call vue_s
        ld hl,VN_PS+1
        ld de,sl_blk+SL_LEN
        call vue_s
        ld a,(VN_PS)            ; (FFh a passenger, 1 a rider: msx/enemies.asm vb_spawn)
        inc a
        ret z
        ld a,(VN_PS+1)
        inc a
        ret z
        ld c,0                  ; none waiting in the street's queue or the one up high
        call vue_q
        ret nz
        ld c,1
        call vue_q
        ret nz
        ld hl,eb_tab            ; (b6b, EN-02: proj_clear $2940, objs_end_clear $5EFE) every enemy projectile
        ld de,EB_LEN            ; and grenade goes (D's and the grenades' pictures follow their bullets)
        ld b,EB_N
vue_e1:
        ld (hl),0
        add hl,de
        djnz vue_e1
        ld a,3                  ; the clear (stage_clear_go $99E6; msx/far3.asm x_map_end's): the clock
        ld (ED_PH),a            ; stopped, the music, the jingle's sequence (msx/far2.asm x_ed_clr)
        ld a,MQ_STOP
        ld (mus_q),a
        ld a,1
        call sfx
        xor a
        ld (t_run),a
        ld (clr_ev),a
        ld h,a
        ld l,a
        ld (clr_vt),hl
        ld a,(vbl_count)
        ld (clr_vl),a
        ld a,0FFh
        ld (h_e),a
        ret
vue_s:                          ; HL -> a slot's mark, DE -> its block: the mark cleared when the slot is free
        ld a,(de)
        or a
        ret nz
        ld (hl),a
        ret
vue_q:                          ; C = a slot: NZ when its queue holds a passenger (records VC_R1 + 2 on)
        call spq_of
        ld b,(hl)               ; (its count, head, records)
        inc hl
        ld a,(hl)
        inc hl
        ld e,a
vuq1:
        ld a,b
        or a
        ret z
        push hl
        ld a,e
        and SP_WAIT-1
        ld c,a
        ld a,l
        add a,c
        ld l,a
        jr nc,vuq2
        inc h
vuq2:
        ld a,(hl)
        pop hl
        sub VC_R1+2
        cp 8
        jr c,vuq_yes
        inc e
        dec b
        jr vuq1
vuq_yes:
        or 1
        ret

x_vb_run:                       ; (b6b; msx/enemies.asm en_step, the street slot's passenger while VN_WO) obj_run_b
        ld hl,VN_WO             ; $49B0 (MAP2_TRUTH.md 7.7, VN-21): its ticks 1-16 right at 2 px a tick on y 711,
        ld a,26                 ; frames 1, 2, 3 five ticks each and 4 at the 16th, behind the van's body (list
        sub (hl)                ; 2: it shows only past the body's edge, x + 80; hidden here, its few pixels past
        dec (hl)                ; the edge in its last ticks not drawn); 17-24 it falls (list 5, over the van: y
        cp 17                   ; 711, 712, 714, 717, 721, 726, 732, 735); not a target, no touch (+$27 0, 4); at
        jr nc,vr_fall           ; 25 it has landed: its type's own tick from its start (x 1511, y 735) next tick
        ld c,a
        ld hl,(en_x)
        inc hl
        inc hl
        ld (en_x),hl
        xor a
        ld (en_face),a
        inc a
        ld (en_hid),a
        ld a,c
        dec a
        ld b,0
vr1:
        inc b
        sub 5
        jr nc,vr1
        ld a,b
        ld (en_frame),a
        ret
vr_fall:
        cp 25
        ret nc
        sub 17
        cp 7
        jr c,vr2
        ld a,3
vr2:
        ld e,a
        ld d,0
        ld hl,(en_y)
        add hl,de
        ld (en_y),hl
        ret

vn_evict:                       ; (b6b) C = a sprite slot: while one of the crew waits for it, an enemy of the
        call spq_of             ; arena holding it gives it up when it is wholly out of the locked view (its
        ld a,(hl)               ; sprite's 16 px each side of its x): the arcade keeps it off the screen
        or a                    ; (obj_after removes it 128 px out), but no slot can wait for an enemy no
        ret z                   ; shot can reach (b6's deadlock: a street thug 23 px left of the view). NZ:
        ld hl,VN_PS             ; one of the arena holds it in the view while the crew waits; else Z
        ld b,0
        add hl,bc
        ld a,(hl)
        or a
        jr nz,vev_z             ; (the crew's own: a rider, a passenger)
        ld hl,sl_blk
        dec c
        jr nz,vev1
        ld hl,sl_blk+SL_LEN
vev1:
        ld a,(hl)               ; (en_on)
        or a
        ret z
        push hl
        ld de,SL_X
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        ex de,hl                ; HL = its x
        ld de,(cam_x)
        or a
        sbc hl,de               ; its x - the camera (the view: 256-511; unsigned: left of the camera is big)
        ld de,256-16
        sbc hl,de
        pop de
        jr c,vev_out            ; x + 16 left of the view's first pixel
        ld bc,256+32
        sbc hl,bc
        ret c                   ; (x - 16 within the view)
vev_out:
        xor a
        ld (de),a               ; (en_on 0: gone, as obj_after's removal)
        ret
vev_z:
        xor a
        ret

vn_wheels:
        ld hl,vn_wt
        dec (hl)
        ret p
        ld (hl),2
        ld hl,vn_wh
        ld a,(hl)
        xor 3
        ld (hl),a
        ret
vn_smoke:                       ; its frames 1-4, one every 3 ticks
        ld hl,vn_smt
        dec (hl)
        ret p
        ld (hl),2
        ld hl,vn_sm
        ld a,(hl)
        inc a
        cp 5
        jr c,vsm1
        ld a,1
vsm1:
        ld (hl),a
        ret

vn_neg:                         ; HL = -HL
        xor a
        sub l
        ld l,a
        sbc a,a
        sub h
        ld h,a
        ret

vn_coin:                        ; Z: the coin's even side (the arcade's $FF8008 bit 0: its frame waits'
        ld hl,(VQ_RND)          ; idle turns; here a 16-bit LFSR, x^16 + x^14 + x^13 + x^11)
        ld a,h
        rrca
        rrca
        xor h
        rrca
        xor h
        rrca
        rrca
        xor h
        rrca
        and 1
        add hl,hl
        or l
        ld l,a
        ld (VQ_RND),hl
        and 1
        ret

; --- its hits (obj_step3-5; MAP2_TRUTH 7.4), alive only: his shots at the cab window (-52, -64, 4, 16),
; his punch there, its touch (0, -42, 80, 42); its flash, the ENEMY bar, 1,000 points at D
vn_hits:
        ld a,(vn_on)
        dec a
        ret nz
        ld a,(vn_d1)
        or a
        ret nz
        ld hl,-52
        ld de,-64
        ld bc,4*256+16
        call vn_box
        ld a,(cur_slot)         ; (weapon 2's once-through mark: the van's own bit 7, slot "7")
        push af
        ld a,7
        ld (cur_slot),a
        call shot_hit
        pop bc
        push af
        ld a,b
        ld (cur_slot),a
        pop af
        jr z,vh_punch
        cp 4
        jr z,vh_w2
        ld a,01Dh               ; (weapons 0 and 1: $1D, a loss of 1)
        call sfx
        ld a,1
vh_w2:
        call vn_damage
        ld a,(vn_hp)
        or a
        ret z
vh_punch:
        ld a,(r_f236)           ; his punch (obj_step4): $0B, a loss of 4, once a punch
        bit 1,a
        jr z,vhp_no
        ld a,(r_state)
        cp 2
        jr nc,vhp_no
        ld a,(r_aim)
        or a
        jr z,vhp_no
        call fist_box
        ld hl,-52
        ld de,-64
        ld bc,4*256+16
        call vn_box
        call box_hit
        jr z,vh_touch
        ld a,(VQ_PH)
        or a
        jr nz,vh_touch
        inc a
        ld (VQ_PH),a
        ld a,00Bh
        call sfx
        ld a,4
        call vn_damage
        ld a,(vn_hp)
        or a
        ret z
        jr vh_touch
vhp_no:
        xor a
        ld (VQ_PH),a
vh_touch:                       ; its touch: not in his gun's draw, his state 4 or 6; 24 ticks between
        ld a,(r_seq)            ; touches, counted out of his state 4 (obj_step5; ED-209's ed_touch)
        and 3
        ret nz
        ld a,(r_state)
        cp 4
        ret z
        cp 6
        ret z
        ld a,(vn_cool)
        or a
        jr z,vht1
        dec a
        ld (vn_cool),a
        ret
vht1:
        call robo_body
        ld hl,0
        ld de,-42
        ld bc,80*256+42
        call vn_box
        call box_hit
        ret z
        ld a,24
        ld (vn_cool),a
        ld a,DAMAGE_X           ; (his loss 1)
        call robo_loss
        ld hl,(vn_x)
        ld (r_kfrom),hl
        ld a,48
        ld (r_knock),a
        ld a,1
vn_damage:                      ; A = the loss: its energy less it, its flash 2 ticks (the bar reads b_hp);
        ld c,a                  ; at 0: 1,000 points, D (no explosion, no sound)
        ld a,(vn_hp)
        or a
        ret z
        sub c
        jr nc,vdm1
        xor a
vdm1:
        ld (vn_hp),a
        ld (b_hp),a
        ld a,2
        ld (vn_fl),a
        ld a,(vn_hp)
        or a
        ret nz
        ld a,1
        ld (vn_d1),a
        ld de,01000h
        jp score_de

vn_box:                         ; HL = dx, DE = dy, B = half w, C = half h: bx_b at the van's x, y
        push bc
        ld bc,(vn_x)
        add hl,bc
        ld (bx_b),hl
        ld hl,VAN_Y
        add hl,de
        ld (bx_b+2),hl
        pop bc
        ld a,b
        ld (bx_b+4),a
        ld a,c
        ld (bx_b+5),a
        ret

; --- its picture: the one wanted now (x, wheels, gunman, his flash, the hit's flash, smoke, door) against
; the one drawn; a job when they differ and none runs
vn_want:
        ld a,(ex_job)
        or a
        ret nz
        ld hl,vj_x
        ld de,(vn_x)
        ld (hl),e
        inc hl
        ld (hl),d
        inc hl
        ld a,(vn_wh)
        ld (hl),a
        inc hl
        ld a,(vn_gd)
        ld c,a
        and 0Fh
        ld (hl),a
        inc hl
        ld a,c
        rrca
        rrca
        rrca
        rrca
        and 0Fh
        ld (hl),a
        inc hl
        ld a,(vn_fl)
        or a
        jr z,vwj1
        ld a,1
vwj1:
        ld (hl),a
        inc hl
        ld a,(vn_sm)
        ld (hl),a
        inc hl
        ld a,(vn_door)
        ld (hl),a
        ld hl,vd_x
        ld de,vj_x
        ld b,2+VD_N
vwj2:
        ld a,(de)
        cp (hl)
        jr nz,vwj_go
        inc hl
        inc de
        djnz vwj2
        ret
vwj_go:
        call vj_union           ; the union of the box drawn and the new one, in the view
        ld a,(vj_uw)
        or a
        jr z,vwj_none
        call vj_list
        ld a,1
        ld (ex_job),a
        ret
vwj_none:                        ; (wholly out of view: nothing to draw)
        ld hl,vj_x
        ld de,vd_x
        ld bc,2+VD_N
        ldir
        ret

vj_box:                         ; HL = a picture's x (0: none): B = its box's page x left, C = past its
        ld a,h                  ; right, clipped to the view (B = C: none). The box: x - 87 to x + 81
        or l                    ; (+ 97 with the door)
        jr z,vjb_none
        ld de,-1280-87
        add hl,de               ; (the page x of x - 87; the camera at 1280: page x = world x - 1280)
        push hl
        ld de,81+87
        add hl,de
        ex de,hl                ; DE = the right
        pop hl
        ld a,(vj_x+2+VD_N-1)    ; (the door: +16)
        or a
        jr z,vjb1
        push hl
        ld hl,16
        add hl,de
        ex de,hl
        pop hl
vjb1:
        ld a,h                  ; clip HL to [0, 256), DE to [0, 256]
        or a
        jr z,vjb2
        jp p,vjb_none
        ld hl,0
vjb2:
        ld a,d
        or a
        jr z,vjb3
        jp m,vjb_none
        ld de,256
vjb3:
        ld a,e
        sub l
        jr z,vjb_none
        ld b,l
        ld a,d
        or a
        ld c,e
        ret z
        ld c,0                  ; (C = 0: past 255)
        ret
vjb_none:
        ld bc,0
        ret

vj_union:                       ; vj_ux, vj_uw: [min left, max right) of the box drawn and the new, even;
        ld hl,(vd_x)            ; vj_uy, vj_uh: the band's lines (from y - 98 with smoke, else y - 82)
        call vj_box
        push bc
        ld hl,(vj_x)
        call vj_box
        pop de                  ; D, E: the old box's left and right; B, C: the new one's
        ld a,d
        cp e
        jr nz,vu1
        ld d,b                  ; (none drawn: the new one's)
        ld e,c
vu1:
        ld a,b
        cp c
        jr nz,vu2
        ld b,d                  ; (the new one out of view: the old one's)
        ld c,e
vu2:
        ld a,b
        cp c
        jr nz,vu2a
        xor a                   ; (neither in view)
        ld (vj_uw),a
        ret
vu2a:
        ld a,b                  ; left = min (B, D)
        cp d
        jr c,vu3
        ld a,d
vu3:
        and 0FEh
        ld (vj_ux),a
        ld l,a
        ld a,c                  ; right = max (C, E), 0 = 256
        dec a
        ld h,a
        ld a,e
        dec a
        cp h
        jr c,vu4
        ld h,a
vu4:
        ld a,h                  ; (the last pixel; the width even, to 256 at most)
        inc a
        jr z,vu5
        inc a
        and 0FEh
vu5:
        sub l
        ld (vj_uw),a
        ld a,VAN_PY-82
        ld c,88
        ld hl,vd_x+2+4
        ld b,(hl)
        ld a,(vj_x+2+4)
        or b
        ld a,VAN_PY-82
        jr z,vu6
        ld a,VAN_PY-98
        ld c,104
vu6:
        ld (vj_uy),a
        ld a,c
        ld (vj_uh),a
        ret

vj_list:                        ; the pieces of the job's picture, bottom to top: (row, dx, dy, op)
        ld ix,vj_l
        ld b,0
        ld a,(vj_x+2+5)         ; the door (list 1, under the body)
        or a
        jr z,vl1
        add a,VP_DOOR-1
        ld c,a
        call vl_put0
vl1:
        ld c,VP_BODY            ; the body's three pieces
        call vl_put0
        ld c,VP_BODY+1
        call vl_put0
        ld c,VP_BODY+2
        call vl_put0
        ld a,(vj_wh)            ; the wheels (each wheel's own piece)
        dec a
        add a,a
        add a,VP_WHEELL
        ld c,a
        call vl_put0
        inc c
        call vl_put0
        ld a,(vj_x+2+4)         ; the smoke: its cloud three times
        or a
        jr z,vl2
        add a,VP_SMOKE-1
        ld c,a
        ld de,0
        call vl_put
        ld de,52*256+20
        call vl_put
        ld de,68*256+(-36&255)
        call vl_put
vl2:
        ld a,(vj_x+2+1)         ; the gunman and his flash
        or a
        jr z,vl3
        add a,VP_GUNMAN-1
        ld c,a
        call vl_put0
vl3:
        ld a,(vj_x+2+2)
        or a
        jr z,vl4
        ld c,VP_FLASH
        call vl_put0
vl4:
        ld a,b
        ld (vj_n),a
        xor a
        ld (vj_k),a
        ret
vl_put0:
        ld de,0
vl_put:                         ; C = a row, D = dx, E = dy: one entry (TIMP), or two (TNOT, TOR) while it
        ld a,(vj_x+2+3)         ; flashes
        or a
        ld a,098h
        jr z,vp1
        ld (ix+0),c
        ld (ix+1),d
        ld (ix+2),e
        ld (ix+3),09Ch
        inc ix
        inc ix
        inc ix
        inc ix
        inc b
        ld a,09Ah
vp1:
        ld (ix+0),c
        ld (ix+1),d
        ld (ix+2),e
        ld (ix+3),a
        inc ix
        inc ix
        inc ix
        inc ix
        inc b
        ret

; --- its job's steps (bb_call from msx/ed209.asm x_ed_feed, A = ex_job; the VDP idle): 1 the union's
; background from FP into the scratch; 2 the pieces, one a call; 3 the scratch onto the shown page; 4 its
; end. 20 on: the set-up's background, a tile a call.
; (b6d) The pump's rule (msx/isr.asm pump): a step issues VDP commands only and keeps IX. Its callers hold IX
; across it (robo_rows his record's entries, eb_update the bullet) and may be writing a VRAM stream (ru_pat his
; patterns, enu2 an enemy's, the HUD's cells). b6's steps broke both: vf2 left IX on vj_l (his rows read from
; the van's list: RoboCop vanished into garbage while the van drove), and the set-up's tile step can load a
; tile by the CPU (tc_get), moving the VRAM address of the stream under way (his patterns or an enemy's
; written into the tile cache). So IX is kept, and the set-up's steps run from feed_step only.
x_vb_feed:
        cp 20
        jr c,xvf1
        ld hl,2                 ; (bb_call's caller's return on the stack: the pump's, pmp_fed, or feed_step's)
        add hl,sp
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld hl,pmp_fed
        or a
        sbc hl,de
        ret z                   ; (from the pump: not now)
xvf1:
        push ix
        call xvf0
        pop ix
        ret
xvf0:
        cp 20
        jp nc,vq_tile
        dec a
        jr z,vf1
        dec a
        jr z,vf2
        dec a
        jp z,vf3
        ld hl,vj_x              ; (4) the picture drawn is the job's
        ld de,vd_x
        ld bc,2+VD_N
        ldir
        xor a
        ld (ex_job),a
        ret
vf1:                            ; HMMM FP (ux, uy) -> FP scratch (0, 0)
        ld a,2
        ld (ex_job),a
        call vn_fp
        ld (cmd_p+3),a
        ld (cmd_p+7),a
        ld a,(vj_ux)
        ld (cmd_p),a
        xor a
        ld (cmd_p+1),a
        ld (cmd_p+4),a
        ld (cmd_p+5),a
        ld (cmd_p+6),a
        ld a,(vj_uy)
        ld (cmd_p+2),a
        jp vn_hmmm
vf2:                            ; a piece: LMMM from its place into the scratch, clipped to the union
        ld a,(vj_k)
        ld hl,vj_n
        cp (hl)
        jr nz,vf2a
        ld a,3                  ; (none left: the copy next)
        ld (ex_job),a
        jp vf3
vf2a:
        inc a
        ld (vj_k),a
        dec a
        add a,a
        add a,a
        ld e,a
        ld d,0
        ld ix,vj_l
        add ix,de
        ld a,(ix+0)             ; van_tab's row: 9 bytes (ofs, x, line, w, h, dx, dy)
        ld l,a
        ld h,0
        ld e,l
        ld d,h
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,de
        ld de,van_tab+2
        add hl,de
        ld a,(hl)               ; SX
        ld (cmd_p),a
        xor a
        ld (cmd_p+1),a
        inc hl
        ld e,(hl)               ; SY (1024 + n: FP's line n)
        inc hl
        ld d,(hl)
        inc hl
        ld a,d
        cp 4
        jr c,vf2b
        call vn_fp
        ld d,a
vf2b:
        ld (cmd_p+2),de
        ld a,(hl)               ; NX
        ld (cmd_p+8),a
        inc hl
        ld a,(hl)               ; NY
        ld (cmd_p+10),a
        inc hl
        ld a,(hl)               ; its page x: the job's x - 1280 + dx (+ the entry's dx)
        add a,(ix+1)
        ld e,a
        rla
        sbc a,a
        ld d,a
        inc hl
        ld a,(hl)               ; its page line: VAN_PY + dy (+ the entry's dy) less the union's first
        add a,(ix+2)
        add a,VAN_PY
        ld c,a
        ld a,(vj_uy)
        ld b,a
        ld a,c
        sub b
        ld (cmd_p+6),a          ; DY in the scratch
        ld hl,(vj_x)
        add hl,de
        ld de,-1280
        add hl,de               ; HL = its page x
        ld a,(vj_ux)
        ld e,a
        ld d,0
        or a
        sbc hl,de               ; HL = its x in the scratch (>= 0: the union holds the box)
        jp m,vf2_cutl
vf2c:
        ld a,h                  ; (wholly past the union's right: none)
        or a
        jr nz,vf2_none
        ld a,(vj_uw)
        ld b,a
        ld a,l
        cp b
        jr nc,vf2_none
        ld (cmd_p+4),a
        ld a,(cmd_p+8)          ; past the union's right: cut
        add a,l
        jr c,vf2d
        cp b
        jr c,vf2e
        jr z,vf2e
vf2d:
        ld a,b
        sub l
        ld (cmd_p+8),a
vf2e:
        xor a
        ld (cmd_p+5),a
        ld (cmd_p+9),a
        ld (cmd_p+11),a
        ld (cmd_p+12),a
        ld (cmd_p+13),a
        call vn_fp
        ld (cmd_p+7),a
        ld a,(ix+3)
        ld (cmd_p+14),a
        ld hl,cmd_p
        jp vdp_cmd_go
vf2_cutl:                       ; (left of the union: never, its box within it)
vf2_none:
        jp vf2
vf3:                            ; HMMM FP scratch -> the shown page (ux, uy)
        ld a,4
        ld (ex_job),a
        call vn_fp
        ld (cmd_p+3),a
        call vn_shown
        ld (cmd_p+7),a
        xor a
        ld (cmd_p),a
        ld (cmd_p+1),a
        ld (cmd_p+2),a
        ld (cmd_p+5),a
        ld a,(vj_ux)
        ld (cmd_p+4),a
        ld a,(vj_uy)
        ld (cmd_p+6),a
vn_hmmm:                        ; (cmd_p's SX, SY, DX, DY set) HMMM the union's width and lines
        ld a,(vj_uw)
        ld (cmd_p+8),a
        xor a
        ld (cmd_p+9),a
        ld (cmd_p+11),a
        ld (cmd_p+12),a
        ld (cmd_p+13),a
        ld a,(vj_uh)
        ld (cmd_p+10),a
        ld a,0D0h
        ld (cmd_p+14),a
        ld hl,cmd_p
        jp vdp_cmd_go

vn_fp:                          ; A = FP's page (its lines' high byte): the V9958's 1, the V9938's not shown
        ld a,(is9958)
        or a
        ld a,1
        ret nz
        ld a,(d_page)
        xor 1
        ret
vn_shown:                       ; A = the shown page: the V9958's 0 (the view at ring x 0-255), the V9938's
        ld a,(is9958)
        or a
        ret z
        ld a,(d_page)
        ret

; --- the set-up: the background (vq_tile, a job step a call: each map cell of rows VB_R0-VB_R1, columns
; VB_C0-79, its part inside FP's band copied from the tile cache), started when the play field's work is
; over; then the pieces' lines (vq_load, VB_BUD bytes a tick)
vq_load:
        ld a,(VQ_SET)
        or a
        jr nz,vq_lines
        ld a,(ex_job)           ; (the background: its job started once no column, row or page job runs)
        or a
        ret nz
        ld a,(cj_row)
        cp CJ_END
        ret c
        ld a,(rj_on)
        or a
        ret nz
        ld a,(cr_jk)
        or a
        ret nz
        ld a,(cam_rem)
        or a
        ret nz
        ld a,(is9958)
        or a
        jr nz,vql1
        ld a,(b_state)
        dec a
        cp 2
        ret c
vql1:
        ld a,20
        ld (ex_job),a
        ret
vq_lines:
        ld b,VB_LINES
vq_ln:
        push bc
        call vq_line
        pop bc
        ret c                   ; (all loaded)
        djnz vq_ln
        ret

vq_line:                        ; the next piece's next line, its bytes (w / 2) taken from HL's budget by
        ld a,(VQ_PC)            ; the caller (8 a call, about); C: none left
        cp VAN_N
        jr c,vqn1
        ld a,2
        ld (VQ_SET),a
        call vn_vinit
        scf
        ret
vqn1:
        ld l,a
        ld h,0
        ld e,l
        ld d,h
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,de
        ld de,van_tab
        add hl,de
        push hl
        pop ix                  ; IX -> its row
        ld a,(VQ_PL)
        ld c,a                  ; C = the line
        ld l,(ix+0)             ; its blob offset + line x w / 2
        ld h,(ix+1)
        ld a,(ix+5)
        srl a
        ld b,a                  ; B = its bytes a line
        ld e,a
        ld d,0
        ld a,c
        or a
        jr z,vqn3
vqn2:
        add hl,de
        dec a
        jr nz,vqn2
vqn3:
        push hl                 ; the bank: VAN27_BANK + HL / 8192
        ld a,h
        rlca
        rlca
        rlca
        and 7
        add a,VAN27_BANK
        call map8
        pop hl
        ld a,h
        and 01Fh
        or 080h
        ld h,a
        push hl
        push bc
        ld e,(ix+3)             ; the VRAM line: its line + C (1024 on: FP's)
        ld d,(ix+4)
        ld a,d
        cp 4
        jr c,vqn4
        call vn_fp
        ld d,a
vqn4:
        ld l,c
        ld h,0
        add hl,de               ; HL = the VRAM line
        ld a,l                  ; A16-A14 = line / 128; A13-A0 = (line mod 128) x 128 + x / 2
        rla
        ld a,h
        rla
        ld b,a
        ld a,l
        and 127
        srl a
        ld h,a
        ld a,0
        rra
        ld l,a
        ld a,(ix+2)
        srl a
        or l
        ld l,a
        ld a,b
        call vram_ati
        pop bc
        pop hl
        ld c,VDP_DATA
        call outi_b
        ld hl,VQ_PL
        inc (hl)
        ld a,(ix+6)
        cp (hl)
        jr nz,vqn5
        ld (hl),0
        ld hl,VQ_PC
        inc (hl)
vqn5:
        or a
        ret

vn_vinit:                       ; (the set-up done) the van's state cleared: none yet
        ld hl,VN
        ld b,49
vvi1:
        ld (hl),0
        inc hl
        djnz vvi1
        ret

vq_tile:                        ; (ex_job 20) the background's next cell: its part in FP's band from the tile
        ld a,(VQ_R)             ; cache (tc_get loads it when no slot holds it: the VDP is idle here)
        cp VB_R1+1
        jr c,vqt1
        xor a                   ; (all copied: the pieces' lines next, the tile cache's RAM the van's)
        ld (ex_job),a
        ld (VQ_PC),a
        ld (VQ_PL),a
        inc a
        ld (VQ_SET),a
        jp vn_vinit
vqt1:
        ld c,a
        ld a,(VQ_C)
        add a,a
        ld e,a
        ld d,0
        push bc
        ld b,d
        ld c,e
        ld a,(VQ_R)
        call map_word           ; DE = its cell's word
        pop bc
        ld a,d
        and 1
        ld d,a
        call tc_get             ; A = its slot
        ld e,a
        and 15
        rlca
        rlca
        rlca
        rlca
        ld (cmd_p),a            ; SX = 16 (slot mod 16)
        ld a,e
        and 0F0h
        ld (cmd_p+2),a          ; SY = 512 + 16 (slot / 16)
        ld a,2
        ld (cmd_p+3),a
        xor a
        ld (cmd_p+1),a
        ld (cmd_p+5),a
        ld (cmd_p+9),a
        ld (cmd_p+11),a
        ld (cmd_p+12),a
        ld (cmd_p+13),a
        ld a,(VQ_C)             ; DX = its page x (16 c - 1024), the first column's left 8 px left out
        sub VB_C0
        rlca
        rlca
        rlca
        rlca
        add a,VB_C0*16-1024     ; (page x = 16 (c - VB_C0) + 64)
        ld b,16
        cp VB_X0
        jr nc,vqt2
        ld a,8
        ld b,a
        ld hl,cmd_p
        add a,(hl)
        ld (hl),a
        ld a,VB_X0
vqt2:
        ld (cmd_p+4),a
        ld a,b
        ld (cmd_p+8),a          ; NX
        ld a,(VQ_R)             ; DY = (16 r) & 255, the band's lines only
        rlca
        rlca
        rlca
        rlca
        and 0F0h
        ld c,a                  ; C = its first line
        ld b,16
        cp VB_Y0
        jr nc,vqt3
        ld a,VB_Y0              ; (the top row: from VB_Y0)
        sub c
        ld e,a
        ld a,(cmd_p+2)
        add a,e
        ld (cmd_p+2),a
        ld a,16
        sub e
        ld b,a
        ld c,VB_Y0
vqt3:
        ld a,c                  ; (the bottom row: to VB_Y1)
        add a,b
        cp VB_Y1+1
        jr c,vqt4
        ld a,VB_Y1
        sub c
        ld b,a
vqt4:
        ld a,c
        ld (cmd_p+6),a
        ld a,b
        ld (cmd_p+10),a
        call vn_fp
        ld (cmd_p+7),a
        ld a,0D0h
        ld (cmd_p+14),a
        ld hl,VQ_C              ; the next cell
        inc (hl)
        ld a,(hl)
        cp VB_C0+12
        jr c,vqt5
        ld (hl),VB_C0
        ld hl,VQ_R
        inc (hl)
vqt5:
        ld hl,cmd_p
        jp vdp_cmd_go
