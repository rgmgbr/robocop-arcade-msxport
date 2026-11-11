# The attract's demo of the port's own (docs/PORT_PLAN.md, test62): run through MSX-AI msx_local_cmd,
#   source tools/openmsx_game.tcl; rg_labels build/rom/<rom>.labels; set ::ds_out <file>;
#   source tools/openmsx_demo.tcl; rg_fresh Panasonic_FS-A1GT <rom> searchrun
# then poll ::ds_done (about 10 minutes); <file> gets the inputs of ticks 2-1025 (tick 1: walking right
# shooting, 24) and <file>.log each chunk's choice. From the demo's start, every 16 ticks each of
# seven actions (walking right, standing, crouching, aiming up, up-right, left, all with the attack
# tapped every 4 ticks, and a jump) is tried from a savestate for 16 ticks and 16 more of walking on;
# kept: the fewest hits (robo_loss calls) and knock-backs (state 4) nearest the arcade demo's pace (x
# from 416 to 1180 in 1,024 ticks), a jump at a small cost. The inputs are poked over x_demo_in's at
# tk_robo (msx/frame.asm). tools/demo_port.txt = 24, then the first 1,023 values of <file>.
# A demo for the port: from the demo's first tick, every 16 ticks each candidate action is tried from
# a savestate for 16 ticks plus 16 of the default (walk right shooting); the best (hits, knock-backs,
# progress) is kept. The per-tick inputs go to demo_port.txt.
proc ds_addr {} {
  foreach n {joy joy_new r_state rx demo tk_robo robo_loss} { set ::A_$n $::rg_label($n) }
}
set ::CH 16; set ::LA 16; set ::TOTAL 1024; set ::NC 7
set ::lg [open $::ds_out.log w]
proc lgp {msg} { puts $::lg $msg; flush $::lg }
proc tap {i} { expr {($i % 4) < 2 ? 0x10 : 0} }
proc pat {c i} {
  switch $c {
    0 {return [expr {0x08 | [tap $i]}]}
    1 {return [tap $i]}
    2 {return [expr {0x02 | [tap $i]}]}
    3 {return [expr {0x01 | [tap $i]}]}
    4 {return [expr {0x09 | [tap $i]}]}
    5 {return [expr {0x04 | [tap $i]}]}
    6 {return [expr {0x08 | ($i % 16 < 2 ? 0x20 : 0) | [tap $i]}]}
  }
}
set ::ti 0; set ::prev 0; set ::plan {}; set ::plan_base 0; set ::stop_at 1; set ::hits 0; set ::knocks 0
set ::rec {}; set ::brk_time -1; set ::ds_mode start; set ::chosen {}; set ::ds_done 0
proc tick_bp {} {
  set now [machine_info time]
  if {$now == $::brk_time} return
  incr ::ti
  set k [expr {$::ti - $::plan_base - 1}]
  if {$k >= 0 && $k < [llength $::plan]} { set held [lindex $::plan $k] } else { set held [pat 0 $::ti] }
  poke $::A_joy $held
  poke $::A_joy_new [expr {$held & ~$::prev & 0xff}]
  set ::prev $held
  if {$::ti == $::stop_at} { set ::brk_time $now; debug break; after realtime 0 step_done }
}
proc start_chunk {} {
  savestate dc
  set ::dc_ti $::ti; set ::dc_prev $::prev
  set ::scores {}; set ::ci 0
  eval_cand
}
proc go {} { if {[catch {debug cont}]} { set ::pause off } }
proc run_plan {c n mode} {
  loadstate dc
  set ::ti $::dc_ti; set ::prev $::dc_prev; set ::plan_base $::dc_ti; set ::plan {}
  for {set i 1} {$i <= $::CH} {incr i} { lappend ::plan [pat $c [expr {$::dc_ti + $i}]] }
  for {set i 1} {$i <= $n} {incr i} { lappend ::plan [pat 0 [expr {$::dc_ti + $::CH + $i}]] }
  set ::stop_at [expr {$::dc_ti + $::CH + $n}]
  set ::hits 0; set ::knocks 0; set ::rx0 [peek16 $::A_rx]
  set ::ds_mode $mode
  set ::brk_time [machine_info time]
  go
}
proc eval_cand {} { run_plan $::ci $::LA eval }
proc step_done {} {
  switch $::ds_mode {
    start { start_chunk }
    eval {
      set tgt [expr {416 + (1180 - 416) * $::ti / 1024}]
      set s [expr {-60*$::hits - 250*$::knocks - abs([peek16 $::A_rx] - $tgt) - ($::ci == 6 ? 15 : 0)}]
      lappend ::scores $s
      incr ::ci
      if {$::ci < $::NC} { eval_cand } else { commit }
    }
    commit {
      lgp "tick $::dc_ti cand $::best scores $::scores hits $::hits knocks $::knocks rx [peek16 $::A_rx]"
      if {$::ti >= $::TOTAL} { finish } else { start_chunk }
    }
  }
}
proc commit {} {
  set best 0; set bs [lindex $::scores 0]
  for {set c 1} {$c < $::NC} {incr c} { if {[lindex $::scores $c] > $bs} { set bs [lindex $::scores $c]; set best $c } }
  set ::best $best
  run_plan $best 0 commit
  foreach h $::plan { lappend ::rec $h }
}
proc finish {} {
  set f [open $::ds_out w]
  puts $f [join $::rec " "]
  close $f
  set ::ds_done 1
  set ::pause on
}
proc loss_bp {} { incr ::hits }
proc rs_wp {} { if {$::wp_last_value == 4} { incr ::knocks } }
proc searchrun {} {
  ds_addr
  debug set_bp $::A_tk_robo "\[peek 0x4010\] == 82 && \[peek $::A_demo\] == 1" tick_bp
  debug set_bp $::A_robo_loss "\[peek 0x4010\] == 82 && \[peek $::A_demo\] == 1" loss_bp
  debug set_watchpoint write_mem $::A_r_state "\[peek $::A_demo\] == 1" rs_wp
}
