; BOB benchmarks for the feasibility study (docs/MSX_FEASIBILITY.md, stage 4): an arcade thug is a
; 32x64-pixel BOB in SCREEN 5. Run from BASIC (SCREEN 5,2 with 24 hardware sprites shown) with
; DEFUSR=&HD000:A=USR(0). Each variant draws NBOB BOBs per round for ROUNDS rounds and stores the
; VBLs it took (JIFFY):
;   res+0  A: HMMM restore (page 2 -> page 0) + LMMM TIMP draw (page 1 -> page 0), VDP commands
;   res+2  B: the LMMM TIMP draw only
;   res+4  C: CPU upload of the 32x64 rectangle from RAM (VRAM address per row, OTIR of 16 bytes)
;   res+6  0AAh when done
; The VDP command wait polls S#2 with interrupts enabled between polls, so no VBL is lost.
JIFFY:  equ 0FC9Eh
NBOB:   equ 4
ROUNDS: equ 50
        org 0D000h
start:
        ld hl,fill
        call vdpcmd
        xor a
        ld (mode),a
        call bench
        ld (res),hl
        ld a,1
        ld (mode),a
        call bench
        ld (res+2),hl
        call benchc
        ld (res+4),hl
        ld a,0AAh
        ld (res+6),a
        ret
bench:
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
        ld (chmmm+4),a
        ld (clmmm+4),a
        ld a,(mode)
        or a
        jr nz,skiprest
        ld hl,chmmm
        call vdpcmd
skiprest:
        ld hl,clmmm
        call vdpcmd
        pop bc
        ld a,c
        add a,40
        ld c,a
        djnz bob
        pop bc
        djnz round
        call waitce
        ld hl,(JIFFY)
        ld de,(t0)
        or a
        sbc hl,de
        ret
benchc:
        ld hl,(JIFFY)
        ld (t0),hl
        ld b,ROUNDS
roundc:
        push bc
        ld de,100*128
        ld b,NBOB
bobc:
        push bc
        push de
        ld hl,0E000h
        call upload
        pop de
        ld hl,20
        add hl,de
        ex de,hl
        pop bc
        djnz bobc
        pop bc
        djnz roundc
        ld hl,(JIFFY)
        ld de,(t0)
        or a
        sbc hl,de
        ret
upload:
        ld b,64
urow:
        push bc
        di
        ld a,d
        rlca
        rlca
        and 3
        out (099h),a
        ld a,08Eh
        out (099h),a
        ld a,e
        out (099h),a
        ld a,d
        and 03Fh
        or 040h
        out (099h),a
        ld bc,01098h
        otir
        ei
        ex de,hl
        ld bc,128
        add hl,bc
        ex de,hl
        pop bc
        djnz urow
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
fill:   db 0,0,0,0, 0,0, 0,1, 32,0, 64,0, 077h, 0, 0C0h
chmmm:  db 0,0, 0,2, 0,0, 100,0, 32,0, 64,0, 0, 0, 0D0h
clmmm:  db 0,0, 0,1, 0,0, 100,0, 32,0, 64,0, 0, 0, 098h
mode:   db 0
t0:     dw 0
res:    dw 0,0,0
        db 0
