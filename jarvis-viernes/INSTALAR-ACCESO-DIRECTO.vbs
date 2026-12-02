Option Explicit
Dim sh, fs, base, lnk, low
Set sh = CreateObject("WScript.Shell")
Set fs = CreateObject("Scripting.FileSystemObject")
base = fs.GetParentFolderName(WScript.ScriptFullName)
low = LCase(base)
' rc5: si se ejecuta desde adentro del ZIP (WinRAR o Windows lo abren en una carpeta temporal), el acceso directo quedaría roto.
If InStr(low, "\temp\") > 0 Or InStr(low, "rar$") > 0 Or InStr(low, ".zip") > 0 Then
  MsgBox "Primero extraé el ZIP en una carpeta (clic derecho > Extraer todo) y ejecutá este archivo desde ahí.", 48, "JARVIS-VIERNES"
  WScript.Quit 1
End If
Set lnk = sh.CreateShortcut(sh.SpecialFolders("Desktop") & "\JARVIS-VIERNES.lnk")
lnk.TargetPath = base & "\JARVIS.pyw"
lnk.WorkingDirectory = base
lnk.Description = "JARVIS-VIERNES - asistente privado local"
lnk.Save
MsgBox "Acceso directo creado en el escritorio. No se modificaron tus datos." & vbCrLf & "Abrí JARVIS-VIERNES desde el escritorio.", 64, "JARVIS-VIERNES"
