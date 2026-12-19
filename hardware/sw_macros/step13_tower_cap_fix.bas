' step13 - redo of step12 part 1. step12 picked the cap top face by POINT and got the wrong face (7208.6 mm2 flange side
' face instead of the 530 mm2 top U-face) in study LC1_bump_3g -> step12 CAP_* results INVALID.
' Here the 3 cap faces are found by GEOMETRY (loop over body faces: top = plane Z 179, area 530 mm2; holes = cylinders
' area 53.4 mm2 centred at Y +-12, Z 174), the old cap load is deleted, the new one added, then LC2, LC3, LC1 re-run.
' Cap: 16.1 g at COM (71.4, 0, 182.8) mm (as step12). Results -> fea_v1\step13.txt, results_summary.csv rows after
' "--- step13", screens CAPv2_*.  BC_VIEW is not touched (step12 BC_VIEW faces were correct: 530 mm2).
' RUN: Tools > Macro > Run > step13.swp (VBA editor closed, mouse on the taskbar).
Option Explicit
Dim part As Object
Dim swApp As Object
Dim rowConv As Integer
Const BASE As String = "C:\Users\ahmed\Desktop\GP36_AI\hardware\"
Const LOGF As String = "C:\Users\ahmed\Desktop\GP36_AI\hardware\fea_v1\step13.txt"
Const CSVF As String = "C:\Users\ahmed\Desktop\GP36_AI\hardware\fea_v1\results_summary.csv"
Const MCAP As Double = 0.0161
Const MCAM As Double = 0.0222
Const MLUN As Double = 0.0203
Sub W(s As String)
    Dim h As Integer: h = FreeFile
    Open LOGF For Append As #h
    Print #h, Format(Now, "hh:nn:ss") & "  " & s
    Close #h
End Sub
Sub Pause(sec As Single)
    Dim tEnd As Single: tEnd = Timer + sec
    Do While Timer < tEnd: DoEvents: Loop
End Sub
Sub Calibrate()
    ' SW *Top view: screen right = model +X, screen up = model -Z (SW default Y-up frame). Read its matrix to learn the convention.
    Dim v As Variant
    On Error Resume Next
    part.ShowNamedView2 "*Top", 5
    v = part.ActiveView.Orientation3.ArrayData
    W "   *Top matrix: " & Format(v(0), "0.00") & " " & Format(v(1), "0.00") & " " & Format(v(2), "0.00") & " | " & Format(v(3), "0.00") & " " & Format(v(4), "0.00") & " " & Format(v(5), "0.00") & " | " & Format(v(6), "0.00") & " " & Format(v(7), "0.00") & " " & Format(v(8), "0.00") & " " & Error$: Err.Clear
    If v(5) < -0.5 Then
        rowConv = 1
    ElseIf v(5) > 0.5 Then
        rowConv = -1
    Else
        rowConv = 0
    End If
    W "   matrix convention = " & rowConv & " (1 rows, -1 columns, 0 UNKNOWN)"
End Sub
Sub ViewZUp(dx As Double, dy As Double, dz As Double, ux As Double, uy As Double, uz As Double)
    ' d = direction from model to eye, u = wanted screen-up (model coords). screen x = y cross d.
    Dim n As Double, yx As Double, yy As Double, yz As Double, xx As Double, xy As Double, xz As Double, t As Double
    Dim a(15) As Double, i As Long, mu As Object, tf As Object, v As Variant
    On Error Resume Next
    n = Sqr(dx * dx + dy * dy + dz * dz): dx = dx / n: dy = dy / n: dz = dz / n
    t = ux * dx + uy * dy + uz * dz
    yx = ux - t * dx: yy = uy - t * dy: yz = uz - t * dz
    n = Sqr(yx * yx + yy * yy + yz * yz): yx = yx / n: yy = yy / n: yz = yz / n
    xx = yy * dz - yz * dy: xy = yz * dx - yx * dz: xz = yx * dy - yy * dx
    If rowConv = -1 Then
        a(0) = xx: a(1) = yx: a(2) = dx: a(3) = xy: a(4) = yy: a(5) = dy: a(6) = xz: a(7) = yz: a(8) = dz
    Else
        a(0) = xx: a(1) = xy: a(2) = xz: a(3) = yx: a(4) = yy: a(5) = yz: a(6) = dx: a(7) = dy: a(8) = dz
    End If
    a(12) = 1#
    Set mu = swApp.GetMathUtility
    Set tf = mu.CreateTransform((a))
    Dim mv As Object
    Set mv = part.ActiveView
    Err.Clear
    Set mv.Orientation3 = tf
    If Err.Number <> 0 Then W "   Set Orientation3 failed (" & Error$ & "), trying plain assignment": Err.Clear: mv.Orientation3 = tf
    W "   orientation assign " & Error$: Err.Clear
    mv.GraphicsRedraw Nothing
    Err.Clear
    v = mv.Orientation3.ArrayData
    W "   view set, read back: " & Format(v(0), "0.00") & " " & Format(v(1), "0.00") & " " & Format(v(2), "0.00") & " | " & Format(v(3), "0.00") & " " & Format(v(4), "0.00") & " " & Format(v(5), "0.00") & " | " & Format(v(6), "0.00") & " " & Format(v(7), "0.00") & " " & Format(v(8), "0.00") & " " & Error$: Err.Clear
End Sub
Function PickFace(x As Double, y As Double, z As Double) As Object
    ' x, y, z in mm
    part.ClearSelection2 True
    part.Extension.SelectByID2 "", "FACE", x / 1000, y / 1000, z / 1000, False, 0, Nothing, 0
    Set PickFace = part.SelectionManager.GetSelectedObject6(1, -1)
    part.ClearSelection2 True
End Function
Function OpenPart(fileName As String) As Boolean
    Dim e As Long, wn As Long, d As Object
    On Error Resume Next
    Set d = swApp.OpenDoc6(BASE & "fea_v1\" & fileName, 1, 1, "", e, wn)
    If d Is Nothing Then W "   OPEN FAILED " & fileName & " e=" & e & " " & Error$: Err.Clear: Exit Function
    swApp.ActivateDoc3 d.GetTitle, False, 0, e
    Pause 2
    Set part = swApp.ActiveDoc
    W "   active doc now: " & part.GetTitle & " (wanted " & fileName & ") " & Error$: Err.Clear
    OpenPart = (InStr(1, part.GetTitle, Replace(fileName, ".SLDPRT", ""), vbTextCompare) > 0)
End Function
Function GetSM() As Object
    Dim cw As Object
    On Error Resume Next
    Set cw = swApp.GetAddInObject("SldWorks.Simulation").CosmosWorks
    Set GetSM = cw.ActiveDoc.StudyManager
    Err.Clear
End Function
Function StudyIndex(sm As Object, nm As String) As Long
    Dim i As Long
    StudyIndex = -1
    On Error Resume Next
    For i = 0 To sm.StudyCount - 1
        If sm.GetStudy(i).Name = nm Then StudyIndex = i
    Next i
End Function
Sub SaveDoc(what As String)
    Dim e As Long, wn As Long, ok As Boolean
    On Error Resume Next
    ok = part.Save3(1, e, wn)
    W "   " & what & " saved=" & ok & " e=" & e & " w=" & wn & " " & Error$: Err.Clear
End Sub
Sub SetRemoteForce(rl As Object, fx As Double, fy As Double, fz As Double)
    Dim ec As Long
    On Error Resume Next
    rl.RemoteLoadBeginEdit
    rl.SetForceOrTranslationValuesEx2 True, 1, fx, 1, fy, 1, fz
    ec = rl.RemoteLoadEndEdit
    W "   remote force (" & Format(fx, "0.000") & ", " & Format(fy, "0.000") & ", " & Format(fz, "0.000") & ") N, EndEdit=" & ec & " " & Error$: Err.Clear
End Sub
Sub Shot(nm As String, dx As Double, dy As Double, dz As Double, ux As Double, uy As Double, uz As Double)
    Dim cmd As String
    On Error Resume Next
    ViewZUp dx, dy, dz, ux, uy, uz
    part.ViewZoomtofit2
    part.GraphicsRedraw2
    Pause 2
    cmd = "powershell -NoProfile -ExecutionPolicy Bypass -File """ & BASE & "sw_macros\fullscreen_shot.ps1"" -out """ & BASE & "fea_v1\screens\" & nm & ".png"""
    CreateObject("WScript.Shell").Run cmd, 0, True
    W "   screenshot " & nm & ".png (eye dir " & dx & "," & dy & "," & dz & ") " & Error$: Err.Clear
End Sub
Sub CsvLine(s As String)
    Dim h As Integer: h = FreeFile
    Open CSVF For Append As #h
    Print #h, s
    Close #h
End Sub
Function GetStudyByName(nm As String) As Object
    ' re-acquire after every solve (lesson 6)
    Dim sm As Object, ix As Long
    On Error Resume Next
    Set part = swApp.ActiveDoc
    Set sm = GetSM()
    ix = StudyIndex(sm, nm)
    If ix < 0 Then Exit Function
    sm.ActiveStudy = ix
    Set GetStudyByName = sm.GetStudy(ix)
    Err.Clear
End Function
Sub FindLoads(st As Object, g As Object, fCam As Object, fLun As Object, rl As Object)
    Dim lr As Object, i As Long, o As Object, ec As Long, nm As String
    On Error Resume Next
    Set g = Nothing: Set fCam = Nothing: Set fLun = Nothing: Set rl = Nothing
    Set lr = st.LoadsAndRestraintsManager
    For i = 0 To lr.Count - 1
        Set o = lr.GetLoadsAndRestraints(i, ec)
        nm = o.Name
        If Left(nm, 7) = "Gravity" Then Set g = o
        If Left(nm, 5) = "Force" Then
            If fCam Is Nothing Then Set fCam = o Else Set fLun = o
        End If
        If InStr(1, nm, "Remote", vbTextCompare) > 0 Then Set rl = o
    Next i
    Err.Clear
End Sub
Function ListLoads(st As Object) As String
    Dim lr As Object, i As Long, o As Object, ec As Long, s As String
    On Error Resume Next
    Set lr = st.LoadsAndRestraintsManager
    For i = 0 To lr.Count - 1
        Set o = lr.GetLoadsAndRestraints(i, ec)
        s = s & o.Name & "; "
    Next i
    ListLoads = s
End Function
Sub FindCapFaces(fTop As Object, h1 As Object, h2 As Object)
    ' search all faces of the body by area and position (no picking by point)
    Dim bodies As Variant, fcs As Variant, i As Long, f As Object, ar As Double, bx As Variant, cy As Double, cz As Double, n As Long
    On Error Resume Next
    Set fTop = Nothing: Set h1 = Nothing: Set h2 = Nothing
    bodies = part.GetBodies2(0, True)
    fcs = bodies(0).GetFaces
    For i = 0 To UBound(fcs)
        Set f = fcs(i)
        ar = f.GetArea * 1000000#
        bx = f.GetBox
        If Abs(ar - 530#) < 2# And Abs(bx(2) - 0.179) < 0.0001 And Abs(bx(5) - 0.179) < 0.0001 Then Set fTop = f: n = n + 1
        If Abs(ar - 53.4) < 1# Then
            cy = (bx(1) + bx(4)) / 2: cz = (bx(2) + bx(5)) / 2
            If Abs(cz - 0.174) < 0.0005 And bx(0) > 0.052 And bx(3) < 0.058 Then
                If Abs(cy + 0.012) < 0.0005 Then Set h1 = f
                If Abs(cy - 0.012) < 0.0005 Then Set h2 = f
            End If
        End If
    Next i
    W "   faces scanned " & (UBound(fcs) + 1) & " (expect 178), top-face candidates " & n & " " & Error$: Err.Clear
End Sub
Function AddCapLoad(st As Object) As Object
    Dim lr As Object, fTop As Object, h1 As Object, h2 As Object, arr As Variant, rl As Object, ec As Long
    Dim lx As Double, ly As Double, lz As Double
    On Error Resume Next
    Set lr = st.LoadsAndRestraintsManager
    FindCapFaces fTop, h1, h2
    W "   cap faces: top " & IIf(fTop Is Nothing, "NOT FOUND", "area " & Format(fTop.GetArea * 1000000#, "0.0") & " mm2 (expect 530)") & _
      ", hole A " & IIf(h1 Is Nothing, "NOT FOUND", Format(h1.GetArea * 1000000#, "0.0") & " mm2") & _
      ", hole B " & IIf(h2 Is Nothing, "NOT FOUND", Format(h2.GetArea * 1000000#, "0.0") & " mm2") & " " & Error$: Err.Clear
    If fTop Is Nothing Or h1 Is Nothing Or h2 Is Nothing Then Exit Function
    arr = Array(fTop, h1, h2)
    Set rl = lr.AddRemoteLoad(0, (arr), 0, 71.4, 0#, 182.8, ec)
    W "   cap remote load " & IIf(rl Is Nothing, "FAILED", "OK") & " ec=" & ec & " " & Error$: Err.Clear
    If rl Is Nothing Then Exit Function
    rl.GetLocationValues lx, ly, lz
    W "   cap location read back " & lx & ", " & ly & ", " & lz & " mm " & Error$: Err.Clear
    Set AddCapLoad = rl
End Function
Sub SetForce(f As Object, nm As String, fx As Double, fz As Double)
    Dim ec As Long
    On Error Resume Next
    f.ForceBeginEdit
    f.SetForceComponentValues IIf(fx <> 0, 1, 0), 0, 1, fx, 0#, fz
    ec = f.ForceEndEdit
    W "   " & nm & " per face (" & Format(fx, "0.0000") & ", 0, " & Format(fz, "0.0000") & ") N, EndEdit=" & ec & " " & Error$: Err.Clear
End Sub
Sub ApplyCase(st As Object, ax As Double, az As Double) 
    Dim g As Object, fCam As Object, fLun As Object, rl As Object, ec As Long
    On Error Resume Next
    FindLoads st, g, fCam, fLun, rl
    W "   loads: gravity " & IIf(g Is Nothing, "MISSING", g.Name) & ", camera " & IIf(fCam Is Nothing, "MISSING", fCam.Name) & ", TF-Luna " & IIf(fLun Is Nothing, "MISSING", fLun.Name) & ", cap " & IIf(rl Is Nothing, "MISSING", rl.Name)
    If g Is Nothing Or fCam Is Nothing Or fLun Is Nothing Or rl Is Nothing Then Exit Sub
    g.GravityBeginEdit
    g.SetGravitationalAcclerationValues 9.81 * ax, 0#, 9.81 * az
    ec = g.GravityEndEdit
    W "   gravity (" & 9.81 * ax & ", 0, " & 9.81 * az & ") EndEdit=" & ec & " " & Error$: Err.Clear
    SetForce fCam, "camera", MCAM * 9.81 * ax / 2, MCAM * 9.81 * az / 2
    SetForce fLun, "TF-Luna", MLUN * 9.81 * ax / 2, MLUN * 9.81 * az / 2
    SetRemoteForce rl, MCAP * 9.81 * ax, 0#, MCAP * 9.81 * az
End Sub
Sub ShowPlot(res As Object, plotName As String, shotName As String)
    Dim pl As Object, ec As Long
    On Error Resume Next
    Set pl = res.GetPlot(plotName, ec)
    If pl Is Nothing Then W "   plot " & plotName & " not found " & Error$: Err.Clear: Exit Sub
    pl.ActivatePlot
    Shot shotName, 1#, -1#, 0.8, 0#, 0#, 1#
End Sub
Function RunCase(cs As String, ax As Double, az As Double, doShots As Boolean) As Boolean
    Dim st As Object, ec As Long, res As Object, v As Variant
    Dim vm As Double, ures As Double, uxmin As Double, uxmax As Double, uzmin As Double, uzmax As Double
    On Error Resume Next
    W "=== " & cs & "  (ax " & ax & " g, az " & az & " g)"
    Set st = GetStudyByName("LC1_bump_3g")
    If st Is Nothing Then W "   STUDY LC1_bump_3g NOT FOUND in " & part.GetTitle: Exit Function
    W "   doc " & part.GetTitle & ", study " & st.Name & ", mesh nodes " & st.Mesh.NodeCount & " (expect 29159) " & Error$: Err.Clear
    ApplyCase st, ax, az
    W "   solver start"
    ec = st.RunAnalysis
    W "   run ec=" & ec & " " & Error$: Err.Clear
    If ec <> 0 Then Exit Function
    Set st = GetStudyByName("LC1_bump_3g")
    Set res = st.Results
    v = res.GetMinMaxStress(9, 0, 0, Nothing, 3, ec): vm = v(3)
    v = res.GetMinMaxDisplacement(3, 1, Nothing, 0, ec): ures = v(3)
    v = res.GetMinMaxDisplacement(0, 1, Nothing, 0, ec): uxmin = v(1): uxmax = v(3)
    v = res.GetMinMaxDisplacement(2, 1, Nothing, 0, ec): uzmin = v(1): uzmax = v(3)
    W "   results from study " & st.Name & " in " & part.GetTitle & ": vonMises max " & vm & " MPa | FOS " & Format(32.4 / vm, "0.0") & " | URES max " & ures & " mm | UX " & uxmin & " .. " & uxmax & " | UZ " & uzmin & " .. " & uzmax & " " & Error$: Err.Clear
    If Abs(vm - 0.496618062) < 0.0000001 Or Abs(vm - 0.378182352) < 0.0000001 Or Abs(vm - 0.226909399) < 0.0000001 Or Abs(vm - 0.604201257) < 0.0000001 Or Abs(vm - 0.444437057) < 0.0000001 Or Abs(vm - 0.26666224) < 0.0000001 Then W "   !!! WARNING: identical to a step7 result (without cap) - cap load NOT active"
    CsvLine cs & "," & ax & "," & az & "," & vm & "," & Format(32.4 / vm, "0.0") & "," & ures & "," & uxmin & "," & uxmax & "," & uzmin & "," & uzmax
    If doShots Then
        ShowPlot res, "Stress1", cs & "_02_stress_vonMises"
        ShowPlot res, "Displacement1", cs & "_03_displacement"
    End If
    RunCase = True
End Function
Sub main()
    Dim st As Object, g As Object, fCam As Object, fLun As Object, rl As Object, lr As Object, nm As String, r As Long
    Set swApp = Application.SldWorks
    On Error Resume Next
    W "################ step13 start"
    If Not OpenPart("tower.SLDPRT") Then W "wrong document - stop": GoTo Fin
    Calibrate
    Set st = GetStudyByName("LC1_bump_3g")
    If st Is Nothing Then W "STUDY LC1_bump_3g NOT FOUND": GoTo Fin
    W "LC1_bump_3g items before: " & ListLoads(st)
    FindLoads st, g, fCam, fLun, rl
    If Not rl Is Nothing Then
        nm = rl.Name
        Set lr = st.LoadsAndRestraintsManager
        Err.Clear
        r = lr.DeleteLoadsAndRestraints(nm)
        W "   deleted old cap load " & nm & " result=" & r & " " & Error$: Err.Clear
        Set st = GetStudyByName("LC1_bump_3g")
        FindLoads st, g, fCam, fLun, rl
        If Not rl Is Nothing Then W "old cap load still present - stop": GoTo Fin
    End If
    Set rl = AddCapLoad(st)
    If rl Is Nothing Then W "cap load missing - stop": GoTo Fin
    W "LC1_bump_3g items after: " & ListLoads(st)
    CsvLine "--- step13 run " & Format(Now, "yyyy-mm-dd hh:nn") & ": tower WITH tower cap 16.1 g, cap faces found by geometry (top 530 mm2 + 2 holes). The step12 CAP_* rows above are INVALID (cap load on the wrong face)"
    RunCase "CAPv2_LC2_braking_1g_fwd_plus_1g_down", 1#, -1#, True
    RunCase "CAPv2_LC3_severe_5g_down", 0#, -5#, True
    RunCase "CAPv2_LC1_bump_3g_down", 0#, -3#, True
    SaveDoc "tower"
Fin:
    W "################ step13 end"
    MsgBox "step13 finished - tell Claude"
End Sub
