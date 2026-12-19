' capture_cad_views - SOLIDWORKS VBA macro: opens the pod STEP files and saves standard views as PNG for the weekly review.
' HOW TO USE (SOLIDWORKS 2026):
'   Tools > Macro > New... > save as C:\Users\ahmed\Desktop\GP36_AI\hardware\sw_macros\capture_cad_views.swp
'   The VBA editor opens: delete everything in the module, paste THIS whole file, press F5 (Run).
'   Next time: Tools > Macro > Run... > capture_cad_views.swp
' Change CAD_DIR to the v5.2 folder when Claude Code has finished it.
Option Explicit

Const ROOT As String = "C:\Users\ahmed\Desktop\GP36_AI\"
Const CAD_DIR As String = ROOT & "hardware\cad_v5_2\out\"
Const OUT_DIR As String = ROOT & "UPLOAD_DRIVE_2026-11-29\2_CAD_pod_v5_2\sw_screens\"

Dim swApp As Object

Sub main()
    Set swApp = Application.SldWorks
    If Dir(OUT_DIR, vbDirectory) = "" Then MkDir OUT_DIR
    Dim files As Variant, i As Integer, report As String
    files = Array("gp36_pod_v5_2_assembly.step", "vehicle_adapter_deck_typeA.step", "vehicle_adapter_bridge_0deg_D35_mid.step", "vehicle_adapter_bridge_90deg_D20_mid.step", "bridge.step", "battery_tray.step", "power_panel.step")
    For i = LBound(files) To UBound(files)
        report = report & CaptureFile(CAD_DIR & files(i)) & vbCrLf
    Next i
    MsgBox "Done. Images in:" & vbCrLf & OUT_DIR & vbCrLf & vbCrLf & report
End Sub

Function CaptureFile(path As String) As String
    Dim importData As Object, errs As Long, model As Object, baseName As String
    If Dir(path) = "" Then CaptureFile = "MISSING: " & path: Exit Function
    Set importData = swApp.GetImportFileData(path)
    Set model = swApp.LoadFile4(path, "r", importData, errs)
    If model Is Nothing Then CaptureFile = "COULD NOT OPEN (error " & errs & "): " & path: Exit Function
    baseName = Replace(Mid(path, InStrRev(path, "\") + 1), ".step", "")
    model.ViewDisplayShaded
    SaveView model, "*Isometric", OUT_DIR & baseName & "_iso.png"
    SaveView model, "*Trimetric", OUT_DIR & baseName & "_trimetric.png"
    SaveView model, "*Front", OUT_DIR & baseName & "_front.png"
    SaveView model, "*Back", OUT_DIR & baseName & "_back.png"
    SaveView model, "*Top", OUT_DIR & baseName & "_top.png"
    SaveView model, "*Bottom", OUT_DIR & baseName & "_bottom.png"
    SaveView model, "*Right", OUT_DIR & baseName & "_right.png"
    swApp.CloseDoc model.GetTitle
    CaptureFile = "OK: " & baseName
End Function

Sub SaveView(model As Object, viewName As String, outFile As String)
    Dim e As Long, w As Long
    model.ShowNamedView2 viewName, -1
    model.ViewZoomtofit2
    model.GraphicsRedraw2
    ' 0 = current version, 1 = silent
    model.Extension.SaveAs outFile, 0, 1, Nothing, e, w
    If e <> 0 Then model.Extension.SaveAs Replace(outFile, ".png", ".jpg"), 0, 1, Nothing, e, w
End Sub
