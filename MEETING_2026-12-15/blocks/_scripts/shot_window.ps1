# Capture ONE window (matched by title regex) to PNG. DPI-aware. Mouse is parked on the taskbar first.
# -max maximizes the window before the shot. If no title matches, the full screen is saved and NOMATCH is printed.
# -list <file> writes all visible window titles (for debugging).
param([string]$out = '', [string]$title = '', [switch]$max, [switch]$prep, [string]$list = '')
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
Add-Type @"
using System; using System.Text; using System.Runtime.InteropServices;
public class GW {
  public delegate bool EnumProc(IntPtr h, IntPtr p);
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc f, IntPtr p);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern void keybd_event(byte k, byte s, uint f, UIntPtr e);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
  [DllImport("dwmapi.dll")] public static extern int DwmGetWindowAttribute(IntPtr h, int a, out RECT r, int s);
}
"@
[GW]::SetProcessDPIAware() | Out-Null
$wins = New-Object System.Collections.ArrayList
$cb = [GW+EnumProc]{ param($h, $p)
  if ([GW]::IsWindowVisible($h)) {
    $sb = New-Object System.Text.StringBuilder 512
    [void][GW]::GetWindowText($h, $sb, 512); $t = $sb.ToString()
    if ($t) { [void]$wins.Add([pscustomobject]@{ h = $h; t = $t }) }
  }
  $true }
[void][GW]::EnumWindows($cb, [IntPtr]::Zero)
if ($list) { $wins | ForEach-Object { $_.t } | Out-File -Encoding utf8 $list }

$scr = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
[void][GW]::SetCursorPos([int]($scr.Width / 2 + 300), [int]($scr.Height - 3))

$target = $null
if ($title) { $target = $wins | Where-Object { $_.t -match $title } | Select-Object -First 1 }
if ($target -and $prep) {
  # step 1 (MATLAB then pauses so the window can repaint): bring to front, maximize if asked. No picture.
  [GW]::keybd_event(0x87, 0, 0, [UIntPtr]::Zero); [GW]::keybd_event(0x87, 0, 2, [UIntPtr]::Zero)   # F24 tap: lets us take the foreground
  if ($max) { [void][GW]::ShowWindow($target.h, 3) } else { [void][GW]::ShowWindow($target.h, 9) }
  [void][GW]::BringWindowToTop($target.h); [void][GW]::SetForegroundWindow($target.h)
  Write-Output ("PREP title='{0}' foreground={1}" -f $target.t, ([GW]::GetForegroundWindow() -eq $target.h))
} elseif ($target) {
  [GW]::keybd_event(0x87, 0, 0, [UIntPtr]::Zero); [GW]::keybd_event(0x87, 0, 2, [UIntPtr]::Zero)
  [void][GW]::SetForegroundWindow($target.h)
  Start-Sleep -Milliseconds 300
  $r = New-Object GW+RECT
  [void][GW]::DwmGetWindowAttribute($target.h, 9, [ref]$r, 16)
  $w = $r.R - $r.L; $hgt = $r.B - $r.T
  $fg = ([GW]::GetForegroundWindow() -eq $target.h)
  $bmp = New-Object System.Drawing.Bitmap $w, $hgt
  $g = [System.Drawing.Graphics]::FromImage($bmp)
  $g.CopyFromScreen($r.L, $r.T, 0, 0, $bmp.Size)
  $bmp.Save($out, [System.Drawing.Imaging.ImageFormat]::Png); $g.Dispose(); $bmp.Dispose()
  Write-Output ("OK title='{0}' {1}x{2} foreground={3}" -f $target.t, $w, $hgt, $fg)
} elseif ($prep) {
  Write-Output ("NOMATCH '{0}' (prep)" -f $title)
} else {
  $b = [System.Windows.Forms.SystemInformation]::VirtualScreen
  $bmp = New-Object System.Drawing.Bitmap $b.Width, $b.Height
  $g = [System.Drawing.Graphics]::FromImage($bmp)
  $g.CopyFromScreen($b.Left, $b.Top, 0, 0, $bmp.Size)
  $bmp.Save($out, [System.Drawing.Imaging.ImageFormat]::Png); $g.Dispose(); $bmp.Dispose()
  Write-Output ("NOMATCH '{0}' -> full screen saved" -f $title)
}
