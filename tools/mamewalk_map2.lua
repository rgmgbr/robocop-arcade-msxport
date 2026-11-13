-- The pilot of map 2's reference walks (tools/mamewalk.lua's MAMEWALK_PILOT; `make walk2`).
-- Map 2's way: right on the upper floor (y 480) to the drop at x 995, where he lands on a ledge
-- (y 560) that ends at a wall; left off it and down to the lower floor (y 736); right to the map's
-- end (the camera at x 1280: the boss point), where the van comes.
--
-- MAMEWALK_M2 picks the walk:
--   shoot   the walk right shooting: a cycle of right 3 ticks, right + attack 2, crouch 1, crouch +
--           attack 2 (a new press each: the standing one shoots, or punches the bars and the upper
--           crates; the crouched one punches the lower crates, his fist's box being the crouched one
--           from the tick before); at the boss point he stands, and the walk ends MAMEWALK_M2AFTER
--           ticks later (default 150: the tune's fade, the van's coming)
--   quiet   the same way with no shot, so the enemies live long: when something stops him he
--           presses attack only while his fist is on it ($FFB3C6 bit 2: the press is then a punch),
--           standing, then crouched; it ends as shoot
--   clear   shoot's walk, then the van: at the boss point he steps back to x 1336, left of the van's
--           reach (it rocks between x 1446 and 1546, its body 80 px each side), and shoots its window
--           gunman from there (MAMEWALK_M2HOLD ticks after its coming: default 0) in jumps: the
--           window's box is 49 to 81 px above the floor and his standing shot flies 44 above it, so
--           he jumps and fires 4 and 12 ticks into the jump (his shot then 59 to 78 above the floor);
--           then he turns to the nearest passenger and shoots, to the map's clear.
--           MAMEWALK_M2STAND=1: no jump, standing shots at the van (they hit it only with weapon 1)
local mode = os.getenv("MAMEWALK_M2") or "shoot"
local after = tonumber(os.getenv("MAMEWALK_M2AFTER") or "150")
local hold = tonumber(os.getenv("MAMEWALK_M2HOLD") or "0")
local stand = os.getenv("MAMEWALK_M2STAND") == "1"
local STAND_X = 1336
local phase = "upper"          -- upper, ledge (left and down), lower, boss
local stuck, last_x = 0, nil
local boss_tick, van_tick
local back, forth = false, false
local jump_t
local punching = false
local note = print

local function cycle(tick, go)
  local ph = tick % 8
  if ph < 3 then return go elseif ph < 5 then return go .. "A" elseif ph < 6 then return "D" else return "DA" end
end

-- quiet's keys while he is stopped: 12 ticks; a punch standing at 2 and one crouched at 7, each only
-- when the fist's box is on something (the flag comes from the tick before)
local function punch_cycle(s, tick, go)
  local ph = tick % 12
  local close = (s.hits & 4) ~= 0
  if ph == 2 then return close and (go .. "A") or go end
  if ph == 7 then return close and "DA" or "D" end
  if ph >= 5 and ph <= 9 then return "D" end
  return go
end

-- the keys that turn him to a side and shoot: a tick of the side's key when he faces the other way
-- (his aim $FFB245 is 4 or more facing left), then attack 2 ticks of 4
local function shoot_at(s, t, right)
  local faces_right = s.aim < 4
  if faces_right ~= right then return right and "R" or "L" end
  return (t % 4 < 2) and "A" or "-"
end

local function fight(s, t)
  local van, target, best
  for _, o in ipairs(s.objs) do
    if o.type == 0x0c then van = o end
    -- the passengers (+$23 bit 1) still alive
    if (o.b23 & 2) ~= 0 and o.dying == 0 and o.type ~= 0x0e then
      local d = math.abs(o.x - s.x)
      if not best or d < best then target, best = o, d end
    end
  end
  if van and not van_tick then
    van_tick = s.tick
    note(string.format("pilot: the van at tick %d", s.tick))
  end
  local at_van = van and (van.hit & 0x0b) ~= 0 and s.tick - van_tick >= hold and not target
  if s.state == 1 and at_van and jump_t then                  -- in the air: the two shots of a jump
    local n = t - jump_t
    return (n == 4 or n == 12) and "A" or "-"
  end
  if s.state ~= 0 then return "-" end                         -- in the air, knocked back: no keys
  if target then return shoot_at(s, t, target.x >= s.x) end
  -- no passenger: his place left of the van, facing it
  if s.x > STAND_X + 10 then back = true elseif s.x <= STAND_X - 4 then back = false end
  if s.x < STAND_X - 16 then forth = true elseif s.x >= STAND_X - 6 then forth = false end
  if back then return "L" end
  if forth then return "R" end
  if at_van and stand then return shoot_at(s, t, true) end
  if at_van then
    if s.aim >= 4 then return "R" end
    if (s.joy & 0x20) ~= 0 then return "-" end                -- (the jump key up before its next press)
    jump_t = t
    return "J"
  end
  if s.aim >= 4 then return "R" end
  return "-"
end

return function(s, mem)
  local t = s.tick + 1
  if last_x and s.x == last_x then stuck = stuck + 1 else stuck = 0 end
  last_x = s.x
  if phase == "upper" and s.y >= 540 and s.state == 0 and stuck >= 12 then
    phase = "ledge"
    note(string.format("pilot: the ledge at tick %d (%d, %d)", s.tick, s.x, s.y))
  elseif phase == "ledge" and s.y >= 735 and s.state == 0 then
    phase = "lower"
    note(string.format("pilot: the lower floor at tick %d (%d, %d)", s.tick, s.x, s.y))
  elseif phase == "lower" and s.boss_point ~= 0 then
    phase, boss_tick = "boss", s.tick
    note(string.format("pilot: the boss point at tick %d (%d, %d), camera %d", s.tick, s.x, s.y, s.cam_x))
  end
  if phase == "boss" then
    if mode == "clear" then return fight(s, t) end
    if s.tick - boss_tick >= after then return "END" end
    return "-"
  end
  local go = (phase == "ledge") and "L" or "R"
  if mode == "quiet" then
    if stuck < 6 and not punching then return go end
    -- (the cycle goes on to its end once begun: crouched, he does not move either)
    punching = (t % 12) ~= 11
    return punch_cycle(s, t, go)
  end
  return cycle(t, go)
end
