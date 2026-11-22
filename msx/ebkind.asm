; msx/ebkind.asm (ROOM1: bud_far.asm's eb_kind, included by msx/bud_far.asm in FAR18 and by msx/far4.asm for
; msx/pvdp.asm's x_pv_pic): a bullet's sprite kind, from the fixed code's eb_kinds
eb_kind:                        ; IX -> a bullet: A = its sprite kind (tools/msxsprites.py: 5-12 by its
        ld a,(ix+12)            ; direction, 13 the spark)
        or a
        ld a,13
        ret nz
        push hl
        push de
        ld e,(ix+1)
        ld d,0
        ld hl,eb_kinds
        add hl,de
        ld a,(hl)
        pop de
        pop hl
        ret
