-- The pilot of map 1's reference walk (tools/mamewalk.lua's MAMEWALK_PILOT; the map 1 fidelity step,
-- build/archive/m2/m1fid). Map 1 is one flat street (y 480) to the boss point (camera 1536), where
-- ED-209 comes.
--
-- The walk right shooting: a cycle of right 3 ticks, right + attack 2, crouch 1, crouch + attack 2 (a
-- new press each: the standing one shoots, the crouched one shoots low or punches the crate in reach).
-- A gunman up high ($02, alive, above y 420) within 96 px ahead or behind: he walks under him and
-- shoots straight up (up, up + attack, a new press every 4 ticks) until the gunman dies, so the two
-- $E1 records (x 1615 and 1663) are killed and their replacements seen. At the boss point he stands
-- and shoots right (attack 2 ticks of 4, standing; every third press crouched) until the map ends.
-- Run (the map 1 fidelity step's reference, build/m2/m1fid/walk/m1n): make walk WALK=m1n WALKROUND=1
-- WALKPOKE=energy,clock WALKDIFF=normal WALKTICKS=9000 WALKSNAP=0 WALKPILOT=tools/mamewalk_map1.lua
-- (from a worktree, with WALKOUT, WALKSET and WALKPROG at the main checkout's).
-- Stopped 8 ticks by something ahead (a crate: he presses right and does not move), the cycle for 16
-- ticks: its crouched presses punch what stops him. MAMEWALK_M1UP=0: no shots up (the gunmen are left
-- alone).
local up_on = os.getenv("MAMEWALK_M1UP") ~= "0"
local note = print
local boss_tick
local target_slot
local last_x, stuck, unstick = nil, 0, 0

local function cycle(tick, go)
  local ph = tick % 8
  if ph < 3 then return go elseif ph < 5 then return go .. "A" elseif ph < 6 then return "D" else return "DA" end
end

local function gunman(s)
  if target_slot then
    for _, o in ipairs(s.objs) do
      if o.slot == target_slot and o.type == 2 and o.dying == 0 then return o end
    end
    target_slot = nil
  end
  local best, bd
  for _, o in ipairs(s.objs) do
    if o.type == 2 and o.dying == 0 and o.y < 420 and (o.hit & 0x0b) ~= 0 then
      local d = math.abs(o.x - s.x)
      if d <= 96 and (not bd or d < bd) then best, bd = o, d end
    end
  end
  if best then
    target_slot = best.slot
    note(string.format("pilot: gunman slot %d at (%d, %d), tick %d, RoboCop x %d", best.slot, best.x, best.y,
      s.tick, s.x))
  end
  return best
end

return function(s, mem)
  local t = s.tick + 1
  if not boss_tick and s.boss_point ~= 0 then
    boss_tick = s.tick
    note(string.format("pilot: the boss point at tick %d (%d, %d), camera %d", s.tick, s.x, s.y, s.cam_x))
  end
  if last_x and s.x == last_x and s.state == 0 then stuck = stuck + 1 else stuck = 0 end
  last_x = s.x
  if s.state ~= 0 then return "-" end
  if stuck >= 8 and unstick == 0 and not boss_tick then
    unstick = 16
    note(string.format("pilot: stopped at x %d, tick %d: the cycle", s.x, s.tick))
  end
  if unstick > 0 then
    unstick = unstick - 1
    return cycle(t, "R")
  end
  if boss_tick then
    if s.aim >= 4 then return "R" end
    local ph = t % 12
    if ph == 8 or ph == 9 then return "DA" end
    if ph == 10 or ph == 11 then return "D" end
    return (t % 4 < 2) and "A" or "-"
  end
  local g = up_on and gunman(s)
  if g then
    local dx = g.x - s.x
    if dx > 6 then return "R" elseif dx < -6 then return "L" end
    return (t % 4 < 2) and "UA" or "U"
  end
  return cycle(t, "R")
end
