# Prüft, ob in der gebauten .exe wirklich das ValoScope-Logo steckt.
# Liest das eingebettete Icon aus und schaut auf die Bildmitte: dort ist beim
# ValoScope-Logo der rote Zielpunkt, beim Standard-Icon von PyInstaller nicht.
param([string]$Exe = "dist\ValoScope.exe")
Add-Type -AssemblyName System.Drawing
if (-not (Test-Path $Exe)) { Write-Host "  [FEHLER] $Exe nicht gefunden."; exit 2 }
$icon = [System.Drawing.Icon]::ExtractAssociatedIcon((Resolve-Path $Exe))
$bmp = $icon.ToBitmap()
$bmp.Save((Join-Path (Split-Path $Exe) "icon-check.png"))
$c = $bmp.GetPixel([int]($bmp.Width / 2), [int]($bmp.Height / 2))
if ($c.R -gt 200 -and $c.G -lt 140 -and $c.B -lt 160) {
  Write-Host "  [OK] Das ValoScope-Logo ist in der .exe eingebettet."
  exit 0
} else {
  Write-Host "  [FEHLER] In der .exe steckt nicht das ValoScope-Logo (Mitte: R=$($c.R) G=$($c.G) B=$($c.B))."
  Write-Host "           Ausgelesenes Icon: $(Join-Path (Split-Path $Exe) 'icon-check.png')"
  exit 1
}
