' 历史剪贴板 — 静默启动脚本（不显示任何命令行窗口）
' 双击此文件即可在后台启动程序

Set WshShell = CreateObject("WScript.Shell")
Set FSO = CreateObject("Scripting.FileSystemObject")

' 获取脚本所在目录
ScriptDir = FSO.GetParentFolderName(WScript.ScriptFullName)

' 启动 pythonw.exe（无窗口模式）
WshShell.Run """" & ScriptDir & "\.venv\Scripts\pythonw.exe"" """ & ScriptDir & "\src\main.py""", 0, False

Set WshShell = Nothing
Set FSO = Nothing
