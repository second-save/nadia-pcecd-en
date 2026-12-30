-- reads.lua: OUT/reads.txt, one line per disc call: frame, call, zero page $F8-$FF. CD_READ $E009 (sector = FC FD FE,
-- count F8 or F8F9, target FA FB, mode FF), CD_PLAY $E012, AD_TRANS $E033, AD_CPLAY $E03F, AD_PLAY $E03C.
local out = io.open(os.getenv("TM2_OUT") .. "/reads.txt", "w")
local m, f = emu.memType.pceMemory, 0
emu.addEventCallback(function() f = f + 1 end, emu.eventType.endFrame)
for a, name in pairs({ [0xE009] = "READ", [0xE012] = "PLAY", [0xE033] = "ADTRANS", [0xE03C] = "ADPLAY", [0xE03F] = "ADCPLAY" }) do
  emu.addMemoryCallback(function()
    local t = {}
    for z = 0x20F8, 0x20FF do t[#t + 1] = string.format("%02X", emu.read(z, m)) end
    local s = emu.getState()
    out:write(string.format("%d %s %s sector %02X%02X%02X\n", f, name, table.concat(t, " "),
      emu.read(0x20FC, m), emu.read(0x20FD, m), emu.read(0x20FE, m)))
    out:flush()
  end, emu.callbackType.exec, a, a)
end
