-- tour.lua: warp.lua plus a player that picks menu entries at random (SEED) and confirms every page.
dofile(os.getenv("PWD") .. "/tools/lua/warp.lua")
math.randomseed(tonumber(os.getenv("SEED") or "1"))
local n, from, press = 0, 400, {}
emu.addEventCallback(function()
  n = n + 1
  if n < from then return end
  press = { math.random(3) == 1 and "i" or ({ "down", "up", "right", "down" })[math.random(4)], n + 3 }
  from = n + 7 + math.random(6)
end, emu.eventType.endFrame)
emu.addEventCallback(function()
  if press[1] and n <= press[2] then emu.setInput({ [press[1]] = true }, 0) end
end, emu.eventType.inputPolled)
