; msx/kid27.inc (F12c15): map 7's $27 and $28 state (msx/kid27.asm in FAR22, msx/kid27e.asm in FAR29)
K7SL:      equ tc_slot+K7SL_OFF ; (F12c4) $27's slot (msx/ram.inc; a name of map 7's only: tools/ramlint.py --m7)
KID:       equ K7SL+K7SL_LEN   ; (F12c4) after $27's slot K7SL (msx/ram.inc), tc_slot+448; (F12c3) past map 7's 412 tiles' entries (tools/ramlint.py, the regenerated conversion)
                               ; and below the cages' statistics (msx/cagevdp.asm CG_ST, +492): no tile's entry, so the
                               ; cache never writes it. F12c2's home, E5_END (+104 to +123), was the entries of tiles
                               ; 104-123 from the boss point (k7_init) to $25's spawn (e7_hold): ramlint's 20 bytes
k7_xf:     equ KID             ; $27's x: its fraction, then the word (+$02: world x, his feet)
k7_x:      equ KID+1
k7_act:    equ KID+3           ; his action 0-8 (+$18)
k7_f:      equ KID+4           ; his frame 1-4 (+$12)
k7_an:     equ KID+5           ; ticks to his walk's next frame
k7_tk:     equ KID+6           ; word: the action's ticks (+$1A)
k7_tg:     equ KID+8           ; his +$27: 0 (actions 1-3), 4 (gravity, no target), 5 (a target: action 8)
k7_face:   equ KID+9           ; 1: he faces left (+$14)
k7_new:    equ KID+10          ; 1: the action's first tick to come
k7_n:      equ KID+11          ; action 5's ticks left
k8_xf:     equ KID+12          ; $28's x: its fraction, then the word
k8_x:      equ KID+13
k8_f:      equ KID+15          ; his frame 5-6 (held)
k8_an:     equ KID+16          ; ticks to his next held frame
k8_sh:     equ KID+17          ; his +$27: 1 the shield (stops RoboCop's shots), 0 open
k7_dx:     equ KID+18          ; word: this tick's x speed (8.8, signed), $28's too from action 2 on
k7_end:    equ KID+20          ; (F12c15) the end's state once $27 is gone: t02_maps' $FFB235 (1 to 6), 0 before
k8_c:      equ KID+21          ; (F12c15) $28's walk count (+$1C: v28_walk's, his held count's when $27 went)
k8_fc:     equ KID+22          ; (F12c15) $28's facing (+$14): 1 left (t02_map7's sub-state 6, v28_walk)
k8_st:     equ KID+23          ; (F12c15) 1: he stopped (+$47, end7_rescue)
k7_v6:     equ KID+24          ; (F12c16) word: clr_vt at end state 6's first tick (the dialogue's time from it)
k7_s4b:    equ KID+26          ; (F12c16) 1: state 6's sound $4B sent
t7_td:     equ KID+27          ; (F12c17) talk7's steps done (talk_type's calls: msx/kid27e.asm t7_step)
t7_p:      equ KID+28          ;   word: its script's next byte (tools/msxtalk.py talk7.inc t7_script)
t7_x:      equ KID+30          ;   the cursor's cell: its display x
t7_y:      equ KID+31          ;   and display line
t7_h:      equ KID+32          ;   the hold's calls left (FFFE, FFFD), 0 none
t7_k:      equ KID+33          ;   nonzero: FFFD's hold (the end after it)
t7_s:      equ KID+34          ;   the line's sound, sent with its first character (talk_type's $FFBD9E)
t7_r23:    equ KID+35          ;   at the first call: the page line of display line 0 (nx_r23)
t7_ox:     equ KID+36          ;   and the page x of display x 0
KID_END:   equ KID+37
        if KID_END > tc_slot+492
        error "msx/kid27.asm: its state over the cages' statistics (msx/cagevdp.asm CG_ST, tc_slot+492)"
        endif
K7_X0:     equ 736             ; their records' x (spawn list records 73-75)
K7_Y:      equ 479             ; and y
K8_PH:     equ 4               ; (V run6) $28's next frame 3 ticks after the boss point's tick (frame 1472: 1478's)
