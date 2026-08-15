' ClipboardHistory - Silent launcher
' Double-click to start the app in background

Set WshShell = CreateObject("WScript.Shell")
Set FSO = CreateObject("Scripting.FileSystemObject")

ScriptDir = FSO.GetParentFolderName(WScript.ScriptFullName)
WshShell.CurrentDirectory = ScriptDir

pythonw = ScriptDir & "\.venv\Scripts\pythonw.exe"
mainPy = ScriptDir & "\src\main.py"

If FSO.FileExists(pythonw) And FSO.FileExists(mainPy) Then
    WshShell.Run """" & pythonw & """ """ & mainPy & """", 0, False
Else
    MsgBox "Cannot find program files:" & vbCrLf & vbCrLf & _
           "  pythonw.exe: " & pythonw & vbCrLf & _
           "  main.py:     " & mainPy, 48, "Launch Failed"
End If

Set WshShell = Nothing
Set FSO = Nothing
