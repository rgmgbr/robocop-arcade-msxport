; A simulated game frame (docs/MSX_FEASIBILITY.md, stage 4): what game rate RoboCop in hardware
; sprites, N thugs as silhouette-rectangle BOBs and the scroll leave, for a given logic load.
; Built by `make framesim` (z80asm), with build/proto/bobrects.inc (the thugs' real frames) and
; build/proto/framesim_sat.inc (RoboCop's 24 sprites) appended; loaded at 0D000h by Tcl and run
; from BASIC (SCREEN 5,2) with DEFUSR=&HD000:A=USR(0).
; Every game frame, capped at 30 Hz (2 VBLs):
;   - a command queue: per thug, per rectangle, an HMMM restore and an LMMM TIMP draw; the scroll's
;     work for each 16-px step (8 frames at 2 px a frame), spread over those frames (2, 2, 2, 1, 1,
;     1, 1, 1 chunks): a new tile column (11 HMMM 16x16) and, in MODE 0 (V9938), the page build
;     (11 HMMM 256x16 bands, about 22 KB);
;   - RoboCop: his 24 sprites' attributes (100 bytes) every frame, colours and patterns (1152 bytes)
;     every 4th frame, through port 98h;
;   - the logic: L units of about 1,000 Z80 T-states each; between units, and after them, the CPU
;     feeds the VDP the next queued command whenever it is idle.
; Sweep: N = 1..4 thugs x L = 0, 80, 160 units; FRAMES frames each. Results: the VBLs (JIFFY) of
; each run, 12 words at RES (N-major); RES+24 = 0AAh when done.
JIFFY:  equ 0FC9Eh
RES:    equ 0CF00h
MODE:   equ 0CF80h
QBUF:   equ 0A000h          ; below 0D000h: Disk BASIC machines keep their stack near 0E2C8h
SCRATCH: equ 0A800h
FRAMES: equ 60
        org 0D000h
start:
        ld hl,RES
        ld (resptr),hl
        ld a,1
        ld (nthugs),a
nloop:
        xor a
        ld (lidx),a
lloop:
        ld a,(lidx)
        ld e,a
        ld d,0
        ld hl,ltable
        add hl,de
        ld a,(hl)
        ld (lunits),a
        call runcfg
        ex de,hl
        ld hl,(resptr)
        ld (hl),e
        inc hl
        ld (hl),d
        inc hl
        ld (resptr),hl
        ld a,(lidx)
        inc a
        ld (lidx),a
        cp 3
        jp c,lloop
        ld a,(nthugs)
        inc a
        ld (nthugs),a
        cp 5
        jp c,nloop
        ld a,0AAh
        ld (RES+24),a
        ret
ltable: db 0,80,160

runcfg:
        call waitidle
        ld hl,(JIFFY)
        ld (t0),hl
        ld a,FRAMES
        ld (fleft),a
frame:
        ld hl,(JIFFY)
        ld (fstart),hl
        call buildq
        call sprup
        ld a,(lunits)
        ld (ucount),a
floop:
        ld a,(ucount)
        or a
        jr z,fnolog
        call logic
        ld hl,ucount
        dec (hl)
fnolog:
        call feed
        ld a,(ucount)
        ld b,a
        ld a,(qcount)
        or b
        jr nz,floop
        call waitidle
fwait:
        ld hl,(JIFFY)
        ld de,(fstart)
        or a
        sbc hl,de
        ld a,l
        cp 2
        jr c,fwait
        ld hl,fcount
        inc (hl)
        ld hl,fleft
        dec (hl)
        jp nz,frame
        ld hl,(JIFFY)
        ld de,(t0)
        or a
        sbc hl,de
        ret

logic:
        ld hl,SCRATCH
        ld b,24
lu:
        ld a,(hl)
        add a,b
        ld (hl),a
        inc hl
        djnz lu
        ret

feed:
        ld a,(qcount)
        or a
        ret z
        call readce
        bit 0,b
        ret nz
        ld hl,(qptr)
        di
        ld a,32
        out (099h),a
        ld a,091h
        out (099h),a
        ld bc,0F9Bh
        otir
        ei
        ld (qptr),hl
        ld hl,qcount
        dec (hl)
        ret
readce:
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
        ret
waitidle:
        call readce
        bit 0,b
        jr nz,waitidle
        ret

buildq:
        ld hl,QBUF
        ld (qptr),hl
        ld (wptr),hl
        xor a
        ld (qcount),a
        ld a,(fcount)
        ld (fsel),a
        ld a,(nthugs)
        ld b,a
        ld c,8
bqthug:
        push bc
        ld a,c
        ld (curx),a
        ld a,(fsel)
        inc a
        ld (fsel),a
bqmod:
        cp NFRAMES
        jr c,bqok
        sub NFRAMES
        jr bqmod
bqok:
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
bqrect:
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
        call putrest
        call putdraw
        pop hl
        pop bc
        dec b
        jp nz,bqrect
        pop bc
        ld a,c
        add a,60
        ld c,a
        dec b
        jp nz,bqthug
        ; the scroll's work for this 16-px step, spread over its 8 frames: chunks up to
        ; pacing[frame & 7] of the 11 (page build bands in MODE 0, tile column cells always)
        ld a,(fcount)
        and 7
        jr nz,bqpace
        xor a
        ld (pdone),a
        ld a,(fcount)
        and 7
bqpace:
        ld e,a
        ld d,0
        ld hl,pacing
        add hl,de
        ld a,(hl)
        ld (ptarget),a
bqchunk:
        ld a,(pdone)
        ld hl,ptarget
        cp (hl)
        ret nc
        ld c,a
        add a,a
        add a,a
        add a,a
        add a,a
        ld c,a
        ld a,(MODE)
        or a
        call z,putpage
        call putcol
        ld hl,pdone
        inc (hl)
        jr bqchunk
pacing: db 2,4,6,7,8,9,10,11

; append one 15-byte command block: SX, SY, DX, DY, NX, NY (words), CLR, ARG, CMD
; from the variables bsx..bcmd
putblk:
        ld hl,(wptr)
        ld de,bsx
        ex de,hl
        ld bc,15
        ldir
        ld (wptr),de
        ld hl,qcount
        inc (hl)
        ret

putrest:
        ld a,(rx)
        and 0FEh
        ld e,a
        ld (bsx),a
        xor a
        ld (bsx+1),a
        ld a,(ry)
        ld (bsy),a
        ld a,2
        ld (bsy+1),a
        ld a,(curx)
        add a,e
        ld (bdx),a
        xor a
        ld (bdx+1),a
        ld a,(ry)
        add a,100
        ld (bdy),a
        xor a
        ld (bdy+1),a
        ld a,(rx)
        ld d,a
        ld a,(rw)
        add a,d
        inc a
        and 0FEh
        sub e
        ld (bnx),a
        xor a
        ld (bnx+1),a
        ld a,(rh)
        ld (bny),a
        xor a
        ld (bny+1),a
        ld a,0D0h
        ld (bcmd),a
        jp putblk

putdraw:
        ld a,(rx)
        ld e,a
        ld (bsx),a
        xor a
        ld (bsx+1),a
        ld a,(ry)
        ld (bsy),a
        ld a,1
        ld (bsy+1),a
        ld a,(curx)
        add a,e
        ld (bdx),a
        ld a,(ry)
        add a,100
        ld (bdy),a
        ld a,(rw)
        ld (bnx),a
        ld a,(rh)
        ld (bny),a
        ld a,098h
        ld (bcmd),a
        jp putblk

; one page-build band (C = its first line): HMMM 256x16 from page 0 to page 1
putpage:
        push bc
        xor a
        ld (bsx),a
        ld (bsx+1),a
        ld (bdx),a
        ld (bdx+1),a
        ld (bnx),a
        ld (bsy+1),a
        ld (bny+1),a
        inc a
        ld (bnx+1),a
        ld (bdy+1),a
        ld a,16
        ld (bny),a
        ld a,c
        ld (bsy),a
        ld (bdy),a
        ld a,0D0h
        ld (bcmd),a
        call putblk
        pop bc
        ret

; one cell of the new tile column (C = its line): HMMM 16x16 from page 3 to x 240
putcol:
        xor a
        ld (bsx),a
        ld (bsx+1),a
        ld (bsy),a
        ld (bdx+1),a
        ld (bdy+1),a
        ld (bnx+1),a
        ld (bny+1),a
        ld a,3
        ld (bsy+1),a
        ld a,240
        ld (bdx),a
        ld a,16
        ld (bnx),a
        ld (bny),a
        ld a,c
        ld (bdy),a
        ld a,0D0h
        ld (bcmd),a
        jp putblk

; RoboCop's sprites: attributes every frame, colours + patterns every 4th frame
sprup:
        ld de,07600h
        ld hl,satdata
        ld b,100
        call vwrite
        ld a,(fcount)
        and 3
        ret nz
        ld de,07400h
        ld hl,0
        ld b,0
        call vwrite
        ld de,07500h
        ld hl,0
        ld b,128
        call vwrite
        ld de,07800h
        ld hl,0
        ld b,0
        call vwrite
        ld de,07900h
        ld hl,0
        ld b,0
        call vwrite
        ld de,07A00h
        ld hl,0
        ld b,0
        call vwrite
        ret
; DE = VRAM address (below 10000h), HL = source, B = bytes (0 = 256), through port 98h
vwrite:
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
        ld c,098h
        otir
        ei
        ret

resptr: dw 0
nthugs: db 0
lidx:   db 0
lunits: db 0
ucount: db 0
t0:     dw 0
fstart: dw 0
fleft:  db 0
fcount: db 0
fsel:   db 0
qptr:   dw 0
wptr:   dw 0
qcount: db 0
curx:   db 0
rx:     db 0
ry:     db 0
rw:     db 0
rh:     db 0
bsx:    dw 0
bsy:    dw 0
bdx:    dw 0
bdy:    dw 0
bnx:    dw 0
bny:    dw 0
bclr:   db 0
barg:   db 0
bcmd:   db 0
pdone:  db 0
ptarget: db 0
