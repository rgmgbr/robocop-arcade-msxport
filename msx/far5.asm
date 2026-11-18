; msx/far5.asm: the fifth far bank (FAR5_BANK: tools/mkrom.py's fifth --far), the engine bank: code that
; runs every tick, mapped at A000h while it runs as msx/far.asm's (room r1, 2026-11-14:
; build/archive/m2/room/r1.md). Its jump table first, in msx/equ.inc's order (mkrom checks it). Its
; callers are the fixed code's stubs (msx/isr.asm bk_tick_w, bk_clear_w, bk_feed_w): they map it and
; map back the bank their caller runs from. Nothing here maps A000h, and nothing here maps the sound's
; bank (3Fh) at 8000h itself (en_sfx's snd_far maps 8000h back before it returns): the MSX Pico+ rule
; (B800h-BFFFh) holds for code anywhere in this bank.
        include "main_labels.inc"
        org FAR_AT
j_bk_tick5:  jp bk_tick_d        ; (et_w0, ED-209's phase 0 in FAR: the motorcycle's box, then b4h's flying drum)
j_bk_clear5: jp bk_clear         ; (bm_load in FAR: the stage's first tick)
j_bk_feed5:  jp x_bk_feed        ; (x_ed_feed in FAR: the motorcycle's job, ed_job 48 on)
j_fo_feed5:  jp fo_feed          ; (feed_step: the play-field objects' job, msx/fojob.asm)
j_fo_where5: jp fo_where         ; (x_cr_feed, run from RAM: feed_step maps this bank first)
j_ff_strip5: jp ff_strip         ; (fo_patch and fo_nbr, run from RAM, called from fo_feed's steps)
j_fo_go5:    jp fo_go
j_fo_frame5: jp fo_frame
j_fo_ent5:   jp fo_ent
j_pg_aim:    jp pg_aim_x         ; (msx/robocop.asm pg_*_w: RoboCop on the arcade's ground, maps 2-7)
j_pg_ground: jp pg_ground_x
j_pg_air:    jp pg_air_x
j_kb_hit:    jp x_kb_hit         ; (msx/robocop.asm kb_far: RoboCop knocked back, msx/knock.asm)
j_kb_tick:   jp x_kb_tick
j_mk_one5:   jp mk_one           ; (msx/crates.asm x_cr_tick, run from RAM: the ITEM marker, msx/m1far.asm)
j_mk_xy5:    jp mk_xy            ; (msx/robosprites.asm robo_sprites: its rows, its colour rows)
j_mk_col5:   jp mk_col
j_gr_hit5:   jp gr_hit           ; (msx/thrower.asm x_gr_tick, run from RAM: the grenade as a target)
ed_job:    equ ED_PH+6         ; (msx/ed209.asm's EDR+6: the one VDP job, shared with ED-209's, the crates'
                               ; explosion's and the grenades')
        include "gren_ram.inc"  ; (gn_copy's state, msx/gren.asm's)
        include "bikevdp.asm"   ; (the motorcycle's VDP picture, FAR's until room r1: docs/F5_DESIGN.md 6.2)
        include "bike_tab.inc"
        include "tkpics.inc"    ; (F5's b2: the hostage taker's pictures and bank, tools/msxtaker.py via tools/mkrom.py)
GC_CMD:    equ cmd_p            ; (cf2h: gncopy.asm's command and its issue)
GC_ISSUE:  equ vdp_cmd_go
GC_VF:     equ 0               ; (b6v: the motorcycle never runs with the van's two pages)
        include "gncopy.asm"    ; (its own copy of msx/gren.asm's gn_copy: F5_DESIGN's vm_copy)
        include "fojob.asm"     ; (the play-field objects' job, the fixed code's until room r1)
        include "pground_far.asm"   ; (RoboCop on the ground of maps 2-7, FAR2's until room r1)
        include "knock.asm"     ; (RoboCop knocked back, FAR2's until room r1)
        include "m1far.asm"     ; (the ITEM marker, the grenade as a target: the map 1 fidelity step)
        include "drumvdp.asm"   ; (b4h: the flying drum, SO-05)
