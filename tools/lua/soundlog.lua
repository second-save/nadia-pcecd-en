-- soundlog.lua: warp.lua plus OUT/sound.txt: frame, BIOS entry (12 = CD_PLAY, 33..3F = ADPCM), zero page $F8-$FF at every call; "cd" = sector where CD audio starts.
dofile(os.getenv("PWD") .. "/tools/lua/warp.lua")
local m, f = emu.memType.pceMemory, 0
local out = io.open(os.getenv("TM2_OUT") .. "/sound.txt", "w")
local last = 0
emu.addEventCallback(function()
  f = f + 1
  local s = emu.getState()["cdrom.audioPlayer.currentSector"] or 0
  if s ~= last and (s < last or s > last + 3) then out:write(f, " cd ", s, "\n") end  -- where CD audio starts or jumps
  last = s
end, emu.eventType.endFrame)
for _, e in ipairs({ 0x12, 0x33, 0x36, 0x3C, 0x3F }) do
  emu.addMemoryCallback(function()
    local t = {}
    for a = 0x20F8, 0x20FF do t[#t + 1] = string.format("%02X", emu.read(a, m)) end
    out:write(f, string.format(" %02X ", e), table.concat(t, " "), "\n"); out:flush()
  end, emu.callbackType.exec, 0xE000 + e, 0xE000 + e)
end
