; msx/gncopy.asm (included by msx/far.asm after msx/gren.asm, and by msx/far5.asm for msx/bikevdp.asm):
; gn_copy and gc_go, msx/gren.asm's copy routine, assembled into each bank that calls it (the grenades
; in FAR, the motorcycle in FAR5 since its move: docs/F5_DESIGN.md 6.2 step 1, vm_copy). Its state:
; msx/gren_ram.inc. (cf2h) The command is written at GC_CMD and issued by GC_ISSUE, the including bank's:
; cmd_p and vdp_cmd_go (FAR, FAR5), last_cmd and pv_iss (FAR4: item D's own commands, msx/pvdp.asm).

; gn_copy: one HMMM between page 3 (gc_ox, gc_oy) and a page (gc_x on the map, line gc_y, gc_w x gc_h),
; to it (gc_dir 0) or from it (1): the page shown (gc_pg 0: the V9958's ring, the V9938's d_page) or the
; V9938's page being built (1, its copy made, its new column at 240 not yet). Clipped to the page; on the
; ring, a rectangle across a page's edge goes in two copies (gn_part 0, then 1). NC: called again for the
; second part; C: done (a command issued, or none to issue). (b6v) While map 2's van has its two pages (vf_on),
; on either VDP: the page shown is d_page at d_base, the page being built the hidden one (d_page ^ 1), the copy
; onto it left out (and kept for the van's job, msx/far4.asm vf_hcopy) when it meets the rectangle the van's
; job draws there (GC_VF 1: the including bank's; FAR5's motorcycle never runs then).
gn_copy:
        ld a,(is9958)
        or a
        jr z,gc38
        if GC_VF
        ld a,(vf_on)
        or a
        jr nz,gc38
        endif
        ld a,(gc_pg)            ; V9958: the ring only
        or a
        scf
        ret nz
        ld hl,(gc_x)            ; ring x = x mod 512: its page, its x; the part before the page's edge,
        ld a,h                  ; then the rest at x 0 of the next page
        and 1
        ld d,a                  ; D = the page
        ld e,l                  ; E = its x there
        ld a,(gc_w)
        ld c,a                  ; C = the width
        ld b,0                  ; B = the part of the rectangle skipped (its left)
        ld a,l
        add a,c
        jr nc,gc58b             ; (within the page: one copy)
        jr z,gc58b
        ld a,(gn_part)
        or a
        jr nz,gc58a
        ld a,l                  ; part 0: up to the edge
        neg
        ld c,a
        ld a,1
        ld (gn_part),a
        call gc_go
        or a                    ; (NC: again for the rest)
        ret
gc58a:
        xor a                   ; part 1: the rest, at x 0 of the next page
        ld (gn_part),a
        ld a,l
        neg
        ld b,a                  ; (its left skipped)
        ld a,c
        sub b
        ld c,a
        ld e,0
        ld a,d
        xor 1
        ld d,a
gc58b:
        call gc_go
        scf
        ret
gc38:
        ld a,(gc_pg)
        or a
        jr nz,gc38b
        ld de,(d_base)
        ld a,(d_page)
        jr gc38c
gc38b:
        if GC_VF
        ld a,(vf_on)            ; (b6v) the hidden page
        or a
        jr z,gc38v
        ld hl,vfh4
        call f4_keep
        if GC_WR
        jp nz,gc38x             ; (FIX43: gcw's hook between)
        else
        jr nz,gc38x
        endif
        jr gc38c
gc38v:
        endif
        ld a,(b_state)          ; (no page being built with its copy made: none)
        cp 2
        if GC_WR
        jp c,gc38x
        else
        jr c,gc38x
        endif
        ld de,(b_base)
        ld a,(d_page)
        xor 1
gc38c:                          ; DE = the page's base, A = the page
        push af
        ld hl,(gc_x)
        or a
        sbc hl,de               ; HL = its x on the page (signed)
        pop de                  ; (D = the page)
        ld a,(gc_w)
        ld c,a
        ld b,0
        if GC_WR
        ld a,(is9958)           ; (FIX43) the V9958's two pages with the view's x 0 at page x x0 > 0: gcw
        or a
        jr z,gcw_n
        ld a,(d_base)
        ld e,a
        ld a,(cam_x)
        sub e                   ; A = x0, the page x of the view's x 0 (cam_x - d_base: 3 in map 7's fight)
        jp nz,gcw
gcw_n:
        endif
        bit 7,h
        jr z,gc38d
        ld a,h                  ; left of it: the part cut (less than its width), or none
        inc a
        jr nz,gc38x
        ld a,l
        neg
        cp c
        jr nc,gc38x
        ld b,a
        ld a,c
        sub b
        ld c,a
        ld hl,0
gc38d:
        ld a,h
        or a
        jr nz,gc38x
        ld e,l
        ld a,240                ; the page being built in its column's state: up to 240
        ld h,a
        ld a,(gc_pg)
        or a
        jr z,gc38e
        ld a,(b_state)
        cp 2
        jr z,gc38f
gc38e:
        ld a,l                  ; else up to 256
        add a,c
        jr nc,gc38g
        jr z,gc38g
        ld a,l
        neg
        ld c,a
        jr gc38g
gc38f:
        ld a,(b_dir)            ; (a left build: its new column at 0-15, the copy from 16 on: F5's b3b,
        inc a                   ; a mover's job inside a build on map 2's way back)
        jr nz,gc38r
        ld a,16
        sub l
        jr c,gc38e
        jr z,gc38e
        cp c                    ; (A = the part in the column)
        jr nc,gc38x
        ld h,a
        add a,b
        ld b,a
        ld a,c
        sub h
        ld c,a
        ld e,16
        ld l,e
        jr gc38e
gc38r:
        ld a,l
        cp h
        jr nc,gc38x
        ld a,h
        sub l
        cp c
        jr nc,gc38g
        ld c,a
gc38g:
        call gc_go
gc38x:
        scf
        ret
        if GC_WR
; gcw (FIX43): gn_copy on the V9958's two pages (vf_on) with the view's x 0 at page x x0 > 0, map 7's fight (the
; camera at 259, d_base 256: x0 3; msx/vdp.asm: R#26 32 x d_page + 1, R#27 5). A page then shows its x x0-255 at
; view x 0 to 255 - x0 and the OTHER page's x 0 to x0 - 1 at view x 256 - x0 to 255 (SP2: tools/msxscreen.py,
; openMSX's rule; msx/ed25pic.asm's sliver). So a rectangle's columns at page x x0-255 go on its page (part 0), those
; at 256 to 255 + x0 at x 0 of the other page (part 1: gn_part 1, NC after part 0), and those left of x0 nowhere
; (the other page's x 0 to x0 - 1 are the other picture's right edge). Before (TB139-TB141): clipped to 0-255, so
; view x 253-255 showed the other page's old columns (item D's beam missing at the right edge, TB141's r9f).
; HMMM moves bytes (2 px: the Handbook's chapter 4b, the high-speed commands drop DX's and NX's low bit in G4), so x0 is
; taken up to even (x0e 4): part 0 [x0e, 256), part 1 [256, 256 + x0e), the other page's x 0-3 (its x 3, its own view's
; x 0, lies under the MSK). An odd x0 copied 3 columns as 2: view x 255 kept the old pixel (FIX43's first build).
; A = x0 (1-253), HL = the rectangle's page x (signed, even), C = its width, D = the page.
gcw:
        inc a
        and 0FEh
        ld b,a                  ; B = x0e
        ld a,d
        ld de,512
        add hl,de               ; HL = s' (its page x + 512: unsigned compares below)
        ld d,a
        ld a,(gn_part)
        or a
        jr nz,gcw2
        inc a
        ld (gn_part),a          ; (part 1 next)
        push de
        ld a,b
        ld e,a
        ld d,2                  ; part 0: [x0e, 256) on the page (DE = x0e + 512)
        neg
        call gcw_cl
        pop de
        jr z,gcw1
        ld e,l
        call gc_go
gcw1:
        or a                    ; (NC: called again for part 1)
        ret
gcw2:
        xor a                   ; part 1: [256, 256 + x0e) at x 0 of the other page
        ld (gn_part),a
        ld a,d
        xor 1
        push af
        ld de,768
        ld a,b
        call gcw_cl
        pop de                  ; (D = the other page)
        jr z,gcw3
        ld e,l
        call gc_go
gcw3:
        scf
        ret
gcw_cl:                         ; HL = s' (x + 512), C = its width, DE = lo' (lo + 512), A = span (1-255): its columns
        push hl                 ; within [lo, lo + span): NZ, L = the first's x (low byte), B = the columns before
        push af                 ; it, C = their count; Z: none
        ld b,0
        add hl,bc               ; HL = e', past its last
        ex (sp),hl              ; (H = span; e' kept)
        ld l,h
        ld h,b
        add hl,de
        ld b,h
        ld c,l                  ; BC = hi' = lo' + span
        pop hl
        or a
        sbc hl,bc
        add hl,bc               ; (C: e' < hi')
        jr c,gcl1
        ld h,b
        ld l,c                  ; end' = min(e', hi')
gcl1:
        ex (sp),hl              ; HL = s' (end' kept)
        ld b,h
        ld c,l
        or a
        sbc hl,de
        add hl,de               ; (C: s' < lo')
        jr nc,gcl2
        ld h,d
        ld l,e                  ; start' = max(s', lo')
gcl2:
        ld a,l
        sub c
        ld b,a                  ; B = start' - s'
        ex de,hl
        pop hl
        or a
        sbc hl,de               ; the count, end' - start'
        jr c,gcl0
        jr z,gcl0
        ld c,l
        ld l,e
        ret
gcl0:
        xor a
        ret
        endif

gc_go:                          ; D = the page, E = the x on it, C = the width, B = the left skipped: HMMM
        ld a,(gc_ox)            ; between page 3 (gc_ox + B, gc_oy) and the page (E, D x 256 + gc_y)
        add a,b
        ld l,a                  ; (page 3's x)
        ld a,(gc_dir)
        or a
        jr nz,gcg_from
        ld a,l                  ; to the page: SX page 3, DX the page
        ld (GC_CMD),a
        ld hl,(gc_oy)
        ld (GC_CMD+2),hl
        ld a,e
        ld (GC_CMD+4),a
        ld a,(gc_y)
        ld (GC_CMD+6),a
        ld a,d
        ld (GC_CMD+7),a
        jr gcg_n
gcg_from:                       ; from the page: SX the page, DX page 3
        ld a,e
        ld (GC_CMD),a
        ld a,(gc_y)
        ld (GC_CMD+2),a
        ld a,d
        ld (GC_CMD+3),a
        ld a,l
        ld (GC_CMD+4),a
        ld hl,(gc_oy)
        ld (GC_CMD+6),hl
gcg_n:
        xor a
        ld (GC_CMD+1),a
        ld (GC_CMD+5),a
        ld (GC_CMD+9),a
        ld (GC_CMD+11),a
        ld (GC_CMD+12),a
        ld (GC_CMD+13),a
        ld a,c
        ld (GC_CMD+8),a
        ld a,(gc_h)
        ld (GC_CMD+10),a
        ld a,0D0h
        ld (GC_CMD+14),a
        ld hl,GC_CMD
        jp GC_ISSUE             ; (HL -> the command, for vdp_cmd_go)
