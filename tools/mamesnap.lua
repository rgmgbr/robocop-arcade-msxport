-- Headless captures of the original (MAME autoboot script).
-- Saves a snapshot of the emulated screen at each frame listed in MAMESNAP_FRAMES
-- (comma-separated frame numbers, default "600") and exits after the last one.
-- Run through `make snap` (MAME's working directory is build/mame; snapshots land in its snap/).
local frames = {}
for n in string.gmatch(os.getenv("MAMESNAP_FRAMES") or "600", "%d+") do
  frames[#frames + 1] = tonumber(n)
end
table.sort(frames)
local want, last = {}, frames[#frames]
for _, n in ipairs(frames) do want[n] = true end

local count = 0
-- Global on purpose: a subscription held only by a local is garbage-collected after the script
-- returns, which silently removes the callback (MAME then runs until -seconds_to_run).
mamesnap_subscription = emu.add_machine_frame_notifier(function()
  count = count + 1
  if want[count] then manager.machine.video:snapshot() end
  if count >= last then manager.machine:exit() end
end)
