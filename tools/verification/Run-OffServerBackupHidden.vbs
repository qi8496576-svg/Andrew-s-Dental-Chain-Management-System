Option Explicit

Dim fileSystem, shell, scriptPath, command, exitCode
Set fileSystem = CreateObject("Scripting.FileSystemObject")
Set shell = CreateObject("WScript.Shell")

scriptPath = fileSystem.BuildPath( _
    fileSystem.GetParentFolderName(WScript.ScriptFullName), _
    "Run-OffServerBackup.ps1")
command = "powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File " _
    & Chr(34) & scriptPath & Chr(34)

exitCode = shell.Run(command, 0, True)
WScript.Quit exitCode