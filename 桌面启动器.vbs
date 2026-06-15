' 剪贴板历史 — 桌面启动器
' 将此文件复制到桌面，双击即可启动

Set fso = CreateObject("Scripting.FileSystemObject")

' 获取本脚本所在路径
scriptPath = fso.GetParentFolderName(WScript.ScriptFullName)

' 项目文件夹路径（脚本在项目文件夹内）
projectDir = scriptPath

' 启动路径
exe = projectDir & "\.venv\Scripts\pythonw.exe"
main = projectDir & "\src\main.py"

If fso.FileExists(exe) Then
    Set shell = CreateObject("WScript.Shell")
    shell.Run """" & exe & """ """ & main & """", 0, False
End If
