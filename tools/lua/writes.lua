-- writes.lua: OUT/writes.txt = every write to the CPU address range WATCH="3102-3112" (hex): frame, address, value, PC, A X Y,
-- return address. With part.lua when PART is set.
if os.getenv("PART") then dofile(os.getenv("LUADIR") .. "/part.lua") end
local lo, hi = os.getenv("WATCH"):match("(%x+)-(%x+)")
local m, f = emu.memType.pceMemory, 0
local out = io.open(os.getenv("TM2_OUT") .. "/writes.txt", "w")
emu.addEventCallback(function() f = f + 1 end, emu.eventType.endFrame)
emu.addMemoryCallback(function(addr, value)
  local s = emu.getState()
  local sp = s["cpu.sp"]
  out:write(string.format("f%d %04X=%02X pc %04X A%02X X%02X Y%02X ret %04X zp0 %02X%02X\n", f, addr, value, s["cpu.pc"], s["cpu.a"], s["cpu.x"],
    s["cpu.y"], emu.read(0x2100 + (sp + 1 & 255), m) | emu.read(0x2100 + (sp + 2 & 255), m) << 8, emu.read(0x2001, m), emu.read(0x2000, m)))
  out:flush()
end, emu.callbackType.write, tonumber(lo, 16), tonumber(hi, 16))
