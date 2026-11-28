-- tools/mame7shoot.lua (FIX35b, from the F12 dossier's m7boss.lua; run as it, M7_FAR=200, -seconds_to_run 110): RoboCop shoots $25's homing missiles; map 7
-- The stage byte is forced to 7 (tools/mamestagepal.lua's tap). M7_TP frames after play starts,
-- RoboCop is put on the top row (M7_X, M7_Y) and the camera follows him (6 px a frame up, then
-- right). His energy is NOT rewritten each frame: it is set back to 56 only below 24 (logged "refill").
-- Bot: right until camera x $200; then stand M7_FAR px left of $25 firing (missiles), after
-- M7_FARTICKS frames close in to M7_NEAR px (lobs); after $25: right to camera $300, then fire at
-- the kidnapper whenever he kneels (frame 4), a shot every 8 frames.
-- Out: log.txt (every 2nd frame: camera, RoboCop, states, objects $25-$28), sound.txt (requests),
-- snaps.txt + snap/robocop/NNNN.png + spr_NNNN.bin (sprite list at the last DMA) + pal_NNNN.bin.
local mem = manager.machine.devices[":maincpu"].spaces["program"]
local ports = manager.machine.ioport.ports
local TP = tonumber(os.getenv("M7_TP") or "40")
local TX = tonumber(os.getenv("M7_X") or "470")
local TY = tonumber(os.getenv("M7_Y") or "470")
local FAR = tonumber(os.getenv("M7_FAR") or "200")
local NEAR = tonumber(os.getenv("M7_NEAR") or "100")
local FARTICKS = tonumber(os.getenv("M7_FARTICKS") or "900")
local EVERY = tonumber(os.getenv("M7_SNAPEVERY") or "90")

local function field(name)
  for _, port in pairs(ports) do
    if port.fields[name] then return port.fields[name] end
  end
end
local inputs = {U = field("P1 Up"), D = field("P1 Down"), L = field("P1 Left"), R = field("P1 Right"),
                A = field("P1 Attack"), J = field("P1 Jump")}
local coin, start = field("Coin 1"), field("1 Player Start")

local frames, in_play, tp_done, fight0, ready = 0, nil, false, nil, nil
local lastcy, stall, forced = 0, 0, 0
local k25, k27, f27 = nil, nil, nil
m7_stage = mem:install_write_tap(0xffb218, 0xffb219, "m7_stage", function(offset, data, mask)
  if frames > 40 and (mask & 0xff00) ~= 0 and (data >> 8) == 1 then return (7 << 8) | (data & 0xff) end
end)
local shown = {}
m7_dma = mem:install_write_tap(0x30c012, 0x30c013, "m7_dma", function(offset, data, mask)
  for i = 0, 0x3ff do shown[i] = mem:read_u16(0xffc000 + 2 * i) end
end)
local nlob, lobat = 0, {}
local snd = assert(io.open("sound.txt", "w"))
m7_req = mem:install_write_tap(0xff8dd4, 0xff8dd5, "m7_req", function(offset, data, mask)
  if in_play and (mask & 0x00ff) ~= 0 then snd:write(string.format("%d req %02x\n", frames, data & 0xff))
    if (data & 0xff) == 0x14 and nlob < 3 then nlob = nlob + 1; lobat[frames + 6] = "lob" .. nlob .. "_6"; lobat[frames + 14] = "lob" .. nlob .. "_14" end
  end
end)

local log = assert(io.open("log.txt", "w"))
log:write("# frame camx camy robx roby b235 b3cd b3d1 b540 en | type:x,y,frame,action,energy,flags27,vis ...\n")
local snaplog = assert(io.open("snaps.txt", "w"))
local nsnap, pending = 0, {}
local function snap(label) pending[#pending + 1] = label end
local function take(label)
  manager.machine.video:snapshot()
  snaplog:write(string.format("%04d %d %s\n", nsnap, frames, label))
  local f = assert(io.open(string.format("spr_%04d.bin", nsnap), "wb"))
  for i = 0, 0x3ff do f:write(string.pack(">I2", shown[i] or 0)) end
  f:close()
  f = assert(io.open(string.format("pal_%04d.bin", nsnap), "wb"))
  for a = 0x310000, 0x3107ff, 2 do f:write(string.pack(">I2", mem:read_u16(a))) end
  f:close()
  nsnap = nsnap + 1
end

local function objs()
  local t = {}
  for i = 0, 29 do
    local b = 0xff8fc8 + 0x48 * i
    local ty = mem:read_u8(b)
    if ty ~= 0 then
      t[#t + 1] = {b = b, ty = ty, x = mem:read_u16(b + 2), y = mem:read_u16(b + 6), fr = mem:read_u8(b + 0x12),
        act = mem:read_u8(b + 0x18), en = mem:read_u8(b + 0x17), fl = mem:read_u8(b + 0x27),
        vis = mem:read_u8(b + 0x29), dy = mem:read_u8(b + 0x16)}
    end
  end
  return t
end

local last = {}
local fire = 0
local refills = 0
local snapat = {}
local deaths = 0
local seen = {}
local flog = assert(io.open("fight.txt", "w"))
flog:write("# frame rx ry b235 b240 en flash25c score push3c7 grace54f held | ty@base:x,y,fr,act,en,fl27,vis,dy16,fl2b ...\n")
m7_sub = emu.add_machine_frame_notifier(function()
  frames = frames + 1
  for _, l in ipairs(pending) do take(l) end
  pending = {}
  if snapat[frames] then snap(snapat[frames]); snapat[frames] = nil end
  if lobat[frames] then snap(lobat[frames]); lobat[frames] = nil end
  if coin then coin:set_value((frames >= 60 and frames < 66) and 1 or 0) end
  if start then start:set_value((frames >= 120 and frames < 126) and 1 or 0) end
  if not in_play and frames > 130 and mem:read_u8(0xffb218) == 7 and (mem:read_u8(0xff8000) & 2) ~= 0 then
    in_play = frames; snap("in_play")
  end
  if not in_play then return end
  local held = ""
  if not ready and mem:read_u16(0xff8f7e) == 1520 and mem:read_u16(0xffb23c) == 1760 then ready = frames end
  if not tp_done and ready and frames >= ready + TP then
    local cy = mem:read_u16(0xff8f7e)
    if cy > 256 then
      if cy == lastcy then stall = stall + 1 else stall = 0 end
      lastcy = cy
      if stall > 20 then mem:write_u16(0xff8f7e, math.max(256, cy - 6)); forced = forced + 1 end
      mem:write_u16(0xffb238, TX); mem:write_u16(0xffb23c, math.max(TY, cy + 40))
    else
      mem:write_u16(0xffb238, TX); mem:write_u16(0xffb23c, TY); tp_done = true; mem:write_u32(0xff8dcc, 0x10d50); snap("teleport_done_forced" .. forced)
    end
  end
  local st = mem:read_u8(0xffb235)
  local en = mem:read_u8(0xffb242)
  if st == 0 and en < 24 then mem:write_u8(0xffb242, 0x38); refills = refills + 1; flog:write(string.format("%d refill %d from %d\n", frames, refills, en)) end
  local camx, camy = mem:read_u16(0xff8f7c), mem:read_u16(0xff8f7e)
  local rx, ry = mem:read_u16(0xffb238), mem:read_u16(0xffb23c)
  local os_ = objs()
  local o25, best, bd = nil, nil, 1e9
  local parts = {}
  for _, o in ipairs(os_) do
    if o.ty == 0x25 then o25 = o end
    if o.ty == 0x26 and o.dy == 0 and o.en > 0 then
      local d = math.abs(o.x - rx) + math.abs(o.y - (ry - 40))
      if d < bd then best, bd = o, d end
    end
    if o.ty == 0x25 or o.ty == 0x26 or o.ty == 0x0e or o.ty == 0x07 then
      parts[#parts + 1] = string.format("%02x@%x:%d,%d,%d,%d,%d,%02x,%d,%d,%d", o.ty, o.b & 0xfff, o.x, o.y, o.fr, o.act, o.en,
        o.fl, o.vis, o.dy, mem:read_u8(o.b + 0x2b))
    end
    if o.ty == 0x26 then
      local k = o.b
      if o.dy ~= 0 and not seen[k] then
        seen[k] = true; deaths = deaths + 1
        if deaths <= 0 then
          local lab = string.format("m26die%02d_d%d_%d", deaths, o.x - rx, ry - o.y)
          snap(lab); snapat[frames + 2] = lab .. "_p2"; snapat[frames + 6] = lab .. "_p6"
        end
      elseif o.dy == 0 then seen[k] = nil end
    end
  end
  if tp_done and st == 0 then
    if camx < 0x200 then held = "R"
    elseif o25 then
      fight0 = fight0 or frames
      local dxm = best and (best.x - rx) or 9999
      local my = best and best.y or 0
      local dym = best and (ry - my) or 0
      if best and dxm >= 12 and dxm <= 140 and dym >= 30 and dym <= 160 then
        fire = fire + 1
        if fire % 6 < 3 then held = "URA" else held = "UR" end
      elseif best and math.abs(dxm) <= 30 and dym > 60 then
        fire = fire + 1
        if fire % 6 < 3 then held = "UA" else held = "U" end
      else
        if rx < o25.x - FAR - 8 then held = "R" elseif rx > o25.x - FAR + 8 then held = "L" end
        if held == "" then fire = fire + 1; if fire % 12 == 0 then held = "R" end end
      end
    end
  end
  for k, fl in pairs(inputs) do fl:set_value(held:find(k, 1, true) and 1 or 0) end
  if frames % 2 == 0 then
    local lp = {}
    local cd, d1, b540 = mem:read_u8(0xffb3cd), mem:read_u8(0xffb3d1), mem:read_u8(0xffb540)
    for _, o in ipairs(os_) do
      if o.ty >= 0x25 and o.ty <= 0x28 or o.ty == 0x0e then
        lp[#lp + 1] = string.format("%02x:%d,%d,%d,%d,%d,%02x,%d%s", o.ty, o.x, o.y, o.fr, o.act, o.en, o.fl, o.vis, o.dy ~= 0 and "D" or "")
      end
    end
    log:write(string.format("%d %d %d %d %d %d %d %d %02x %d | %s\n", frames, camx, camy, rx, ry, st, cd, d1, b540, en, table.concat(lp, " ")))
  end
  if fight0 then
    local sh = {}
    for i = 0, 9 do
      local a = 0xffb286 + 16 * i
      local fl = mem:read_u8(a)
      if (fl & 0x80) ~= 0 then
        sh[#sh + 1] = string.format("%d:%02x,%d,%d,%d,%d,%d,%d", i, fl, mem:read_u8(a + 1), mem:read_u16(a + 2), mem:read_u16(a + 6),
          mem:read_u8(a + 0xa), mem:read_u8(a + 0xc), mem:read_u8(a + 0xe))
      end
    end
    flog:write(string.format("S %d %d %d | %s\n", frames, mem:read_u8(0xffb240), mem:read_u8(0xffb244), table.concat(sh, " ")))
    flog:write(string.format("%d %d %d %d %d %d %d %08x %d %d %s | %s\n", frames, rx, ry, st, mem:read_u8(0xffb240), en,
      mem:read_u8(0xffb25c), mem:read_u32(0xffb214), mem:read_i8(0xffb3c7), mem:read_u8(0xffb54f), (held == "" and "-" or held) .. string.format("/a%d/m%d/s%d", mem:read_u8(0xffb245), mem:read_u8(0xffb244), (function() local n = 0; for i = 0, 9 do if (mem:read_u8(0xffb286 + 16 * i) & 0x80) ~= 0 then n = n + 1 end end; return n end)()),
      table.concat(parts, " ")))
    if (frames - fight0) % 300 == 0 then flog:flush() end
  end
end)

