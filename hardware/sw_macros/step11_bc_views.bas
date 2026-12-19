' step11 v2 - Z-UP views (v1 used SW named views = Y-up, model lay on its side). Clean BOUNDARY-CONDITION screenshots (fixtures + loads, NO result plot) for tower and adapter plate.
' Why a new study: the API has no "hide plot" call, so the solved studies always show a result plot. This macro makes a
' DISPLAY-ONLY study "BC_VIEW" in each part with the SAME faces/loads as the solved study (no mesh, no run), activates it,
' and saves 3 views per part. The solved studies (LC1_bump_3g, PLATE_all_cases) and their results are NOT changed.
' Values shown: tower = LC2 braking (1 g +X, 1 g down, camera + TF-Luna forces); plate = LC3 5 g down (+ rest-of-pod remote load).
' If BC_VIEW already exists it is reused (only screenshots). Log -> fea_v1\step11.txt, PNG -> fea_v1\screens\BC_*.png
' RUN: Tools > Macro > Run > step11.swp (VBA editor closed, do not touch the mouse until the message box).
Option Explicit
Dim part As Object
Dim swApp As Object
Dim rowConv As Integer   ' +1 = rotation rows are screen axes in model coords, -1 = columns (set by Calibrate)
Const BASE As String = "C:\Users\ahmed\Desktop\GP36_AI\hardware\"
Const LOGF As String = "C:\Users\ahmed\Desktop\GP36_AI\hardware\fea_v1\step11.txt"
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
Sub SaveDoc(what As String)
    Dim e As Long, wn As Long, ok As Boolean
    On Error Resume Next
    ok = part.Save3(1, e, wn)
    W "   " & what & " saved=" & ok & " e=" & e & " w=" & wn & " " & Error$: Err.Clear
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
Function StudyList(sm As Object) As String
    Dim i As Long, s As String
    On Error Resume Next
    For i = 0 To sm.StudyCount - 1
        s = s & sm.GetStudy(i).Name & "; "
    Next i
    StudyList = s
End Function
Function StudyIndex(sm As Object, nm As String) As Long
    Dim i As Long
    StudyIndex = -1
    On Error Resume Next
    For i = 0 To sm.StudyCount - 1
        If sm.GetStudy(i).Name = nm Then StudyIndex = i
    Next i
End Function
Sub SetPLA(st As Object)
    Dim solMgr As Object, comp As Object, sb As Object, mat As Object, ec As Long
    On Error Resume Next
    Set solMgr = st.SolidManager
    Set comp = solMgr.GetComponentAt(0, ec)
    Set sb = comp.GetSolidBodyAt(0, ec)
    Set mat = sb.GetDefaultMaterial
    mat.MaterialUnits = 0
    mat.SetPropertyByName "EX", 2150000000#, 0
    mat.SetPropertyByName "NUXY", 0.36, 0
    mat.SetPropertyByName "GXY", 790400000#, 0
    mat.SetPropertyByName "DENS", 1240#, 0
    mat.SetPropertyByName "SIGXT", 32400000#, 0
    mat.SetPropertyByName "SIGYLD", 32400000#, 0
    Err.Clear
    ec = sb.SetSolidBodyMaterial(mat)
    W "   material PLA ec=" & ec & " " & Error$: Err.Clear
End Sub
Sub AddGrav(lr As Object, gx As Double, gz As Double)
    Dim g As Object, ec As Long
    On Error Resume Next
    Set g = lr.AddGravity(part.FeatureByName("Front Plane"), ec)
    If g Is Nothing Then W "   gravity FAILED ec=" & ec & " " & Error$: Err.Clear: Exit Sub
    g.GravityBeginEdit
    g.SetGravitationalAcclerationValues gx, 0#, gz
    ec = g.GravityEndEdit
    W "   gravity (" & gx & ", 0, " & gz & ") m/s2 EndEdit=" & ec & " " & Error$: Err.Clear
End Sub
Sub AddSensorForce(lr As Object, nm As String, zc As Double, fN As Double)
    ' same faces as step5: pivot-hole faces at X 82.5, Y +-23, Z zc+1.7 (mm); per face, -Z
    Dim f1 As Object, f2 As Object, arr As Variant, frc As Object, ec As Long
    On Error Resume Next
    Set f1 = PickFace(82.5, 23, zc + 1.7)
    Set f2 = PickFace(82.5, -23, zc + 1.7)
    If f1 Is Nothing Or f2 Is Nothing Then W "   " & nm & " faces NOT FOUND": Exit Sub
    arr = Array(f1, f2)
    Set frc = lr.AddForce2(0, 0, (arr), part.FeatureByName("Front Plane"), ec)
    If frc Is Nothing Then W "   " & nm & " AddForce2 FAILED ec=" & ec & " " & Error$: Err.Clear: Exit Sub
    frc.ForceBeginEdit
    frc.SetForceComponentValues 0, 0, 1, 0#, 0#, -fN
    ec = frc.ForceEndEdit
    W "   " & nm & " force (0,0," & -fN & ") N per face, EndEdit=" & ec & " " & Error$: Err.Clear
End Sub
Function MakeOrGetBC(sm As Object, isNew As Boolean) As Object
    Dim ix As Long, ec As Long, st As Object
    On Error Resume Next
    ix = StudyIndex(sm, "BC_VIEW")
    If ix >= 0 Then
        isNew = False
    Else
        Set st = sm.CreateNewStudy3("BC_VIEW", 0, 0, ec)
        W "   CreateNewStudy3 BC_VIEW ec=" & ec & " " & Error$: Err.Clear
        isNew = True
        ix = StudyIndex(sm, "BC_VIEW")
    End If
    If ix < 0 Then W "   BC_VIEW NOT FOUND after create": Exit Function
    sm.ActiveStudy = ix
    Set MakeOrGetBC = sm.GetStudy(ix)
    W "   BC_VIEW index " & ix & ", new=" & isNew & ", active study now " & sm.ActiveStudy & " " & Error$: Err.Clear
End Function
Sub DoTower()
    Dim sm As Object, st As Object, lr As Object, isNew As Boolean, f As Object, arr As Variant, rs As Object, ec As Long
    On Error Resume Next
    W "=== TOWER"
    If Not OpenPart("tower.SLDPRT") Then W "   wrong document - tower skipped": Exit Sub
    Set sm = GetSM()
    W "   studies before: " & StudyList(sm) & " " & Error$: Err.Clear
    Set st = MakeOrGetBC(sm, isNew)
    If st Is Nothing Then Exit Sub
    If isNew Then
        SetPLA st
        Set lr = st.LoadsAndRestraintsManager
        Set f = PickFace(30, 0, 4)
        W "   fixture face " & IIf(f Is Nothing, "NOT FOUND", "area " & Format(f.GetArea * 1000000#, "0.0") & " mm2") & " " & Error$: Err.Clear
        arr = Array(f)
        Set rs = lr.AddRestraint(0, (arr), Nothing, ec)
        W "   fixture " & IIf(rs Is Nothing, "FAILED", "OK") & " ec=" & ec & " " & Error$: Err.Clear
        AddGrav lr, 9.81, -9.81
        AddSensorForce lr, "camera", 160, 0.3265
        AddSensorForce lr, "TF-Luna", 112, 0.2985
        W "   loads/restraints in BC_VIEW: " & lr.Count & " (expected 4)"
    End If
    W "   studies after: " & StudyList(sm)
    Calibrate
    Shot "BC_tower_01_iso", 1#, -1#, 0.8, 0#, 0#, 1#
    Shot "BC_tower_02_front", 0#, -1#, 0#, 0#, 0#, 1#
    Shot "BC_tower_03_iso_below", 1#, -1#, -0.7, 0#, 0#, 1#
    SaveDoc "tower"
End Sub
Sub SetRemoteForce(rl As Object, fx As Double, fy As Double, fz As Double)
    Dim ec As Long
    On Error Resume Next
    rl.RemoteLoadBeginEdit
    rl.SetForceOrTranslationValuesEx2 True, 1, fx, 1, fy, 1, fz
    ec = rl.RemoteLoadEndEdit
    W "   remote force (" & Format(fx, "0.000") & ", " & Format(fy, "0.000") & ", " & Format(fz, "0.000") & ") N, EndEdit=" & ec & " " & Error$: Err.Clear
End Sub
Sub DoPlate()
    Dim sm As Object, st As Object, lr As Object, isNew As Boolean, arr As Variant, rs As Object, ec As Long
    Dim f1 As Object, f2 As Object, f3 As Object, f4 As Object, ftop As Object, rl As Object
    Dim lx As Double, ly As Double, lz As Double
    On Error Resume Next
    W "=== ADAPTER PLATE"
    If Not OpenPart("adapter_plate.SLDPRT") Then W "   wrong document - plate skipped": Exit Sub
    Set sm = GetSM()
    W "   studies before: " & StudyList(sm) & " " & Error$: Err.Clear
    Set st = MakeOrGetBC(sm, isNew)
    If st Is Nothing Then Exit Sub
    If isNew Then
        SetPLA st
        Set lr = st.LoadsAndRestraintsManager
        Set f1 = PickFace(0, 30, -11): Set f2 = PickFace(0, -30, -11)
        Set f3 = PickFace(90, 30, -8): Set f4 = PickFace(90, -30, -8)
        W "   fixture faces: " & IIf(f1 Is Nothing, "-", "A") & IIf(f2 Is Nothing, "-", "B") & IIf(f3 Is Nothing, "-", "C") & IIf(f4 Is Nothing, "-", "D") & " " & Error$: Err.Clear
        arr = Array(f1, f2, f3, f4)
        Set rs = lr.AddRestraint(0, (arr), Nothing, ec)
        W "   fixture " & IIf(rs Is Nothing, "FAILED", "OK") & " ec=" & ec & " " & Error$: Err.Clear
        AddGrav lr, 0#, -49.05
        Set ftop = PickFace(-80, -20, 4)
        W "   top face " & IIf(ftop Is Nothing, "NOT FOUND", "area " & Format(ftop.GetArea * 1000000#, "0") & " mm2") & " " & Error$: Err.Clear
        arr = Array(ftop)
        Set rl = lr.AddRemoteLoad(0, (arr), 0, -3.2, -1.8, 54.3, ec)
        W "   remote load " & IIf(rl Is Nothing, "FAILED", "OK") & " ec=" & ec & " " & Error$: Err.Clear
        If Not rl Is Nothing Then
            rl.GetLocationValues lx, ly, lz
            W "   remote location read back " & lx & ", " & ly & ", " & lz & " " & Error$: Err.Clear
            SetRemoteForce rl, 0#, 0#, -0.5033 * 9.81 * 5
        End If
        W "   loads/restraints in BC_VIEW: " & lr.Count & " (expected 3)"
    End If
    W "   studies after: " & StudyList(sm)
    Calibrate
    Shot "BC_plate_01_iso", 1#, -1#, 0.8, 0#, 0#, 1#
    Shot "BC_plate_02_front", 0#, -1#, 0#, 0#, 0#, 1#
    Shot "BC_plate_03_iso_below", 1#, -1#, -0.7, 0#, 0#, 1#
    SaveDoc "plate"
End Sub
Sub main()
    Set swApp = Application.SldWorks
    W "################ step11 v2 start"
    DoTower
    DoPlate
    W "################ step11 end"
    MsgBox "step11 finished - tell Claude"
End Sub
