' step7 - runs ALL load cases on the existing study LC1_bump_3g (same mesh, no CreateMesh):
'   LC2 braking : 1 g forward (+X, ASSUMED forward = +X, camera side) + 1 g down
'   LC3 severe  : 5 g down
'   then restores LC1 (3 g down) and re-runs it, so the saved study matches its name.
' Gravity values = (dir1, dir2, dir3) of Front Plane; dir3 = +Z (checked in step3/4). dir1 assumed = +X -> checked by UX in the log.
' Sensor forces are PER ITEM (2 hole faces each): camera 22.2 g, TF-Luna 20.3 g.
' Results -> hardware\fea_v1\step7.txt, results_summary.csv, screens\LC2_*, LC3_*.
' RUN: Tools > Macro > Run > step7.swp (VBA editor closed). Do not touch the mouse until the last message.
Option Explicit
Dim part As Object
Const LOGF As String = "C:\Users\ahmed\Desktop\GP36_AI\hardware\fea_v1\step7.txt"
Const CSVF As String = "C:\Users\ahmed\Desktop\GP36_AI\hardware\fea_v1\results_summary.csv"
Sub W(s As String)
    Dim h As Integer: h = FreeFile
    Open LOGF For Append As #h
    Print #h, Format(Now, "hh:nn:ss") & "  " & s
    Close #h
End Sub
Sub CsvLine(s As String)
    Dim h As Integer: h = FreeFile
    Open CSVF For Append As #h
    Print #h, s
    Close #h
End Sub
Sub Shot(nm As String)
    Dim cmd As String, tEnd As Single
    On Error Resume Next
    part.ViewZoomtofit2
    part.GraphicsRedraw2
    tEnd = Timer + 2: Do While Timer < tEnd: DoEvents: Loop
    cmd = "powershell -NoProfile -ExecutionPolicy Bypass -File ""C:\Users\ahmed\Desktop\GP36_AI\hardware\sw_macros\fullscreen_shot.ps1"" -out ""C:\Users\ahmed\Desktop\GP36_AI\hardware\fea_v1\screens\" & nm & ".png"""
    CreateObject("WScript.Shell").Run cmd, 0, True
    W "   screenshot " & nm & ".png " & Error$: Err.Clear
End Sub
Sub ShowPlot(res As Object, plotName As String, shotName As String)
    Dim pl As Object, ec As Long
    On Error Resume Next
    Set pl = res.GetPlot(plotName, ec)
    If pl Is Nothing Then W "   plot " & plotName & " not found " & Error$: Err.Clear: Exit Sub
    pl.ActivatePlot
    Shot shotName
End Sub
Sub SetForce(f As Object, nm As String, fx As Double, fz As Double)
    Dim ec As Long
    On Error Resume Next
    f.ForceBeginEdit
    f.SetForceComponentValues IIf(fx <> 0, 1, 0), 0, 1, fx, 0#, fz
    ec = f.ForceEndEdit
    W "   " & nm & " per face (" & Format(fx, "0.0000") & ", 0, " & Format(fz, "0.0000") & ") N, EndEdit=" & ec & " " & Error$: Err.Clear
End Sub
Function RunCase(st As Object, g As Object, fCam As Object, fLun As Object, cs As String, ax As Double, az As Double, doShots As Boolean) As Boolean
    ' ax, az = acceleration multipliers in g (ax forward +X, az vertical, down negative)
    Dim ec As Long, gx As Double, gy As Double, gz As Double, res As Object, v As Variant
    Dim vm As Double, ures As Double, uxmin As Double, uxmax As Double, uzmin As Double, uzmax As Double
    On Error Resume Next
    W "=== " & cs & "  (ax " & ax & " g, az " & az & " g)"
    g.GravityBeginEdit
    g.SetGravitationalAcclerationValues 9.81 * ax, 0#, 9.81 * az
    ec = g.GravityEndEdit
    g.GetGravitationalAcclerationValues gx, gy, gz
    W "   gravity (EndEdit=" & ec & "): " & gx & ", " & gy & ", " & gz & " " & Error$: Err.Clear
    ' total per sensor = m*g*a, split over 2 faces
    SetForce fCam, "camera", 0.0222 * 9.81 * ax / 2, 0.0222 * 9.81 * az / 2
    SetForce fLun, "TF-Luna", 0.0203 * 9.81 * ax / 2, 0.0203 * 9.81 * az / 2
    If doShots Then Shot cs & "_01_setup"
    W "   solver start"
    ec = st.RunAnalysis
    W "   run ec=" & ec & " " & Error$: Err.Clear
    If ec <> 0 Then Exit Function
    Set res = st.Results
    v = res.GetMinMaxStress(9, 0, 0, Nothing, 3, ec): vm = v(3)
    v = res.GetMinMaxDisplacement(3, 1, Nothing, 0, ec): ures = v(3)
    v = res.GetMinMaxDisplacement(0, 1, Nothing, 0, ec): uxmin = v(1): uxmax = v(3)
    v = res.GetMinMaxDisplacement(2, 1, Nothing, 0, ec): uzmin = v(1): uzmax = v(3)
    W "   vonMises max " & vm & " MPa | FOS " & Format(32.4 / vm, "0.0") & " | URES max " & ures & " mm | UX " & uxmin & " .. " & uxmax & " | UZ " & uzmin & " .. " & uzmax & " " & Error$: Err.Clear
    CsvLine cs & "," & ax & "," & az & "," & vm & "," & Format(32.4 / vm, "0.0") & "," & ures & "," & uxmin & "," & uxmax & "," & uzmin & "," & uzmax
    If doShots Then
        ShowPlot res, "Stress1", cs & "_02_stress_vonMises"
        ShowPlot res, "Displacement1", cs & "_03_displacement"
    End If
    RunCase = True
End Function
Sub main()
    Dim swApp As Object, cw As Object, sm As Object, st As Object, lr As Object
    Dim ec As Long, i As Long, o As Object, g As Object, fCam As Object, fLun As Object, nm As String
    Dim gx As Double, gy As Double, gz As Double
    Set swApp = Application.SldWorks
    Set part = swApp.ActiveDoc
    On Error Resume Next
    W "################ step7 start"
    Set cw = swApp.GetAddInObject("SldWorks.Simulation").CosmosWorks
    Set sm = cw.ActiveDoc.StudyManager
    Set st = sm.GetStudy(sm.ActiveStudy)
    If st Is Nothing Then W "STUDY NOT REACHABLE " & Error$: GoTo Fin
    Set lr = st.LoadsAndRestraintsManager
    W "study " & st.Name & ", items " & lr.Count
    For i = 0 To lr.Count - 1
        Set o = lr.GetLoadsAndRestraints(i, ec)
        nm = o.Name
        W "   item " & i & ": " & nm
        If Left(nm, 7) = "Gravity" Then Set g = o
        If Left(nm, 5) = "Force" Then
            If fCam Is Nothing Then Set fCam = o Else Set fLun = o
        End If
    Next i
    Err.Clear
    If g Is Nothing Or fCam Is Nothing Or fLun Is Nothing Then W "MISSING gravity or forces": GoTo Fin
    W "camera force = " & fCam.Name & ", TF-Luna force = " & fLun.Name & " (creation order)"
    If Dir(CSVF) = "" Then CsvLine "case,ax_g,az_g,vonMises_max_MPa,FOS_vs_32.4MPa,URES_max_mm,UX_min_mm,UX_max_mm,UZ_min_mm,UZ_max_mm"
    RunCase st, g, fCam, fLun, "LC2_braking_1g_fwd_plus_1g_down", 1#, -1#, True
    RunCase st, g, fCam, fLun, "LC3_severe_5g_down", 0#, -5#, True
    RunCase st, g, fCam, fLun, "LC1_bump_3g_down_restored", 0#, -3#, False
Fin:
    part.Save3 1, ec, 0
    W "saved ec=" & ec
    W "################ step7 end"
    MsgBox "step7 finished - tell Claude"
End Sub
