unit Pixel;

interface
function VP2Rgb565(r, g, b: longword): longword; cdecl;
function DllMain(instance, reason, reserved: longword): longword; cdecl;

implementation
{ Build-only ABI sample. No RTL initialization, global state or OS calls. }
function VP2Rgb565(r, g, b: longword): longword; cdecl; public name 'VP2Rgb565';
begin
  VP2Rgb565 := ((r and 248) shl 8) or ((g and 252) shl 3) or ((b and 255) shr 3)
end;

function DllMain(instance, reason, reserved: longword): longword; cdecl; public name 'DllMain';
begin
  DllMain := 1
end;
end.
