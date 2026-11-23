; msx/far19.asm: the nineteenth far bank (FAR19_BANK: tools/mkrom.py's nineteenth --far; ROOM1, 2026-11-22), mapped at
; A000h while its code runs: cold code that left FAR4 and FAR10 for their room, moved whole and unchanged:
; - the fixed code's cold parts (msx/cold_far.asm, FAR4's from room r2 until ROOM1): reached through msx/isr.asm
;   cold_jp (this bank mapped, A kept, the entry jumped to: its own ret returns to the stub's caller, this bank left
;   mapped) and, at the restart, msx/game.asm's own call of vdp_det19;
; - the map's start's VRAM pictures (msx/pvload_far.asm, FAR10's until ROOM1): x_game_init's far_go of FAR10's
;   j_w2pv10, whose stub calls w2pv19 here through msx/isr.asm fx_far;
; - (F5x3) maps 2-7's solids' set-up (msx/sdinit_far.asm, FAR6's msx/solids.asm until F5x3): x_game_init's far_go.
; Its jump table first, in msx/equ.inc's order (mkrom checks it). Nothing here maps A000h. Its only sound path is
; en_sfx (snd_far maps 8000h back before it returns) and sfx's queue: the MSX Pico+ rule (B800h-BFFFh) holds for
; code anywhere in this bank. It lies after the blobs (tools/mkrom.py: the banks past the sound's).
        include "main_labels.inc"
        org FAR_AT
j_st_dying19: jp x_st_dying     ; (msx/robocop.asm st_dying, through cold_jp) RoboCop's death, his state 6
j_en_spawn19: jp x_en_spawn     ; (msx/enemies.asm en_spawn) an enemy's spawn
j_ed_first19: jp x_ed_first     ; (msx/enemies.asm robo_loss's ed_dec) a death's first step
j_vdp_det19:  jp x_vdp_detect   ; (msx/game.asm's restart, this bank mapped first) the VDP's ID
j_st_two19:   jp x_st_two       ; (msx/robocop.asm st_two) RoboCop's state 2 after a hostage's death
j_shk_sat19:  jp x_shk_sat      ; (robo_sprites) the sprites' rows against the scenery's shake
j_w2pv19:     jp x_w2pv19       ; (msx/far10.asm x_w2pv10 through fx_far) the lifts' and the weapons' pictures
j_mb19:       jp x_mb19         ; (F5x: msx/far10.asm sd_meet's end through fx_far) a solid's cell under the mover's box
j_mc19:       jp x_mc19         ; (msx/solids.asm sdf_free through fx_far) its commands: the cache, the strips around
j_sd_init19:  jp x_sd_init      ; (F5x3: x_game_init's far_go, maps 2-7) the map's solids' set-up (msx/sdinit_far.asm)
        include "cold_far.asm"  ; (room r2; FAR4's until ROOM1)
        include "pvload_far.asm" ; (F7b, b4f, F7d; FAR10's until ROOM1)
        include "bike_ram.inc"  ; (F5x: the mover's box drawn, bk_dx .. bk_df)
        include "mcell_far.asm" ; (F5x)
        include "sdinit_far.asm" ; (F5x3: msx/solids.asm's set-up, FAR6's until F5x3)
