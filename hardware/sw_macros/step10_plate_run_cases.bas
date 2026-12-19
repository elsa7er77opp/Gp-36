' step10 - runs the 3 plate load cases on the EXISTING study PLATE_all_cases (made by step9).
' Needs a mesh: make it once in the UI (Mesh > Create Mesh) - step9 runs gave ec=23 (no mesh) and API CreateMesh hung twice.
' (step9 header below)
' step9 - adapter plate FEA, all load cases, by code. Open fea_v1\adapter_plate.SLDPRT first (step8 saved it).
' Model: plate PLA (same props as tower). Fixture = both dovetail rail bottoms (Z -11) + rail front ends (X 90, front stop).
' Loads: plate self-weight (gravity x case) + the REST of the pod (672.6 g total - plate) as ONE remote "direct" load on the
'        plate top face at the rest-of-pod centre of mass (computed here from v5_3_report.json pod COM and the plate COM).
' Cases: LC1 3 g down, LC2 1 g forward (+X) + 1 g down, LC3 5 g down. Mesh is made by RunAnalysis (no CreateMesh).
' Remote-load force setter is tried in 3 API versions; each try is logged. Results -> fea_v1\step10.txt, plate_results.csv,
' screens\PL_*.png.  RUN: Tools > Macro > Run > step9.swp (VBA editor closed, do not touch the mouse).
Option Explicit
Dim part As Object
Const LOGF As String = "C:\Users\ahmed\Desktop\GP36_AI\hardware\fea_v1\step10.txt"
Const CSVF As String = "C:\Users\ahmed\Desktop\GP36_AI\hardware\fea_v1\plate_results.csv"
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
Function PickFace(x As Double, y As Double, z As Double) As Object
    part.ClearSelection2 True
    part.Extension.SelectByID2 "", "FACE", x / 1000, y / 1000, z / 1000, False, 0, Nothing, 0
    Set PickFace = part.SelectionManager.GetSelectedObject6(1, -1)
    part.ClearSelection2 True
End Function
Sub SetRemoteForce(rl As Object, fx As Double, fy As Double, fz As Double)
    Dim ec As Long
    On Error Resume Next
    rl.RemoteLoadBeginEdit
    Err.Clear
    rl.SetForceOrTranslationValuesEx2 True, 1, fx, 1, fy, 1, fz
    If Err.Number = 0 Then
        W "   remote force via Ex2"
    Else
        W "   Ex2 failed: " & Error$: Err.Clear
        rl.SetForceOrTranslationValuesEx -1, 1, fx, 1, fy, 1, fz
        If Err.Number = 0 Then
            W "   remote force via Ex"
        Else
            W "   Ex failed: " & Error$: Err.Clear
            rl.SetForceOrTranslationValues -1, 1, fx, 1, fy, 1, fz
            W "   remote force via old method " & Error$: Err.Clear
        End If
    End If
    ec = rl.RemoteLoadEndEdit
    W "   remote force set (" & Format(fx, "0.000") & ", " & Format(fy, "0.000") & ", " & Format(fz, "0.000") & ") N, EndEdit=" & ec & " " & Error$: Err.Clear
End Sub
Function FreshStudy() As Object
    ' re-acquire everything after every solve (step10 v1: objects disconnected after RunAnalysis)
    Dim swApp As Object, cw As Object, sm As Object, i As Long
    On Error Resume Next
    Set swApp = Application.SldWorks
    Set part = swApp.ActiveDoc
    Set cw = swApp.GetAddInObject("SldWorks.Simulation").CosmosWorks
    Set sm = cw.ActiveDoc.StudyManager
    For i = 0 To sm.StudyCount - 1
        If sm.GetStudy(i).Name = "PLATE_all_cases" Then sm.ActiveStudy = i: Set FreshStudy = sm.GetStudy(i)
    Next i
    Err.Clear
End Function
Function GetLoad(st As Object, key As String) As Object
    Dim lr As Object, i As Long, o As Object, ec As Long
    On Error Resume Next
    Set lr = st.LoadsAndRestraintsManager
    For i = 0 To lr.Count - 1
        Set o = lr.GetLoadsAndRestraints(i, ec)
        If InStr(1, o.Name, key, vbTextCompare) > 0 Then Set GetLoad = o
    Next i
    Err.Clear
End Function
Function RunCase(cs As String, ax As Double, az As Double, mr As Double) As Boolean
    Dim st As Object, g As Object, rl As Object, ec As Long, res As Object, v As Variant
    Dim vm As Double, ures As Double, uzmin As Double, uxmax As Double
    On Error Resume Next
    W "=== " & cs & " (ax " & ax & " g, az " & az & " g)"
    Set st = FreshStudy()
    If st Is Nothing Then W "   STUDY PLATE_all_cases NOT FOUND in " & part.GetTitle: Exit Function
    Set g = GetLoad(st, "Gravity"): Set rl = GetLoad(st, "Remote")
    W "   doc " & part.GetTitle & ", study " & st.Name & ", mesh nodes " & st.Mesh.NodeCount & ", gravity " & IIf(g Is Nothing, "MISSING", "ok") & ", remote " & IIf(rl Is Nothing, "MISSING", "ok") & " " & Error$: Err.Clear
    If g Is Nothing Or rl Is Nothing Then Exit Function
    g.GravityBeginEdit
    g.SetGravitationalAcclerationValues 9.81 * ax, 0#, 9.81 * az
    ec = g.GravityEndEdit
    W "   gravity EndEdit=" & ec & " " & Error$: Err.Clear
    SetRemoteForce rl, mr * 9.81 * ax, 0#, mr * 9.81 * az
    Shot cs & "_01_setup"
    W "   solver start"
    ec = st.RunAnalysis
    W "   run ec=" & ec & " " & Error$: Err.Clear
    If ec <> 0 Then Exit Function
    Set st = FreshStudy()
    Set res = st.Results
    v = res.GetMinMaxStress(9, 0, 0, Nothing, 3, ec): vm = v(3)
    v = res.GetMinMaxDisplacement(3, 1, Nothing, 0, ec): ures = v(3)
    v = res.GetMinMaxDisplacement(2, 1, Nothing, 0, ec): uzmin = v(1)
    v = res.GetMinMaxDisplacement(0, 1, Nothing, 0, ec): uxmax = v(3)
    W "   results from study " & st.Name & " in " & part.GetTitle & ": vonMises max " & vm & " MPa | FOS " & Format(32.4 / vm, "0.0") & " | URES " & ures & " mm | UZ min " & uzmin & " | UX max " & uxmax & " " & Error$: Err.Clear
    If Abs(vm - 0.226909399) < 0.0000001 Then W "   !!! WARNING: identical to the TOWER LC1 result - results are NOT from the plate"
    CsvLine cs & "," & ax & "," & az & "," & vm & "," & Format(32.4 / vm, "0.0") & "," & ures & "," & uzmin & "," & uxmax
    ShowPlot res, "Stress1", cs & "_02_stress_vonMises"
    ShowPlot res, "Displacement1", cs & "_03_displacement"
    RunCase = True
End Function
Sub main()
    Dim ec As Long, mr As Double
    Set part = Application.SldWorks.ActiveDoc
    W "################ step10 v2 start, doc " & part.GetTitle
    mr = 0.5033   ' kg, rest of pod (step9 log: 503.3 g)
    CsvLine "--- step10 v2 run " & Format(Now, "yyyy-mm-dd hh:nn") & " (the PL_LC1 line above, from v1, equals the tower LC1 result and is INVALID)"
    RunCase "PL_LC1_bump_3g_down", 0#, -3#, mr
    RunCase "PL_LC2_braking_1g_fwd_plus_1g_down", 1#, -1#, mr
    RunCase "PL_LC3_severe_5g_down", 0#, -5#, mr
    Set part = Application.SldWorks.ActiveDoc
    part.Save3 1, ec, 0
    W "saved ec=" & ec
    W "################ step10 v2 end"
    MsgBox "step10 v2 finished - tell Claude"
End Sub
