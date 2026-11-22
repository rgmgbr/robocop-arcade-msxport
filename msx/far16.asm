; msx/far16.asm: the sixteenth far bank (FAR16_BANK: tools/mkrom.py's sixteenth --far; map 4's leftovers, F7t3b), mapped
; at A000h while its code runs. Its jump table first, in msx/equ.inc's order (mkrom checks it). Its callers, through
; msx/isr.asm fx_far: msx/pvload_far.asm x_w2pv19 (FAR19) at the map's start, the screen off and the VDP idle; (F7t3c)
; msx/pressvdp.asm (FAR5) each tick of map 4 with no VDP job, and at each band of a press's job.
; Nothing here maps A000h; the code ends below B800h (the MSX Pico+ rule).
        include "main_labels.inc"
        org FAR_AT
j_pm_load16: jp x_pm_load       ; map 4's presses' pictures into page 3 (msx/pressvdp.asm)
j_pm_need16: jp x_pm_need16     ; (F7t3c) what a press wants: NZ, a job (msx/press16.asm)
j_pm_band16: jp pm_band         ; (F7t3c) the press's job's next band: C, one; NC, none left (msx/press16.asm)
j_pm_bmc16:  jp x_pm_bmc16      ; (F7t3e) a band into the crates' explosion's cache: C, cmd_p's LMMM set (msx/press16.asm)
j_pm_bmr16:  jp x_pm_bmr16      ; (F7t3e) the crates' explosion's job step back at a press's job's end (msx/press16.asm)
        include "press_ram.inc"
        include "press16.asm"

x_pm_load:                      ; (map 4) tools/msxpress.py's presspic.inc at msx/equ.inc's PM_* places
        ld a,(st_map)
        cp 4
        ret nz
        ld hl,pm_plat
        ld de,PM_PY*128+PM_PX/2
        ld bc,32*256+20         ; (both halves: 32 rows of 20 bytes)
        call pml_rect
        ld de,PM_CY*128+PM_CX/2
        ld bc,23*256+8
        call pml_rect
        ld de,PM_OY*128+PM_OX/2 ; (three cells side by side: 16 rows of 24 bytes, from 3 x 16 rows of 8)
        ld b,3
pml1:
        push bc
        push de
        ld bc,16*256+8
        call pml_rect
        pop de
        ex de,hl
        ld bc,8
        add hl,bc
        ex de,hl
        pop bc
        djnz pml1
        ret
pml_rect:                       ; HL -> rows of C bytes, B rows, DE = the VRAM address (17 bits less its top: page
        push bc                 ;   3 is in its upper half): written row by row, 128 bytes apart
        push de
        ld a,d                  ; (A = the 16 KB block: page 3's lines are blocks 6-7)
        rlca
        rlca
        and 3
        add a,4
        ld b,a
        ld a,d
        and 03Fh
        ld d,a
        ex de,hl
        ld a,b
        call vram_ati           ; (HL = the address in the block)
        ex de,hl
        pop de
        pop bc
        push bc
        ld b,c
        ld c,VDP_DATA
        otir
        pop bc
        push hl
        ld hl,128
        add hl,de
        ex de,hl
        pop hl
        djnz pml_rect
        ret
        include "presspic.inc"
        if (PM_PY/128-(PM_PY+31)/128) | (PM_CY/128-(PM_CY+22)/128) | (PM_OY/128-(PM_OY+15)/128)
        error "msx/far16.asm: a press picture crosses a 16 KB block"
        endif
        if pm_pend-pm_plat-(32*20+23*8+3*16*8)
        error "msx/far16.asm: presspic.inc's size is not PM_*'s"
        endif
        if $ > 0B800h
        error "msx/far16.asm: code at B800h on (the MSX Pico+ rule)"
        endif
