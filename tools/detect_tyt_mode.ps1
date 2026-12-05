param([switch]$Test)
$ErrorActionPreference="Stop"
function Get-TytMode($Devices) {
    $target=@($Devices | Where-Object { $_.InstanceId -match '(?i)^(USB|HID)\\VID_2E3C&PID_9900(?:&|\\)' })
    $ports=@($target | Where-Object { $_.FriendlyName -match '(?i)\bCOM\d+\b' -and $_.Status -eq "OK" })
    $audio=@($target | Where-Object { $_.FriendlyName -match 'UVL-15W Audio' -and $_.Status -eq "OK" })
    $hid=@($target | Where-Object { $_.InstanceId -match '(?i)&MI_03(?:&|\\)' -and $_.Status -eq "OK" })
    $parents=@($target | Where-Object { $_.FriendlyName -eq "USB Composite Device" -and $_.Status -eq "OK" })
    $mode="AMBIGUOUS";$port=$null
    if ($target.Count -eq 0) {$mode="NOT_FOUND"}
    elseif ($ports.Count -eq 1 -and @($target|Where-Object {$_.Status -ne "OK"}).Count -eq 0) {
        $null=$ports[0].FriendlyName -match '(?i)\b(COM\d+)\b'
        $p=$Matches[1].ToUpper()
        if ($ports[0].InstanceId -match '(?i)&MI_04(?:&|\\)' -and $audio.Count -eq 1 -and $hid.Count -ge 1 -and $parents.Count -eq 1) {
            $mode="NORMAL_CANDIDATE";$port=$p
        } elseif ($target.Count -eq 1 -and $ports[0].InstanceId -notmatch '(?i)&MI_') {
            $mode="BOOTLOADER_CANDIDATE";$port=$p
        }
    }
    [pscustomobject]@{Mode=$mode;Port=$port;MatchingDevices=$target.Count;Audio=$audio.Count;HID=$hid.Count;FlashAllowed=$false;Note="USB enumeration only; confirm radio mode physically. No serial access."}
}
if ($Test) {
    function D($name,$id,$status="OK") {[pscustomobject]@{FriendlyName=$name;InstanceId=$id;Status=$status}}
    $normal=@(
        (D "USB Serial Device (COM13)" "USB\VID_2E3C&PID_9900&MI_04\TEST"),
        (D "UVL-15W Audio" "USB\VID_2E3C&PID_9900&MI_00\TEST"),
        (D "USB Input Device" "USB\VID_2E3C&PID_9900&MI_03\TEST"),
        (D "USB Composite Device" "USB\VID_2E3C&PID_9900\TEST")
    )
    $boot=@((D "USB Serial Device (COM16)" "USB\VID_2E3C&PID_9900\TEST"))
    $other=@((D "USB-SERIAL CH340 (COM14)" "USB\VID_1A86&PID_7523\TEST"))
    if ((Get-TytMode ($normal+$other)).Mode -ne "NORMAL_CANDIDATE") {throw "normal"}
    if ((Get-TytMode ($boot+$other)).Port -ne "COM16") {throw "boot"}
    if ((Get-TytMode ($normal+$boot)).Mode -ne "AMBIGUOUS") {throw "multiple"}
    if ((Get-TytMode $other).Mode -ne "NOT_FOUND") {throw "other"}
    if ((Get-TytMode $boot).FlashAllowed) {throw "write gate"}
    if ((Get-TytMode @((D "USB Serial Device (COM16)" "USB\VID_2E3C&PID_9900\TEST" "Error"))).Mode -ne "AMBIGUOUS") {throw "error"}
    Write-Output "USB classifier tests PASS"
} else {
    Get-TytMode @(Get-PnpDevice -PresentOnly) | ConvertTo-Json
}
