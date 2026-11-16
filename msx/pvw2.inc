; msx/pvw2.inc (b4f): weapon 2's ten pictures for item D (msx/pvdp.asm), as pv_ktab's entries: its first row with
; pixels, its rows, its picture's x, its row 0's line - 768. Picture 2 k + s is aim k's (msx/solids.asm w2_kinds: 0
; across right, 1 across left, 2 up, 3 up-right, 4 up-left) sprite s + 1 (w2_tab's offsets, patterns, colour rows);
; D's kinds 15 and 14 are the shot's sprites 1 and 2 (rows of kind 80h, 90h: sprite 2's up picture has 16 rows, and
; kind 15 with 16 rows would make pv_slot's last byte FFh, none), drawn with the aim of pv_w2k. Page 3,
; map 2's rest past the second atlas's frames (docs/F5_DESIGN.md 6.8a): x 164-211 of 896-926 and x 146-161 of
; 912-925, beside D's caches 4-8. Included twice: after pv_ktab (FAR4: D's places) and in msx/solids.asm (FAR6: the
; upload, x_sd_w2pv), so both read the same bytes.
        db 9,7,180,143          ; across right, sprite 1: lines 920-926
        db 0,7,196,152          ; across right, sprite 2: lines 920-926 (its columns 0-2 where sprite 1 lies over
                                ;   them left out: the sprites' look with the shot's row first, x_sd_w2pv)
        db 9,7,146,135          ; across left, sprite 1: lines 912-918
        db 0,7,146,151          ; across left, sprite 2: lines 919-925 (likewise)
        db 1,15,164,143         ; up, sprite 1: lines 912-926
        db 0,16,164,128         ; up, sprite 2: lines 896-911
        db 4,12,180,124         ; up-right, sprite 1: lines 896-907
        db 0,12,180,140         ; up-right, sprite 2: lines 908-919
        db 4,12,196,124         ; up-left, sprite 1: lines 896-907
        db 0,12,196,140         ; up-left, sprite 2: lines 908-919
