; msx/far4.asm: the fourth far bank (FAR4_BANK: tools/mkrom.py's fourth --far), the set-up bank: code
; that runs once a game or a map, and since room r2 the fixed code's cold parts (code run at an event,
; never every tick of play: msx/cold_far.asm), mapped at A000h while it runs as msx/far.asm's. Its jump
; table first, in msx/equ.inc's order (mkrom checks it). Its only sound path is en_sfx (snd_far, which
; maps 8000h back before it returns) and sfx's queue: the MSX Pico+ rule (B800h-BFFFh) holds for code
; anywhere here.
        include "main_labels.inc"
        org FAR_AT
j_map_set:   jp x_map_set         ; (x_game_init, FAR2, through the fixed code's far4_go: msx/isr.asm; the map's
j_tx_on:     jp x_tx_on           ;  set; msx/far2.asm x_st_open, fg_over: the texts' entry 11)
j_tx_off:    jp x_tx_off
j_st_dying4: jp x_st_dying        ; (the fixed code's cold parts, room r2: msx/cold_far.asm, through
j_en_spawn4: jp x_en_spawn        ;  msx/isr.asm f4_jp; restart's x_vdp_detect with FAR4 mapped first)
j_ed_first4: jp x_ed_first
j_vdp_det4:  jp x_vdp_detect
j_st_two4:   jp x_st_two          ; (F5's b2: RoboCop's state 2 after a hostage's death, the sprites' rows
j_shk_sat4:  jp x_shk_sat         ;  against the scenery's shake)
j_bud4:      jp x_bud             ; (cf2: the sprite budget's lines, the projectiles' tiers: msx/bud_far.asm;
j_pjr4:      jp x_pjr             ;  their rows and colour rows, robo_sprites)
j_pjc4:      jp x_pjc
j_pv_pic4:   jp x_pv_pic         ; (cf2d: item D, the projectiles drawn by the VDP: msx/pvdp.asm)
j_pv_run4:   jp x_pv_run
j_pv_fix4:   jp x_pv_fix         ; (cf2e: another object's command over their boxes, msx/vdp.asm vdp_cmd_go)
j_pv_pics4:  jp x_pv_pics        ; (cf2g: their pictures after the field's atlas: x_game_init)
j_cut4:      jp x_cut32           ; (cf4b: the 32's cuts after all, robo_sprites' sw_plan_go)
j_vfh4:      jp x_vf_hcopy        ; (b6v: gn_copy's hidden page while map 2's van has two pages, msx/pvdp.asm)
        include "bud_far.asm"       ; (cf2: the sprite budget's line work, characters first)
        include "gren_ram.inc"      ; (cf2d: gn_copy's state, msx/gren.asm's; its copy routine for msx/pvdp.asm)
GC_CMD:    equ last_cmd            ; (cf2h: gncopy.asm's command and its issue)
GC_VF:     equ 1               ; (b6v: its copies onto both of map 2's van's pages)
        include "gncopy.asm"
        include "pvdp.asm"
GC_ISSUE:  equ pv_iss         ; (cf2h: after pvdp.asm, no forward reference)
        include "cold_far.asm"      ; (the fixed code's cold parts: RoboCop's death, an enemy's spawn, a
                                    ;  death's first step, the VDP's ID; room r2)

; --- the map's set (docs/FULL_PORT_PLAN.md 8.6, map 2's look): stage 1's pictures and palette in map 1
; (and in the maps whose step has not come: tools/convsets.py BUILT), maps 2-7's set in the others
; (tools/mkrom.py --m27: mapset.inc's ms_tab). x_game_init calls it after stage_set and tc_init, before
; screen_init (which writes the palette from pal_base) and any picture: the display off, the BIOS's
; interrupt. Sets the palette's grades (pal_base: the fixed code's pal_grades, or the map's copied into
; PAL_RAM, its entry 11 map 1's while READY? shows: x_tx_on), the pictures' banks (spr_hb, bm_b, gn_b,
; fld_b, fld8_b, bk_b: the bike's maps 2-7 conversion, its rider in olive) and the field caches' line
; (fc_y: in page 2 with the gunman's second atlas, their tile slots held).
x_map_set:
        call ms_pal             ; HL -> its row: its set, DE -> its palette's grades (0: stage 1's)
        ld a,(hl)
        ld (ms_set),a
        ld hl,pal_grades
        ld a,d
        or e
        jr z,mss1
        push de                 ; (F10a: FAR4's room) maps 2-7's shared entries under each grade (ms_core), then
        ld hl,ms_core           ; the map's own (tools/mkrom.py MS_OWN: entries 0, 8, 10), entry by entry, each
        ld de,PAL_RAM           ; under each grade
        ld bc,32*GRADES
        ldir
        pop hl
        ld e,0
        call mso
        ld e,16
        call mso
        ld e,20
        call mso
        ld hl,PAL_RAM
mss1:
        ld (pal_base),hl
        call x_tx_on            ; (READY? and PLAYER 1 come first)
        ld hl,ms_b1             ; the pictures' banks: stage 1's, or maps 2-7's
        ld a,(ms_set)
        rrca
        jr nc,mss2
        ld hl,ms_b27
mss2:
        ld de,spr_hb            ; (spr_hb, bm_b, gn_b, fld_b, fld8_b, bk_b: msx/ram.inc's order)
        ld bc,6
        ldir
        if (bm_b-spr_hb-1) | (gn_b-spr_hb-2) | (fld_b-spr_hb-3) | (fld8_b-spr_hb-4) | (bk_b-spr_hb-5)
        error "msx/far4.asm: x_map_set copies spr_hb..bk_b as one row"
        endif
        ld hl,FC_Y              ; the field caches: page 3's line, or page 2's with the second atlas there
        ld a,(ms_set)
        and 2
        jr z,mss4
        ld hl,tc_ref            ; (their slots, rows 0-3 and columns 0-13: tiles.asm's clock passes them)
        ld c,4
mss3:
        ld b,14
mss3a:
        ld (hl),2
        inc hl
        djnz mss3a
        inc hl
        inc hl
        dec c
        jr nz,mss3
        if FS_X+FO_W > 14*16
        error "msx/far4.asm: the field caches and scratch pass the slots held for them"
        endif
        if FO_H > 4*16
        error "msx/far4.asm: the field caches and scratch pass the slots held for them"
        endif
        ld hl,FC2_Y
mss4:
        ld (fc_y),hl
        ret
mso:                            ; (F10a) HL -> an entry's 2 bytes under each grade, E its offset in a grade: into
        ld d,PAL_RAM/256        ; PAL_RAM's grades (HL past them; A, B, DE spent)
        ld b,GRADES
mso1:
        ld a,(hl)
        ld (de),a
        inc hl
        inc e
        ld a,(hl)
        ld (de),a
        inc hl
        ld a,e
        add a,31
        ld e,a
        djnz mso1
        ret
        if PAL_RAM&255
        error "msx/far4.asm mso: PAL_RAM is not 256-aligned"
        endif
ms_pal:                         ; HL -> the map's ms_tab row, DE -> its palette's grades (0: pal_grades)
        ld a,(st_map)
        dec a
        ld l,a
        add a,a
        add a,l                 ; x 3
        ld l,a
        ld h,0
        ld de,ms_tab
        add hl,de
        push hl
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        pop hl
        ret
ms_b1:     db SPR_BANK, BM_BANK, GN_BANK, FLD_BANK, 0, BIKE_BANK  ; stage 1's banks (fld8_b 0: no second atlas)

; --- READY?, PLAYER 1 and GAME OVER (msx/far2.asm) draw their edge in entry 11. Their look is frozen: the
; edge is main's dark green 010 under each grade (map 1's entry 11 before its palette R3, cf3a: R3's is
; 344, maps 2-7's red) while they show, on black (x_tx_on: from x_map_set, and after the game over's
; shutter), the map's own entry 11 again before its scene shows (x_tx_off: after READY? is erased, 9 VBLs
; before the shutter opens). Map 1 (pal_grades in the fixed code, no PAL_RAM: MAPRAM holds its words)
; points pal_base at pal_tx meanwhile, its grades with that entry 11 (tools/mkrom.py, pal.inc); maps 2-7
; copy pal_tx's entry 11 into PAL_RAM. The VBL writes 8-15 every frame from pal_base: the next VBL shows it.
x_tx_on:
        ld a,(pal_base+1)
        cp PAL_RAM/256
        ld hl,pal_tx+22         ; maps 2-7: each grade's entry 11 from pal_tx (main's 010 under that grade)
        jr z,txs
        ld hl,pal_tx            ; map 1: its grades with that entry 11 (the fixed code's: pal_of reads them)
        ld (pal_base),hl
        ret
x_tx_off:
        call ms_pal
        ld a,d
        or e
        jr nz,txf1
        ld hl,pal_grades        ; map 1: its own grades again
        ld (pal_base),hl
        ret
txf1:
        ex de,hl                ; maps 2-7: their whole palette again (entry 11 READY?'s edge before; b6g's
        ld de,PAL_RAM           ; RT_W, the next round's intro's white: msx/rtext.asm)
        ld bc,32*GRADES
        ldir
        ret
txs:                            ; HL -> a grade's entry 11: into PAL_RAM's, each grade
        ld de,PAL_RAM+22
        ld b,GRADES
txs1:
        ld a,(hl)
        ld (de),a
        inc hl
        inc de
        ld a,(hl)
        ld (de),a
        push bc
        ld bc,31
        add hl,bc
        ex de,hl
        add hl,bc
        ex de,hl
        pop bc
        djnz txs1
        ret
        include "mapset.inc"    ; (tools/mkrom.py: ms_b27, ms_tab, the maps' palettes)
