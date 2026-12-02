Option Explicit
Dim sh, fs, base, lnk, pythonw
Set sh = CreateObject("WScript.Shell")
Set fs = CreateObject("Scripting.FileSystemObject")
base = fs.GetParentFolderName(WScript.ScriptFullName)
Set lnk = sh.CreateShortcut(sh.SpecialFolders("Desktop") & "\JARVIS-VIERNES.lnk")
lnk.TargetPath = base & "\escritorio113.pyw"
lnk.WorkingDirectory = base
lnk.Description = "JARVIS-VIERNES - servidor privado local"
lnk.Save
MsgBox "Acceso directo creado. No se modificaron tus datos. Requiere Python con asociación .pyw.", 64, "JARVIS-VIERNES"
