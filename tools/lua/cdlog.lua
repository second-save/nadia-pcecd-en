-- cdlog.lua: OUT/cd.txt, one line per CD_PLAY ($E012): frame, start and end as MSF or track (zero page $F8-$FF).
-- Also warps like warp.lua when WARP is set, without answering prompts (use TM2_MASH for that).
local m, f, done = emu.memType.pceMemory, 0, false
local out = io.open(os.getenv("TM2_OUT") .. "/cd.txt", "w")
local map = tonumber(os.getenv("WARP") or "")
emu.addEventCallback(function() f = f + 1 end, emu.eventType.endFrame)
emu.addMemoryCallback(function()
  local t = {}
  for a = 0x20F8, 0x20FF do t[#t + 1] = string.format("%02X", emu.read(a, m)) end
  out:write(f, " ", table.concat(t, " "), "\n"); out:flush()
end, emu.callbackType.exec, 0xE012, 0xE012)
if map then
  emu.addMemoryCallback(function()
    if not done then emu.write(0x2000, map, m); done = true end
  end, emu.callbackType.exec, 0x6E23, 0x6E23)
end
