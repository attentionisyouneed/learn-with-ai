Set fso = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")
root = fso.GetParentFolderName(WScript.ScriptFullName)

Function ReadPywFromEnv()
  ReadPywFromEnv = ""
  appdata = sh.ExpandEnvironmentStrings("%APPDATA%")
  envFile = appdata & "\LearnWithAI\env.json"
  If fso.FileExists(envFile) Then
    On Error Resume Next
    Set ts = fso.OpenTextFile(envFile, 1, False)
    txt = ts.ReadAll
    ts.Close
    i = InStr(LCase(txt), """venv_pythonw""")
    If i = 0 Then i = InStr(LCase(txt), """venv_python""")
    If i > 0 Then
      rest = Mid(txt, i)
      p1 = InStr(rest, ":")
      If p1 > 0 Then
        rest = Mid(rest, p1 + 1)
        q1 = InStr(rest, """")
        If q1 > 0 Then
          rest = Mid(rest, q1 + 1)
          q2 = InStr(rest, """")
          If q2 > 0 Then
            p = Left(rest, q2 - 1)
            p = Replace(p, "\\", "\")
            If fso.FileExists(p) Then ReadPywFromEnv = p
          End If
        End If
      End If
    End If
    On Error GoTo 0
  End If
End Function

pyw = root & "\.venv\Scripts\pythonw.exe"
If Not fso.FileExists(pyw) Then
  pyw = sh.ExpandEnvironmentStrings("%USERPROFILE%") & "\.agents\skills\learn-with-ai\.venv\Scripts\pythonw.exe"
End If
If Not fso.FileExists(pyw) Then
  p = ReadPywFromEnv()
  If p <> "" Then pyw = p
End If

If Not fso.FileExists(pyw) Then
  ' Trigger tutor_ctl.py once: it auto-creates .venv and writes env.json.
  sh.Run "cmd /c python """ & root & "\scripts\tutor_ctl.py"" ping", 0, True
  pyw = root & "\.venv\Scripts\pythonw.exe"
  If Not fso.FileExists(pyw) Then
    p = ReadPywFromEnv()
    If p <> "" Then pyw = p
  End If
End If

daemon = root & "\scripts\tutor_daemon.py"
If fso.FileExists(pyw) Then
  cmd = """" & pyw & """ """ & daemon & """"
  sh.Run cmd, 1, False
Else
  MsgBox "Python environment is not ready. Please run install.bat or invoke /learn-with-ai once.", vbInformation, "learn-with-ai"
End If
