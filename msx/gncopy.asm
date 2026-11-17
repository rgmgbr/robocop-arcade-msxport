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
        jr nz,gc38x
        jr gc38c
gc38v:
        endif
        ld a,(b_state)          ; (no page being built with its copy made: none)
        cp 2
        jr c,gc38x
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
