; msx/mcell_far.asm (included by msx/far19.asm, run from FAR19 at A000h; F5x, 2026-11-23): a solid's cell under the
; mover's picture (msx/bikevdp.asm: the motorcycle, the hostage taker).
; Until F5x such a cell waited (msx/far10.asm sd_meet) until the picture left it. Map 2's first dropping bar (object
; 10, map x 535) stood without its foot from 55 s on, under the taker's box (494-543 x lines 160-223), who stands
; there; its ground and punch box had their full length, and every other solid's job waited behind it (sd_show starts
; one at a time). Now, when the mover's box drawn is the only thing over the cell (sd_meet's other tests passed, so
; its job is not under way):
; - the cell's part under the box goes into the mover's cache (the clean background its job puts back under the
;   picture: msx/bikevdp.asm bj49), and its picture is asked again: sd_mrq 1, so that bk_tick runs its job even with
;   the box unchanged; the job composes the box from the cache and draws the picture over it, and the cell's part
;   shows when it ends (a job of the box alone: a few VBLs);
; - the rest of the cell (up to four strips around the box's part) goes onto the pages as any cell, each side.
; sd_mst: bit 7, the cell's part is in the cache; bits 0-2, the next strip on this side (0 above, 1 below, 2 left,
; 3 right of the box's part). msx/solids.asm sdf_wait clears it (the cell taken again from its start), and so does
; a job of the mover's that starts before the cell is done (sd_mrq 0 again: its box may be another, its cache taken
; again from the pages).

x_mb19:                         ; (msx/far10.asm sd_meet's last test, through fx_far) sd_mo 1 when the cell
        call mc_clip            ; (cr_strip's map x, cr_row's line, 16 x 16) meets the mover's box drawn, else 0;
        ld a,0                  ; Z always
        jr c,mb1
        if LAB == 92            ; (lab 92, never shipped: the wait of the builds before F5x, a negative control)
        or 1
        ret
        endif
        inc a
mb1:
        ld (sd_mo),a
        xor a
        ret

x_mc19:                         ; (msx/solids.asm sdf_free, its real pass, sd_mo 1; the cell in cr_strip, cr_row,
        call mc_clip            ; cr_tile, its side cr_js) NZ: a command issued; Z: none (its next side or the next
        jr nc,mc0               ; cell set; sdf_go goes on). B, C: the box's part's x and line in the cell; D, E
        xor a                   ; its width and lines. (C: no longer under it: the cell as any other)
        ld (sd_mst),a
        ret
mc0:
        ld hl,sd_mst
        bit 7,(hl)
        jr z,mc_cache
        ld a,(sd_mrq)           ; (a job of the mover's started since its part went into the cache: the cell again)
        or a
        jr nz,mcp0
        ld (hl),a
mc_cache:                       ; the box's part into the cache, at the cache's place of its map x and page line
        set 7,(hl)
        ld a,1                  ; (and the picture drawn again over it: msx/bikevdp.asm bk_tick)
        ld (sd_mrq),a
        ld a,(cr_strip)         ; DX = the cache's x + the cell's x + B - the box's
        add a,b
        ld hl,bk_dx
        sub (hl)
        ld hl,vm_cx
        add a,(hl)
        ld (cr_cb+4),a
        call mc_line            ; DY = the cache's line + its origin + (the cell's line + C - the box's) mod 256
        ld hl,bk_dy
        sub (hl)
        ld hl,vm_org
        add a,(hl)
        push de
        ld e,a
        ld d,0
        ld hl,(vm_cy)
        add hl,de
        ld (cr_cb+6),hl
        pop de
        jr mc_go
mcp0:                           ; a strip around the box's part onto the page of side cr_js (msx/solids.asm sdf_mc
        ld a,(cr_cb+7)          ; gives the cell's x there in cr_cb+4, the page in cr_cb+7: FFh, not on that page)
        inc a
        jr z,mc_side
mcp1:
        ld a,(sd_mst)
        and 7
        cp 4
        jr nc,mc_side
        push bc
        push de
        call mc_strip           ; B, C: its x and line in the cell; D, E: its width and lines (Z: empty)
        jr nz,mcp2
        pop de
        pop bc
        ld hl,sd_mst
        inc (hl)
        jr mcp1
mcp2:
        pop af                  ; (the box's part dropped)
        pop af
        ld hl,sd_mst
        inc (hl)
        ld a,(cr_cb+4)          ; DX = the cell's x on that page + B
        add a,b
        ld (cr_cb+4),a
        call mc_line            ; DY = the cell's line + C (its page in cr_cb+7)
        ld (cr_cb+6),a
mc_go:                          ; HMMM from the cell's tile + (B, C), D x E, to cr_cb+4..7 (DX, DY)
        push bc
        push de
        ld de,(cr_tile)
        call tc_get             ; A = its slot in the tile cache (as msx/solids.asm sdf_free)
        pop de
        pop bc
        ld l,a
        and 15
        rlca
        rlca
        rlca
        rlca
        add a,b
        ld (cr_cb),a            ; SX = 16 (slot mod 16) + B
        ld a,l
        and 0F0h
        add a,c
        ld (cr_cb+2),a          ; SY = 512 + 16 (slot / 16) + C
        ld a,2
        ld (cr_cb+3),a
        ld a,d
        ld (cr_cb+8),a
        ld a,e
        ld (cr_cb+10),a
        xor a
        ld (cr_cb+1),a
        ld (cr_cb+5),a
        ld (cr_cb+9),a
        ld (cr_cb+11),a
        ld (cr_cb+12),a
        ld (cr_cb+13),a
        ld a,0D0h
        ld (cr_cb+14),a
        ld hl,cr_cb
        call vdp_cmd_go
        or 1
        ret
mc_side:                        ; this side's strips done (or not on its page): the next side, else the next cell
        ld a,80h                ; (msx/solids.asm sdf_adv)
        ld (sd_mst),a
        ld hl,cr_js
        ld a,(hl)
        or a
        jr z,mcs1
        dec (hl)
        xor a
        ret
mcs1:
        inc (hl)
        ld hl,cr_jc
        inc (hl)
        xor a
        ld (sd_mst),a
        ret

mc_line:                        ; A = the cell's page line (16 cr_row, modulo 256) + C
        ld a,(cr_row)
        add a,a
        add a,a
        add a,a
        add a,a
        add a,c
        ret

mc_clip:                        ; the cell (cr_strip's map x, cr_row's line, 16 x 16) and the mover's box drawn
        ld hl,(bk_dx)           ; (bk_dx: FFFFh none; bk_dy, its lines modulo 256 as msx/far10.asm smt_box's): NC
        ld a,h                  ; with B, C = their common part's x and line in the cell, D, E its width and lines;
        and l                   ; C when they do not meet
        inc a
        scf
        ret z
        ld a,(bk_dw)            ; (a box of no width or no lines meets nothing)
        or a
        scf
        ret z
        ld a,(bk_dh)
        or a
        scf
        ret z
        ex de,hl
        ld hl,(cr_strip)
        or a
        sbc hl,de               ; HL = the cell's x - the box's
        jr c,mcc_l
        ld a,h                  ; (the box starts at or left of the cell: the part from the cell's left, the box's
        or a                    ; width - that far wide, 16 at most)
        scf
        ret nz
        ld a,(bk_dw)
        sub l
        ret c
        scf
        ret z
        ld b,0
        jr mcc_w
mcc_l:
        ld a,h                  ; (the box starts n = 1-15 px right of the cell's left: the part from there,
        inc a                   ; 16 - n wide, the box's width at most)
        scf
        ret nz
        ld a,l
        neg
        scf
        ret z
        cp 16
        ccf
        ret c
        ld b,a
        ld a,(bk_dw)
        ld d,a
        ld a,16
        sub b
        cp d
        jr c,mcc_w
        ld a,d
mcc_w:
        cp 17
        jr c,mcc_w1
        ld a,16
mcc_w1:
        ld d,a
        call mc_line0           ; (L = the cell's line)
        ld a,(bk_dy)
        ld h,a
        ld a,l
        sub h                   ; the cell's line - the box's, modulo 256: within the box's lines?
        ld e,a
        ld a,(bk_dh)
        sub e
        jr c,mcc_a
        jr z,mcc_a
        cp 17
        jr c,mcc_h1
        ld a,16
mcc_h1:
        ld e,a
        ld c,0
        or a
        ret
mcc_a:
        ld a,h                  ; (the box's first line n = 1-15 below the cell's: the part from there, 16 - n
        sub l                   ; lines, the box's at most)
        scf
        ret z
        cp 16
        ccf
        ret c
        ld c,a
        ld a,16
        sub c
        ld e,a
        ld a,(bk_dh)
        cp e
        ret nc
        ld e,a
        or a
        ret
mc_line0:                       ; L = the cell's page line (16 cr_row, modulo 256)
        ld a,(cr_row)
        add a,a
        add a,a
        add a,a
        add a,a
        ld l,a
        ret

mc_strip:                       ; A = a strip (0-3), B, C, D, E the box's part: B, C its x and line in the cell, D,
        or a                    ; E its width and lines; Z when empty
        jr nz,mst1
        ld e,c                  ; 0: above it, x 0, line 0, 16 x C
        ld bc,0
        ld d,16
        jr mst_z
mst1:
        dec a
        jr nz,mst2
        ld a,c                  ; 1: below it, x 0, line C + E, 16 x (16 - C - E)
        add a,e
        ld c,a
        neg
        add a,16
        ld e,a
        ld b,0
        ld d,16
        jr mst_z
mst2:
        dec a
        jr nz,mst3
        ld d,b                  ; 2: left of it, x 0, line C, B x E
        ld b,0
        jr mst_z
mst3:
        ld a,b                  ; 3: right of it, x B + D, line C, (16 - B - D) x E
        add a,d
        ld b,a
        neg
        add a,16
        ld d,a
mst_z:
        ld a,d
        or a
        ret z
        ld a,e
        or a
        ret

; --- (F12c36) a solid's cell into boss 5's band (msx/solids.asm sdf_cmd through fx_far: map 5 from its boss point, cr_cb
; the HMMM of 16 x 16 from the tile cache onto a page just issued). msx/boss5.asm b5_home takes the band (page lines
; B5_TOP-223, x B5_BAND_X-255: the scenery behind the boss) once. In F12c35's a5e a solid's new cells came 3 ticks after
; it, and every bf1 copy (the band -> the hidden page) put the old ones back where the boss's box met them, to the run's
; end. The cell's part in the band's rect goes there too: page 2's line B5_BAND_L + y - B5_TOP once b5_home has run
; (b5_set 2-4), else the free page that b5_home copies (0-1: the V9958's ring half not shown, where the solid draws
; nothing; on the V9938 a page it draws too). Once the page's copy ends, cr_cb (kept by vdp_cmd_go in last_cmd; built
; again for each command) becomes the band's command, issued: the caller's NZ or its burst's wait as for its own.
x_sdb19:
        ld a,(B5Q_SET)
        cp 5
        ret nc                  ; (FFh, tc_init's: no set-up yet)
        ld a,(cr_cb+5)          ; (DX over 255: none of the band's)
        or a
        ret nz
        ld a,(cr_cb+6)          ; DY: its page line, 16 row (DY's high byte its page)
        cp B5Q_TOP/16*16        ; the band's rows 8-13: lines 128-223
        ret c
        cp 224
        ret nc
        ld a,(cr_cb+4)          ; its x, from B5Q_X - 15 on
        sub B5Q_X
        jr nc,b5sd0
        cp 0F1h
        ret c
b5sd0:
        call vdp_wait
        ld a,(cr_cb+4)
        sub B5Q_X
        jr nc,b5sd1
        neg                     ; B = its columns left of the band: SX on, NX and DX
        ld b,a
        ld a,(cr_cb)
        add a,b
        ld (cr_cb),a
        ld a,16
        sub b
        ld (cr_cb+8),a
        ld a,B5Q_X
        ld (cr_cb+4),a
b5sd1:
        ld a,(B5Q_SET)
        cp 2
        jr nc,b5sd3
        ld a,(is9958)           ; (0-1) the free page, the cell at its place (msx/boss5.asm b5_fp)
        or a
        jr z,b5sd2
        ld a,(cam_x+1)
        cpl
        and 1
        jr b5sd5
b5sd2:
        ld a,(d_page)
        xor 1
        jr b5sd5
b5sd3:
        ld a,(cr_cb+6)          ; (2-4) the band: page 2's line B5Q_L + y - B5Q_TOP
        sub B5Q_TOP
        jr nc,b5sd4
        neg                     ; (row 8: B = its lines above the band: SY on, NY)
        ld b,a
        ld a,(cr_cb+2)
        add a,b
        ld (cr_cb+2),a
        ld a,16
        sub b
        ld (cr_cb+10),a
        xor a
b5sd4:
        add a,B5Q_L&255
        ld (cr_cb+6),a
        ld a,B5Q_L/256
b5sd5:
        ld (cr_cb+7),a
        ld hl,cr_cb
        jp vdp_cmd_go
