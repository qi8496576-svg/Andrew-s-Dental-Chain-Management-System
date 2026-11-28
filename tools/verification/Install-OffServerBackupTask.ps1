$ErrorActionPreference='Stop'
$recoveryRoot=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$runner=Join-Path $recoveryRoot 'tools/verification/Run-OffServerBackup.ps1'
$hiddenRunner=Join-Path $recoveryRoot 'tools/verification/Run-OffServerBackupHidden.vbs'
$taskName='ADC-Recovery-OffServer'
$current=Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
if(-not (Test-Path -LiteralPath $hiddenRunner -PathType Leaf)){throw 'Hidden task launcher is missing'}
if($current){
 $currentAction=@($current.Actions)[0]
 $currentCommand=($currentAction.Execute+' '+$currentAction.Arguments)
 if(-not ($currentCommand.Contains($runner) -or $currentCommand.Contains($hiddenRunner))){throw 'Same task name belongs to a different command; preserved'}
}
# PowerShell creates its console before -WindowStyle Hidden is processed, which can
# produce a visible flash. WScript starts the same command with window style 0.
$action=New-ScheduledTaskAction -Execute (Join-Path $env:SystemRoot 'System32/wscript.exe') -Argument ('//B //NoLogo "'+$hiddenRunner+'"') -WorkingDirectory $recoveryRoot
$trigger=New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 5)
$principal=New-ScheduledTaskPrincipal -UserId ([System.Security.Principal.WindowsIdentity]::GetCurrent().Name) -LogonType Interactive -RunLevel Limited
$settings=New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 5)
Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Description 'Project backup to independent Windows host; requires this host online and user logged in; no pruning.' -Force | Out-Null
Start-ScheduledTask -TaskName $taskName
Write-Output 'Five-minute off-server task registered and started; requires Windows awake and current user logged in.'
