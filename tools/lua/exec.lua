-- exec.lua: warp.lua plus OUT/exec.txt: frame, address, A/X/Y, $F8/$F9, return address each time one of EX (hex, spaces) runs
dofile(os.getenv("PWD") .. "/tools/lua/warp.lua")
local f, h, M = 0, io.open(os.getenv("TM2_OUT") .. "/exec.txt", "w"), emu.memType.pceMemory
emu.addEventCallback(function() f = f + 1 end, emu.eventType.endFrame)
for a in os.getenv("EX"):gmatch("%x+") do
  local n = tonumber(a, 16)
  emu.addMemoryCallback(function()
    local s = emu.getState()
    local sp = 0x2100 + s["cpu.sp"]
    h:write(string.format("%d %04X a%02X x%02X y%02X f8:%02X%02X ret %04X  wins %02X %02X %02X\n", f, n, s["cpu.a"], s["cpu.x"], s["cpu.y"],
      emu.read(0x20F9, M), emu.read(0x20F8, M), emu.read(sp + 1, M) + 256 * emu.read(sp + 2, M) + 1, emu.read(0x2785, M), emu.read(0x2786, M), emu.read(0x2761, M)))
    h:flush()
  end, emu.callbackType.exec, n, n)
end
