; Silhouette-rectangle BOB benchmark (docs/MSX_FEASIBILITY.md, stage 4). Each thug is drawn from
; one of the real thug frames' rectangle lists (tools/bobrects.py -> build/proto/bobrects.inc,
; appended to this file by the Makefile's benchrects step), cycling through the frames. Per
; rectangle: HMMM restore from page 2 (x and width rounded out to whole bytes), then LMMM TIMP draw
; from page 1. NBOB thugs per round, ROUNDS rounds; VBLs (JIFFY) at res (0CF00h), res+2 = 0AAh
; when done.
; Run from BASIC: SCREEN 5,2 with 24 hardware sprites shown, DEFUSR=&HD000:A=USR(0).
JIFFY:  equ 0FC9Eh
NBOB:   equ 4
ROUNDS: equ 50
res:    equ 0CF00h
        org 0D000h
start:
        call waitce
        ld hl,(JIFFY)
        ld (t0),hl
        ld b,ROUNDS
round:
        push bc
        ld c,0
        ld b,NBOB
bob:
        push bc
        ld a,c
        ld (curx),a
        ld a,(fidx)
        inc a
        cp NFRAMES
        jr c,fok
        xor a
fok:
        ld (fidx),a
        add a,a
        ld e,a
        ld d,0
        ld hl,frames
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld b,(hl)
        inc hl
rect:
        push bc
        ld a,(hl)
        ld (rx),a
        inc hl
        ld a,(hl)
        ld (ry),a
        inc hl
        ld a,(hl)
        ld (rw),a
        inc hl
        ld a,(hl)
        ld (rh),a
        inc hl
        push hl
        ld a,(rx)
        and 0FEh
        ld e,a
        ld (chmmm),a
        ld a,(curx)
        add a,e
        ld (chmmm+4),a
        ld a,(ry)
        ld (chmmm+2),a
        add a,100
        ld (chmmm+6),a
        ld a,(rx)
        ld d,a
        ld a,(rw)
        add a,d
        inc a
        and 0FEh
        sub e
        ld (chmmm+8),a
        ld a,(rh)
        ld (chmmm+10),a
        ld hl,chmmm
        call vdpcmd
        ld a,(rx)
        ld e,a
        ld (clmmm),a
        ld a,(curx)
        add a,e
        ld (clmmm+4),a
        ld a,(ry)
        ld (clmmm+2),a
        add a,100
        ld (clmmm+6),a
        ld a,(rw)
        ld (clmmm+8),a
        ld a,(rh)
        ld (clmmm+10),a
        ld hl,clmmm
        call vdpcmd
        pop hl
        pop bc
        dec b
        jp nz,rect
        pop bc
        ld a,c
        add a,40
        ld c,a
        dec b
        jp nz,bob
        pop bc
        dec b
        jp nz,round
        call waitce
        ld hl,(JIFFY)
        ld de,(t0)
        or a
        sbc hl,de
        ld (res),hl
        ld a,0AAh
        ld (res+2),a
        ret
vdpcmd:
        call waitce
        di
        ld a,32
        out (099h),a
        ld a,091h
        out (099h),a
        ld bc,0F9Bh
        otir
        ei
        ret
waitce:
        di
        ld a,2
        out (099h),a
        ld a,08Fh
        out (099h),a
        in a,(099h)
        ld b,a
        xor a
        out (099h),a
        ld a,08Fh
        out (099h),a
        ei
        bit 0,b
        jr nz,waitce
        ret
chmmm:  db 0,0, 0,2, 0,0, 0,0, 0,0, 0,0, 0, 0, 0D0h
clmmm:  db 0,0, 0,1, 0,0, 0,0, 0,0, 0,0, 0, 0, 098h
curx:   db 0
fidx:   db 0
rx:     db 0
ry:     db 0
rw:     db 0
rh:     db 0
t0:     dw 0
