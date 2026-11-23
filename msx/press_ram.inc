; msx/press_ram.inc (F7t3c): map 4's presses' VDP state, shared by msx/pressvdp.asm (FAR5: the job's steps)
; and msx/press16.asm (FAR16: what a press wants, the bands)
PMS:       equ LF_RAM+80       ; C150h: the presses' state (5 bytes each) in the lifts' slots 5-6, free in map 4
PMB:       equ LF_RAM+90       ; C15Ah: the band: +0 its first line (word), +2 its lines (1-32), +3 its first and +4
                               ;   its last tile column (0-4), +5 the step's phase, +6 and +7 the phase's counters
PMJ:       equ LF_RAM+14       ; C10Eh (lift slot 1; map 4 has one lift): the job: +0 the press (0, 1), +1 the y
                               ;   (word), +3 its parts (bit 0 the moving part, bit 1 the posts' cells), +4 its kind,
                               ;   +5 and +6 its first and last columns, +7 the rows to sweep (word), +9 the columns
                               ;   and +10 the rows (word) drawn at its end, +12 its cursor, +13 (F7t3c) vbl_count at the last job's end
PM_BMS:    equ LF_RAM+51       ; C133h (F7t3e): the crates' explosion's job step a press's first job took ed_job from (0:
                               ;   none), bit 7 set once a band went into its cache (msx/pressvdp.asm pm_tick, pm_bmc,
                               ;   pm_bmr); between r_gh and the magnets' slots, cleared by x_lift_init
PM_CP:     equ LF_RAM+119      ; C177h (F7t3j): bit 0 a band of the job on the pages, bit 1 a press-0 job not to drop
                               ;   (msx/pressvdp.asm pm_pree); after LVD+20, before H_BLK; x_lift_init clears it
