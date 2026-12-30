-- packlog.lua: warp.lua plus OUT/packs.txt: every tile unpacking ($71AB): frame, descriptor address, bank/addr/size, VRAM address
dofile(os.getenv("PWD") .. "/tools/lua/warp.lua")
local M, f = emu.memType.pceMemory, 0
local h = io.open(os.getenv("TM2_OUT") .. "/packs.txt", "w")
emu.addEventCallback(function() f = f + 1 end, emu.eventType.endFrame)
emu.addMemoryCallback(function()
  local function b(a) return emu.read(a, M) end
  local d = b(0x20F8) + 256 * b(0x20F9)
  h:write(string.format("%d desc %04X: %02X %02X%02X size %02X%02X vram %02X%02X\n", f, d, b(d), b(d + 2), b(d + 1), b(d + 4), b(d + 3), b(0x20FB), b(0x20FA)))
  h:flush()
end, emu.callbackType.exec, 0x71AB, 0x71AB)
