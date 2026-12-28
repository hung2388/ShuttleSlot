# Capture real Microsoft VS Code GUI screenshots of actual ShuttleSlot SQL scripts
Remove-Item Env:ELECTRON_RUN_AS_NODE -ErrorAction SilentlyContinue
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class Win32SqlCap {
    [StructLayout(LayoutKind.Sequential)]
    public struct RECT { public int Left, Top, Right, Bottom; }
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hWnd, out RECT rect);
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
    [DllImport("user32.dll")] public static extern bool MoveWindow(IntPtr hWnd, int X, int Y, int nWidth, int nHeight, bool bRepaint);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr hWnd, IntPtr hdcBlt, uint nFlags);
}
"@

$codeExe = "C:\Users\vusin\AppData\Local\Programs\Microsoft VS Code\Code.exe"
$sqlDir = "D:\2026.1\Database\Database_lab\ShuttleSlot\db"
$outDir = "D:\2026.1\Database\Database_lab\ShuttleSlot\slides\assets"
$tmpProfile = "$env:TEMP\vsc_ss_sql_profile"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null
New-Item -ItemType Directory -Force -Path "$tmpProfile\User" | Out-Null

@'
{
  "workbench.colorTheme": "Default Dark Modern",
  "workbench.startupEditor": "none",
  "workbench.tips.enabled": false,
  "workbench.sideBar.location": "left",
  "workbench.activityBar.location": "hidden",
  "workbench.secondarySideBar.defaultVisibility": "hidden",
  "workbench.statusBar.visible": false,
  "editor.minimap.enabled": false,
  "editor.stickyScroll.enabled": false,
  "editor.fontSize": 15,
  "editor.lineHeight": 22,
  "editor.renderWhitespace": "none",
  "editor.wordWrap": "off",
  "security.workspace.trust.enabled": false,
  "telemetry.telemetryLevel": "off",
  "update.mode": "none",
  "chat.commandCenter.enabled": false,
  "window.commandCenter": false,
  "window.menuBarVisibility": "compact"
}
'@ | Set-Content -Path "$tmpProfile\User\settings.json" -Encoding UTF8

$jobs = @(
    @{ file = "02_constraints_and_indexes.sql"; line = 44;  out = "vscode_01_indexes.png" },
    @{ file = "06_triggers.sql";                line = 37;  out = "vscode_02_triggers.png" },
    @{ file = "05_stored_procedures.sql";       line = 268; out = "vscode_03_transaction.png" },
    @{ file = "07_security_roles.sql";          line = 105; out = "vscode_04_security.png" }
)

foreach ($j in $jobs) {
    $fpath = Join-Path $sqlDir $j.file
    $outPath = Join-Path $outDir $j.out
    $beforeIds = @(Get-Process -Name "Code" -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Id)

    Start-Process -FilePath $codeExe -ArgumentList "--user-data-dir `"$tmpProfile`" --new-window --disable-extensions --goto `"${fpath}:$($j.line):1`"" | Out-Null

    $targetProc = $null
    for ($k = 0; $k -lt 60; $k++) {
        Start-Sleep -Milliseconds 300
        $procs = Get-Process -Name "Code" -ErrorAction SilentlyContinue | Where-Object {
            $_.MainWindowHandle -ne [IntPtr]::Zero -and $_.MainWindowTitle -like "*$($j.file)*"
        }
        if ($procs) {
            $targetProc = $procs | Select-Object -First 1
            break
        }
    }
    if (-not $targetProc) {
        Write-Warning "Could not find VS Code window for $($j.file)"
        continue
    }

    $hwnd = $targetProc.MainWindowHandle
    [Win32SqlCap]::ShowWindow($hwnd, 1) | Out-Null
    [Win32SqlCap]::MoveWindow($hwnd, 80, 60, 1180, 560, $true) | Out-Null
    [Win32SqlCap]::SetForegroundWindow($hwnd) | Out-Null
    Start-Sleep -Milliseconds 2200

    $rect = New-Object Win32SqlCap+RECT
    [Win32SqlCap]::GetWindowRect($hwnd, [ref]$rect) | Out-Null
    $w = $rect.Right - $rect.Left
    $h = $rect.Bottom - $rect.Top
    if ($w -gt 200 -and $h -gt 200) {
        $bmp = New-Object System.Drawing.Bitmap($w, $h)
        $g = [System.Drawing.Graphics]::FromImage($bmp)
        $hdc = $g.GetHdc()
        [Win32SqlCap]::PrintWindow($hwnd, $hdc, 2) | Out-Null
        $g.ReleaseHdc($hdc)
        $bmp.Save($outPath, [System.Drawing.Imaging.ImageFormat]::Png)
        $g.Dispose()
        $bmp.Dispose()
        Write-Output "Captured $($j.out) ($w x $h)"
    }

    Get-Process -Name "Code" -ErrorAction SilentlyContinue | Where-Object {
        $beforeIds -notcontains $_.Id
    } | Stop-Process -Force -ErrorAction SilentlyContinue
    Start-Sleep -Milliseconds 600
}

Remove-Item -Recurse -Force $tmpProfile -ErrorAction SilentlyContinue
