param([ValidateSet("normal","bootloader","restored")][string]$Mode="normal")
$ErrorActionPreference="Stop"
# No device open, serial traffic, firmware IO or PnP changes.
$rows = @(Get-PnpDevice -PresentOnly | ForEach-Object {
    $id = $_.InstanceId
    if ($id -match '(?i)^USB\\VID_([0-9A-F]{4})&PID_([0-9A-F]{4})') {
        $vid=$Matches[1].ToUpper(); $pid=$Matches[2].ToUpper()
        $com = $null
        if ($_.FriendlyName -match '(?i)\b(COM[0-9]+)\b') { $com=$Matches[1].ToUpper() }
        if ($vid -eq "2E3C" -or $com) {
            [pscustomobject]@{
                Mode=$Mode; VID=$vid; PID=$pid; COM=$com
                ArteryVID=($vid -eq "2E3C")
                CPSMatch=($vid -eq "2E3C" -and $pid -eq "9900")
                ArteryDFUReference=($vid -eq "2E3C" -and $pid -eq "DF11")
                Class=$_.Class
            }
        }
    }
})
if ($rows.Count -eq 0) { Write-Output "No matching USB devices. Check cable and Device Manager." }
else { $rows | Format-Table -AutoSize }
Write-Output "Enumeration only; no serial or firmware commands. VID/PID does not establish exact MCU."
