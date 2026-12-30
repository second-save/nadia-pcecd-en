-- ramcheck.lua: warp.lua plus OUT/writes.txt: the 256-byte pages of the picture's RAM banks $70-$77 that something writes to
-- after the picture is in (RC_AFTER, frame), with the first frame, by polling the bytes every 20 frames
dofile(os.getenv("PWD") .. "/tools/lua/warp.lua")
local after, f, sum, seen = tonumber(os.getenv("RC_AFTER") or "345"), 0, {}, {}
local h = io.open(os.getenv("TM2_OUT") .. "/writes.txt", "w")
local cd
for _, n in pairs({ "pceCardRam", "pceSuperCdRam", "pceCdromRam" }) do if emu.memType[n] then h:write(n, " ", emu.getMemorySize(emu.memType[n]), "\n") end end
h:flush()
local P = emu.memType.pceCardRam
emu.addEventCallback(function()
  f = f + 1
  if f < after or f % 20 ~= 0 then return end
  for p = 0, 0x7F do
    local s = 0
    for i = 0, 255, 3 do s = (s * 31 + emu.read(0x10000 + p * 256 + i, P)) % 1000003 end
    if sum[p] and sum[p] ~= s and not seen[p] then seen[p] = true; h:write(string.format("%d page %02X\n", f, p)); h:flush() end
    sum[p] = s
  end
end, emu.eventType.endFrame)
