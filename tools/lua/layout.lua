-- layout.lua: warp.lua plus OUT/layout.txt: the screen layout (RAM $394C-$395F, $2620-$2631) each time it changes, with the frame
dofile(os.getenv("PWD") .. "/tools/lua/warp.lua")
local f, last, M, h = 0, "", emu.memType.pceMemory, io.open(os.getenv("TM2_OUT") .. "/layout.txt", "w")
emu.addEventCallback(function()
  f = f + 1
  local t = {}
  for _, r in ipairs({ { 0x394C, 18 }, { 0x2620, 16 } }) do
    for i = 0, r[2] - 1 do t[#t + 1] = string.format("%02X", emu.read(r[1] + i, M)) end
    t[#t + 1] = "|"
  end
  local s = table.concat(t, " ")
  if s ~= last then last = s; h:write(f, " ", s, "\n"); h:flush() end
end, emu.eventType.endFrame)
