# M6c2e's additions to tools/m6c2c/c2.tcl (sourced after it): each poll's state ends with the job's lab counts (msx/boss6.asm
# b6_np, b6_nl, b6_nt at B6N + 20, + 22, + 24 = tc_tile + 122, + 124, + 126: the polls with the VDP busy, the loader's
# calls in them, the feed calls), so tools/m6c2e/pace.py can split the fight's time.
catch {rename c2_state0 {}}
rename c2_state c2_state0
proc c2_state {} {
    set t $::rg_label(tc_tile)
    return "[c2_state0] pr [f_w [expr {$t+122}]] [f_w [expr {$t+124}]] [f_w [expr {$t+126}]]"
}
