-- warp.lua: jump to any script address. WARP="10:8024" = module 10 (decimal), script address $8024 (default 8000).
-- WARP_TAB="812E" sets the menu table, WARP_VAR the variable base (needed when the address is not a 31 header).
-- At frame ~292 the boot script (module 0, $8064) gets the op "00 module" written over its jump; the pc is set once the module is in ($4938).
-- POKE="8443=FD 8444=04" changes bytes of the module once it is in.
-- Also logs OUT/script.txt: frame, script pc, opcode, and OUT/ends with every module load. SCRIPTLOG=0 turns it off.
local OUT = os.getenv("TM2_OUT") or "work/emu"
local mod, addr = (os.getenv("WARP") or ""):match("(%d+):?(%x*)")
local tab, var = tonumber(os.getenv("WARP_TAB") or "", 16), tonumber(os.getenv("WARP_VAR") or "", 16)
local M, X = emu.memType.pceMemory, emu.callbackType.exec
local frame, armed, landed = 0, mod ~= nil, false
local log = io.open(OUT .. "/script.txt", "w")
emu.addEventCallback(function() frame = frame + 1 end, emu.eventType.endFrame)
local function w16(a, v) emu.write(a, v & 255, M); emu.write(a + 1, v >> 8, M) end
emu.addMemoryCallback(function()
  if emu.read(0x4917, M) == 0x8D then log:write(frame, " load ", emu.getState()["cpu.a"], "\n") end
end, X, 0x4917, 0x4917)
emu.addMemoryCallback(function()
  if armed and emu.read(0x202F, M) == 0x64 and emu.read(0x2030, M) == 0x80 then
    armed, landed = false, true
    local pic = tonumber(os.getenv("PIC") or "", 16)
    if pic then  -- PIC=hex with WARP=0: only show that picture, for ever
      for i, b in ipairs({ 0x10, pic, 0, 0x40, 0x11, 0, 0x52, 0x0E, 0x39, 0x6A, 0x80 }) do emu.write(0x8063 + i, b, M) end
      landed = false
    else
      emu.write(0x8064, 0, M); emu.write(0x8065, tonumber(mod), M)
    end
  end
end, X, 0x433A, 0x433A)
-- TL=8F04: the picture's timeline starts at that address.
local tl = tonumber(os.getenv("TL") or "", 16)
if tl then
  emu.addMemoryCallback(function() if not armed and frame > 300 then w16(0x20F8, tl); emu.log("timeline") end end, X, 0x5FA1, 0x5FA1)
end
emu.addMemoryCallback(function()
  if not landed then return end
  landed = false
  for a, v in (os.getenv("POKE") or ""):gmatch("(%x+)=(%x+)") do emu.write(tonumber(a, 16), tonumber(v, 16), M) end
  if addr ~= "" then w16(0x202F, tonumber(addr, 16)) end
  if tab then w16(0x2034, tab) end
  if var then w16(0x2032, var) end
end, X, 0x4938, 0x4938)
if os.getenv("SCRIPTLOG") ~= "0" then
  local last
  emu.addMemoryCallback(function()
    local pc = emu.read(0x202F, M) + 256 * emu.read(0x2030, M)
    if pc == last then return end
    last = pc
    local op = emu.read(pc, M)
    if op <= 2 or (op >= 7 and op < 0x14) then log:write(string.format("%d %04X %02X\n", frame, pc, op)); log:flush() end
  end, X, 0x433A, 0x433A)
end
