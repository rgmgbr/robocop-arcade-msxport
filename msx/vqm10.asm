; msx/vqm10.asm (included by msx/far10.asm; F7f2): msx/van.asm's vq_mover for map 4's boss set (FAR11 calls it
; through msx/ramx.asm f10c: FAR11 has no room left)
; (msx/van.asm vq_mover, b6p; map 4's boss set's copy, msx/boss4.asm through f10c) at step 21's start: carry while the street slot holds a mover's type; else the movers'
; records still waiting in the street's queue are dropped from it, the others kept in their order
x_vqm10:
        ld a,(sl_blk)
        or a
        jr z,vqm0
        ld a,(sl_blk+SL_TYPE)
        call vq_mtype
        ret c
vqm0:
        ld a,(sh_8)
        push af
        push ix
        ld a,(sp_q+1)
        ld c,a
        ld e,a
        ld a,(sp_q)
        ld b,a
        inc b
        jr vqm4
vqm1:
        push bc
        push de
        ld a,c
        and SP_WAIT-1
        ld e,a
        ld d,0
        ld hl,sp_q+2
        add hl,de
        ld a,(hl)
        or a
        jp m,vqm2
        call sp_rec
        ld a,(ix+0)
        call vq_mtype
vqm2:
        pop de
        pop bc
        jr c,vqm3
        push bc
        push de
        ld a,c
        and SP_WAIT-1
        ld l,a
        ld a,e
        and SP_WAIT-1
        ld e,a
        ld d,0
        ld h,d
        push hl
        ld bc,sp_q+2
        add hl,bc
        ld a,(hl)
        ld hl,sp_q+2
        add hl,de
        ld (hl),a
        pop hl
        add hl,hl
        ld bc,sp_qc
        add hl,bc
        ex de,hl
        add hl,hl
        add hl,bc
        ex de,hl
        ldi
        ldi
        pop de
        pop bc
        inc e
vqm3:
        inc c
vqm4:
        djnz vqm1
        ld a,(sp_q+1)
        ld b,a
        ld a,e
        sub b
        ld (sp_q),a
        pop ix
        pop af
        or a
        jp map8
vq_mtype:
        cp VM_TY0
        jr z,vqy1
        cp VM_TY1
        jr z,vqy1
        or a
        ret
vqy1:
        scf
        ret

