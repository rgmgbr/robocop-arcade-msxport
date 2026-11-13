# tools/gate/queue.tcl: the gate's runs one after the other, and its standard job lists. Sourced by
# gate.tcl.
#
# gq_go NAME JOBS: checks the labels of every ROM the jobs name (an error at once when one is missing),
# then runs each job in turn. It returns at once: the runs go on by timers.
#   OUT/NAME_jobs.txt   the jobs, as given (report.py reads them: what was run, on what);
#   OUT/NAME_prog.txt   a line as each job ends: the seconds so far and its result line (gt_end);
#   OUT/NAME_res.txt    the result lines, written when all is done: the file to wait for
#                       (`until [ -f OUT/NAME_res.txt ]; do sleep 2; done`).
# A job that cannot start, whose machine fails, or that has not ended after GQ_TIMEOUT s of real time
# gets "TAG ERROR {why}" as its result and the queue goes on. A job:
#   {g ROM MACHINE TAG SCENE SEED END DUMPS [TLAT TLN [ROUND [EXTRA]]]}    gt_scene (gate.tcl)
#   {p1 ROM MACHINE TAG SEED}                                              p1_go (probes.tcl)
#   {tr ROM MACHINE TAG SCENE SEED END MODE [REC [ROUND [TDUMPS [KDUMPS]]]]}  tr_go (tr.tcl)
#   {ch ROM MACHINE TAG SEED}                                              ch_go (cheat.tcl)
#   {wt ROM MACHINE TAG}                                                   wt_go (probes.tcl)
set ::GQ_TIMEOUT 900

proc gq_go {name jobs} {
    set roms {}
    foreach job $jobs { if {[lsearch -exact $roms [lindex $job 1]] < 0} { lappend roms [lindex $job 1] } }
    foreach rom $roms { gt_labels $rom }
    set ::gq_name $name
    set ::gq_jobs $jobs
    set ::gq_res {}
    set ::gq_done 0
    set ::gq_t0 [clock seconds]
    file delete [gt_path ${name}_res.txt] [gt_path ${name}_prog.txt]
    gt_write ${name}_jobs.txt $jobs
    gq_line "start 0s [llength $jobs] jobs"
    gq_next
}
proc gq_line {text} {
    set f [open [gt_path ${::gq_name}_prog.txt] a]
    puts $f $text
    close $f
}
proc gq_next {} {
    if {![llength $::gq_jobs]} {
        gq_line "end [expr {[clock seconds] - $::gq_t0}]s"
        gt_write ${::gq_name}_res.txt $::gq_res
        set ::gq_done 1
        return
    }
    set job [lindex $::gq_jobs 0]
    set ::gq_jobs [lrange $::gq_jobs 1 end]
    set ::gq_tj [clock seconds]
    set ::gt_done 0
    set args [lassign $job kind]
    set go [dict create g gt_scene p1 p1_go tr tr_go ch ch_go wt wt_go]
    if {![dict exists $go $kind]} { gq_fail $job "no job kind $kind"; return }
    if {[catch {[dict get $go $kind] {*}$args} err]} { gq_fail $job $err; return }
    after realtime 0.2 [list gq_wait $job]
}
proc gq_wait {job} {
    if {$::gt_done} { gq_done1 $::gt_res; return }
    if {[info exists ::rg_error]} { gq_fail $job "machine: $::rg_error"; return }
    if {[clock seconds] - $::gq_tj > $::GQ_TIMEOUT} { gq_fail $job "no end after $::GQ_TIMEOUT s"; return }
    after realtime 0.2 [list gq_wait $job]
}
proc gq_fail {job why} {
    catch {gt_clean}
    set ::pause on
    gq_done1 "[lindex $job 3] ERROR {$why} checks=none"
}
proc gq_done1 {result} {
    lappend ::gq_res $result
    gq_line "[expr {[clock seconds] - $::gq_t0}]s $result"
    after realtime 0.3 gq_next
}

# --- the standard lists (gates89's scenes and seeds, kept since: the same game on every gate)
# The five machines: the tag's letter, openMSX's name, the seed of map 1's walk and of the light, the
# seed of the scenes of maps 2, 3 and 5.
set ::GT_MACH {
    e Gradiente_Expert20       11 5
    x Sony_HB-F1XDJ_128K_Lite  22 6
    g Panasonic_FS-A1GT        33 7
    c C-BIOS_MSX2              44 9
    p C-BIOS_MSX2+             55 8
}
proc gt_seq {from to step} {
    set l {}
    for {set t $from} {$t <= $to} {incr t $step} { lappend l $t }
    return $l
}
# gt_jobs LIST ROM [...]: a job list for gq_go. Tags are <machine letter>_<run>.
#   gate ROM       the gate (24 runs): map 1's walk to 130 s on the five machines (15 dumps at 12-96 s);
#                  maps 2 and 3 on the five and map 5 on the Expert and the HB-F1XDJ, each with its
#                  dumps and the raster timing log (map 2: to 63 s, dumps 48-62 s, the log from 24.5 s
#                  for 2,300 frames; map 3: to 82 s, 62-76 s, from 40 s for 2,400; map 5: to 92 s,
#                  60-90 s, from 52 s for 2,300); the police car's light on the five; the watchers'
#                  positive control on the Expert and the HB-F1XDJ (wt_go). Every scene run carries
#                  the holds probe over its play window (hp_on).
#   extra ROM      map 2 to its end without a shot, to 100 s, a dump a second at 55-99 s, five machines
#   probes ROM     the Expert's map 2 again with the VDP probe (31.0-31.5 s) and the starving probe
#                  (30-62 s)
#   cheat ROM      the cheat build's F5 chain on the Expert and the HB-F1XDJ
#   rec ROM        the same-logic records on the Expert and the HB-F1XDJ: map 1 (130 s), map 2 from
#                  round 2 (100 s), map 3 from round 5 (70 s), map 5 from round 7 (85 s): <l>_r<map>
#   play ROM NAME  their replays on ROM: tags <l>_<NAME><map>
proc gt_jobs {list rom args} {
    set jobs {}
    switch -- $list {
        gate {
            foreach {l m s1 s2} $::GT_MACH { lappend jobs [list g $rom $m ${l}_m1 m1 $s1 130 [gt_seq 12 96 6] 0 0 0 {hp_on 20 130}] }
            foreach {l m s1 s2} $::GT_MACH { lappend jobs [list g $rom $m ${l}_m2 m2 $s2 63 [gt_seq 48 62 2] 24.5 2300 0 {hp_on 30 63}] }
            foreach {l m s1 s2} $::GT_MACH { lappend jobs [list g $rom $m ${l}_m3 m3 $s2 82 [gt_seq 62 76 2] 40 2400 0 {hp_on 41 82}] }
            foreach {l m s1 s2} [lrange $::GT_MACH 0 7] { lappend jobs [list g $rom $m ${l}_m5 m5 $s2 92 [gt_seq 60 90 6] 52 2300 0 {hp_on 54 92}] }
            foreach {l m s1 s2} $::GT_MACH { lappend jobs [list p1 $rom $m ${l}_p1 $s1] }
            foreach {l m s1 s2} [lrange $::GT_MACH 0 7] { lappend jobs [list wt $rom $m ${l}_wt] }
        }
        extra {
            foreach {l m s1 s2} $::GT_MACH { lappend jobs [list g $rom $m ${l}_m2s m2s $s2 100 [gt_seq 55 99 1] 0 0 0 {hp_on 30 100}] }
        }
        probes {
            lappend jobs [list g $rom Gradiente_Expert20 e_m2v m2 5 63 {} 0 0 0 {vp_on 31.0 31.5}]
            lappend jobs [list g $rom Gradiente_Expert20 e_m2w m2 5 63 {} 0 0 0 {st_on 30 62}]
        }
        cheat {
            foreach {l m s1 s2} [lrange $::GT_MACH 0 7] { lappend jobs [list ch $rom $m ${l}_ch $s1] }
        }
        rec - play {
            foreach {l m s1 s2} [lrange $::GT_MACH 0 7] {
                foreach {map scene end round} {1 m1 130 0  2 m2kr 100 2  3 m3t 70 5  5 m5t 85 7} {
                    if {$list eq "rec"} {
                        lappend jobs [list tr $rom $m ${l}_r$map $scene $s2 $end rec "" $round]
                    } else {
                        lappend jobs [list tr $rom $m ${l}_[lindex $args 0]$map $scene $s2 $end play ${l}_r$map $round]
                    }
                }
            }
        }
        default { error "gate: no job list $list (gate, extra, probes, cheat, rec, play)" }
    }
    return $jobs
}
