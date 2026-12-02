# Drive the Motor Town window for unattended look tests (10 Nov 2026; the user allowed overnight runs).
#   input.ps1 focus
#   input.ps1 click <x> <y>          client-area pixels, as in a shot.ps1 screenshot
#   input.ps1 look <dx> <dy>         relative mouse move (camera), in mouse counts
#   input.ps1 key <VK> [holdMs]      virtual-key code, e.g. 0x1B Esc, 0x0D Enter, 0x57 W
#   input.ps1 close                  ask the game to quit (WM_CLOSE). Never taskkill: it wedges Steam.
param([string]$Cmd, [int]$A = 0, [int]$B = 0)
Add-Type @"
using System; using System.Runtime.InteropServices;
public static class I {
  [StructLayout(LayoutKind.Sequential)] public struct P { public int X, Y; }
  [StructLayout(LayoutKind.Sequential)] public struct MI { public int dx, dy; public uint data, flags, time; public IntPtr extra; }
  [StructLayout(LayoutKind.Sequential)] public struct KI { public ushort vk, scan; public uint flags, time; public IntPtr extra; }
  [StructLayout(LayoutKind.Explicit)] public struct U { [FieldOffset(0)] public MI m; [FieldOffset(0)] public KI k; }
  [StructLayout(LayoutKind.Sequential)] public struct IN { public uint type; public U u; }
  [DllImport("user32.dll")] public static extern uint SendInput(uint n, IN[] i, int sz);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref P p);
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern uint MapVirtualKey(uint c, uint t);
  public static void Mouse(int dx, int dy, uint f) { var i = new IN[1]; i[0].type = 0; i[0].u.m.dx = dx; i[0].u.m.dy = dy; i[0].u.m.flags = f; SendInput(1, i, Marshal.SizeOf(typeof(IN))); }
  public static void Key(ushort vk, bool up) { var i = new IN[1]; i[0].type = 1; i[0].u.k.scan = (ushort)MapVirtualKey(vk, 0); i[0].u.k.flags = 8u | (up ? 2u : 0u); SendInput(1, i, Marshal.SizeOf(typeof(IN))); }
}
"@
$p = Get-Process MotorTown-Win64-Shipping -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1
if (-not $p) { Write-Output "NOGAME"; exit 1 }
$h = $p.MainWindowHandle
if ($Cmd -eq "close") { $p.CloseMainWindow() | Out-Null; Write-Output "close sent"; exit 0 }
[I]::SetForegroundWindow($h) | Out-Null
Start-Sleep -Milliseconds 150
switch ($Cmd) {
  "focus" { }
  "click" {
    $pt = New-Object I+P; $pt.X = $A; $pt.Y = $B
    [I]::ClientToScreen($h, [ref]$pt) | Out-Null
    [I]::SetCursorPos($pt.X, $pt.Y) | Out-Null
    Start-Sleep -Milliseconds 80
    [I]::Mouse(0, 0, 0x2); Start-Sleep -Milliseconds 60; [I]::Mouse(0, 0, 0x4)
  }
  "look" {
    $n = 20
    for ($i = 0; $i -lt $n; $i++) { [I]::Mouse([int]($A / $n), [int]($B / $n), 0x1); Start-Sleep -Milliseconds 10 }
  }
  "key" {
    $hold = if ($B -gt 0) { $B } else { 60 }
    [I]::Key([uint16]$A, $false); Start-Sleep -Milliseconds $hold; [I]::Key([uint16]$A, $true)
  }
}
Write-Output "$Cmd done"
