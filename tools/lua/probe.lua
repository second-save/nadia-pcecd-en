-- probe.lua: printer log. Every glyph fetch (EX_GETFNT $E060, called from the resident printer at $B09A) and every
-- disc read ($E009 / $E033) goes to OUT/probe.txt. Loaded after boot.lua through PROBE=1 in run_emu.sh.
local OUT = os.getenv("TM2_OUT") or "work/emu"
local f = io.open(OUT .. "/probe.txt", "w")
local m = emu.memType.pceMemory
local frame = 0
emu.addEventCallback(function() frame = frame + 1 end, emu.eventType.endFrame)
local function rd(a) return emu.read(a, m) end
local function ret()
  local sp = 0x2100 + emu.getState()["cpu.sp"]
  return rd(sp + 1) + 256 * rd(sp + 2) - 2
end
emu.addMemoryCallback(function()
  f:write(string.format("f%d READ from %04X rec %02X%02X%02X len %02X%02X dst %02X:%02X%02X\n", frame, ret(),
    rd(0x20FC), rd(0x20FD), rd(0x20FE), rd(0x20F9), rd(0x20F8), rd(0x20FF), rd(0x20FB), rd(0x20FA)))
  f:flush()
end, emu.callbackType.exec, 0xE009, 0xE009)
emu.addMemoryCallback(function()
  f:write(string.format("f%d GLYPH from %04X %02X%02X src %02X%02X bank %02X x%02X y%02X w%02X\n", frame, ret(),
    rd(0x20F9), rd(0x20F8), rd(0x20A1), rd(0x20A0), rd(0x7ECB), rd(0x2043), rd(0x2044), rd(0x2041)))
  f:flush()
end, emu.callbackType.exec, 0xE060, 0xE060)
