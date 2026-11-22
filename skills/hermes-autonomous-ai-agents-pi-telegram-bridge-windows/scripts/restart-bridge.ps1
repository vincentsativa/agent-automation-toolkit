$ErrorActionPreference = 'Continue'
function Get-BridgeProcs {
  Get-CimInstance Win32_Process -Filter "Name='node.exe'" | Where-Object {
    $_.CommandLine -like '*telegram-bridge.cjs*' -or ($_.CommandLine -like '*pi-coding-agent*' -and $_.CommandLine -like '*--mode rpc*')
  }
}
Write-Output '--- BEFORE ---'
Get-BridgeProcs | ForEach-Object { Write-Output ("pid=" + $_.ProcessId + " ppid=" + $_.ParentProcessId + " " + $_.CommandLine.Substring(0,[Math]::Min(120,$_.CommandLine.Length))) }

Get-BridgeProcs | Where-Object { $_.CommandLine -like '*telegram-bridge.cjs*' } | ForEach-Object {
  Write-Output ("killing supervisor pid=" + $_.ProcessId); Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue
}
Start-Sleep -Seconds 2
Get-BridgeProcs | Where-Object { $_.CommandLine -like '*--mode rpc*' } | ForEach-Object {
  Write-Output ("killing pi-rpc pid=" + $_.ProcessId); Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue
}
Start-Sleep -Seconds 2
Remove-Item 'C:\Users\<user>\.pi\agent\tmp\telegram-bridge.lock' -Force -ErrorAction SilentlyContinue

Write-Output '--- AFTER KILL ---'
$left = Get-BridgeProcs
if ($left) { $left | ForEach-Object { Write-Output ("still alive pid=" + $_.ProcessId) } } else { Write-Output 'none left' }

Start-Process -FilePath 'C:\Windows\System32\wscript.exe' -ArgumentList '"C:\Users\<user>\.pi\agent\bin\start-telegram-bridge-hidden.vbs"'
Write-Output '--- LAUNCHED, waiting 45s ---'
Start-Sleep -Seconds 45

Write-Output '--- AFTER LAUNCH ---'
Get-BridgeProcs | ForEach-Object { Write-Output ("pid=" + $_.ProcessId + " ppid=" + $_.ParentProcessId + " " + $_.CommandLine.Substring(0,[Math]::Min(140,$_.CommandLine.Length))) }
Write-Output '--- LOCK PID ---'
Get-Content 'C:\Users\<user>\.pi\agent\tmp\telegram-bridge.lock' -ErrorAction SilentlyContinue
Write-Output '--- BRIDGE LOG TAIL ---'
Get-Content 'C:\Users\<user>\.pi\agent\tmp\telegram-bridge.log' -Tail 14
Write-Output '--- STATE ---'
$state = Get-Content -Raw 'C:\Users\<user>\.pi\agent\tmp\pi-telegram\state.json' | ConvertFrom-Json
$d = $state.profiles.default
Write-Output ('transport pid: ' + $d.transport.pid)
Write-Output ('pollingActive: ' + $d.runtime.runtime.pollingActive)
Write-Output ('phase: ' + $d.runtime.runtime.polling.phase)
Write-Output ('lockState: ' + $d.runtime.runtime.lockState)
