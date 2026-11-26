# M6c2b's measurement (sourced after tools/m6c1/c1.tcl): page 3's lines 768-959 compared tick by tick over the climb
# (each line's first and last changed byte and its count of ticks with a change), then at the walk's end the dumps
# (c1_save pre: VRAM, VDP registers, palette, RAM C000h-FFFFh), the per-line results (TAG_w3.txt) and TAG_DONE.
set ::w3_l0 768
set ::w3_n 192
proc w3_get {} { debug read_block VRAM [expr {$::w3_l0 * 128}] [expr {$::w3_n * 128}] }
rename m6_tick m6_tick_w3
proc m6_tick {} {
    m6_tick_w3
    if {![info exists ::w3_prev]} { set ::w3_prev [w3_get]; return }
    set c [w3_get]
    if {$c eq $::w3_prev} return
    for {set i 0} {$i < $::w3_n} {incr i} {
        set a [string range $::w3_prev [expr {$i*128}] [expr {$i*128+127}]]
        set b [string range $c [expr {$i*128}] [expr {$i*128+127}]]
        if {$a eq $b} continue
        set lo 128; set hi -1
        for {set k 0} {$k < 128} {incr k} { if {[string index $a $k] ne [string index $b $k]} { if {$k < $lo} {set lo $k}; set hi $k } }
        set l [expr {$::w3_l0 + $i}]
        if {![info exists ::w3_lo($l)]} { set ::w3_lo($l) $lo; set ::w3_hi($l) $hi; set ::w3_c($l) 0; set ::w3_t0($l) $::m6_tick }
        if {$lo < $::w3_lo($l)} { set ::w3_lo($l) $lo }
        if {$hi > $::w3_hi($l)} { set ::w3_hi($l) $hi }
        incr ::w3_c($l)
        set ::w3_t1($l) $::m6_tick
    }
    set ::w3_prev $c
}
proc c1_freeze {} {
    set r ""
    foreach k {1 2 8 9 23 25 26 27} { append r " R$k [debug read {VDP regs} $k]" }
    c1_log "freeze: [c1_state];$r tick $::m6_tick"
    c1_save pre
    set f [open [file join $::c1_out ${::m6_tag}_w3.txt] w]
    foreach l [lsort -integer [array names ::w3_lo]] { puts $f "$l x [expr {2*$::w3_lo($l)}]-[expr {2*$::w3_hi($l)+1}] ticks $::w3_c($l) first $::w3_t0($l) last $::w3_t1($l)" }
    close $f
    set f [open [file join $::c1_out ${::m6_tag}_DONE] w]; close $f
}
