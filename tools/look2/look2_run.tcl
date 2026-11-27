# LOOK2's driver (tools/gate/cheat.tcl's way, without gate.tcl): the game started on a fresh machine with random
# power-on RAM, F5 tapped in play and in the bonus rounds until map TARGET is in play; there right held (no fire) for
# WALK s with a dump every DT s (rg_dump: VRAM, the VDP's registers and palette, RAM) and a line each in OUT/log.txt.
foreach a [after info] {after cancel $a}
foreach b [debug list_bp] {catch {debug remove_bp [lindex $b 0]}}
proc L {n} { return $::rg_label($n) }
proc B {n} { debug read memory [L $n] }
proc l2_inplay {m} { expr {[B st_map] == $m && [B flow] == 0 && [B t_run] == 1} }
proc l2_f5 {} { keymatrixdown 7 0x02; after time 0.15 {keymatrixup 7 0x02} }
proc l2_run {seed target out walk dt} {
    rg_ram_random $seed
    rg_keys {6.0 A 6.3 -}
    set ::l2_done 0
    set ::l2 [dict create target $target out $out walk $walk dt $dt tb 0]
    set ::l2_f [open $out/log.txt w]
    after time 1.0 l2_poll
}
proc l2_poll {} {
    set now [machine_info time]
    set t [dict get $::l2 target]
    if {[l2_inplay $t]} {
        puts $::l2_f "[format %.2f $now] map $t in play"; flush $::l2_f
        l2_walk; return
    }
    set m [B st_map]
    if {$now >= [dict get $::l2 tb] && ($m == 255 || ($m != 0 && [l2_inplay $m]))} {
        puts $::l2_f "[format %.2f $now] F5 on map $m round [B st_round]"; flush $::l2_f
        l2_f5; dict set ::l2 tb [expr {$now + 3.0}]
    }
    if {$now > 400} { puts $::l2_f "TIMEOUT"; close $::l2_f; set ::l2_done 1; return }
    after time 0.1 l2_poll
}
proc l2_walk {} {
    rg_press R
    set dt [dict get $::l2 dt]; set n [expr {int([dict get $::l2 walk] / $dt)}]
    for {set i 0} {$i < $n} {incr i} { after time [expr {0.5 + $i * $dt}] [list l2_dump $i] }
    after time [expr {0.7 + $n * $dt}] {rg_press -; puts $::l2_f "END"; close $::l2_f; set ::l2_done 1}
}
proc l2_dump {i} {
    rg_dump [format "%s/d%03d" [dict get $::l2 out] $i]
    puts $::l2_f "[format %.2f [machine_info time]] dump $i map [B st_map] energy [B r_energy]"; flush $::l2_f
}
