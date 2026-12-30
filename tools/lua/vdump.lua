-- vdump.lua: warp.lua plus, at frame VD_AT (default 1200) and at each movie start ($4C45), OUT/v_<frame>.bin (VRAM) and
-- p_<frame>.bin (palettes). Env: the options of warp.lua.
dofile(os.getenv("PWD") .. "/tools/lua/" .. (os.getenv("BASE") or "warp") .. ".lua")
local f, at, want = 0, tonumber(os.getenv("VD_AT") or "1200"), false
local function dump()
  for n, t in pairs({ v = "pceVideoRam", p = "pcePaletteRam", s = "pceSpriteRam" }) do
    local mt, b = emu.memType[t], {}
    for i = 0, emu.getMemorySize(mt) - 1 do b[#b + 1] = string.char(emu.read(i, mt)) end
    local h = io.open(string.format("%s/%s_%05d.bin", os.getenv("TM2_OUT"), n, f), "wb")
    h:write(table.concat(b)); h:close()
  end
end
emu.addMemoryCallback(function() want = true end, emu.callbackType.exec, 0x4C45, 0x4C45)
emu.addEventCallback(function()
  f = f + 1
  if f == at or want then want = false; dump() end
end, emu.eventType.endFrame)
