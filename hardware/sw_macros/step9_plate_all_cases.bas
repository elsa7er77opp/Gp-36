' step9 - adapter plate FEA, all load cases, by code. Open fea_v1\adapter_plate.SLDPRT first (step8 saved it).
' Model: plate PLA (same props as tower). Fixture = both dovetail rail bottoms (Z -11) + rail front ends (X 90, front stop).
' Loads: plate self-weight (gravity x case) + the REST of the pod (672.6 g total - plate) as ONE remote "direct" load on the
'        plate top face at the rest-of-pod centre of mass (computed here from v5_3_report.json pod COM and the plate COM).
' Cases: LC1 3 g down, LC2 1 g forward (+X) + 1 g down, LC3 5 g down. Mesh is made by RunAnalysis (no CreateMesh).
' Remote-load force setter is tried in 3 API versions; each try is logged. Results -> fea_v1\step9.txt, plate_results.csv,
' screens\PL_*.png.  RUN: Tools > Macro > Run > step9.swp (VBA editor closed, do not touch the mouse).
Option Explicit
Dim part As Object
Const LOGF As String = "C:\Users\ahmed\Desktop\GP36_AI\hardware\fea_v1\step9.txt"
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
Function RunCase(st As Object, g As Object, rl As Object, mr As Double, cs As String, ax As Double, az As Double) As Boolean
    Dim ec As Long, res As Object, v As Variant, vm As Double, ures As Double, uzmin As Double, uxmax As Double
    On Error Resume Next
    W "=== " & cs & " (ax " & ax & " g, az " & az & " g)"
    g.GravityBeginEdit
    g.SetGravitationalAcclerationValues 9.81 * ax, 0#, 9.81 * az
    ec = g.GravityEndEdit
    W "   gravity EndEdit=" & ec & " " & Error$: Err.Clear
    SetRemoteForce rl, mr * 9.81 * ax, 0#, mr * 9.81 * az
    Shot cs & "_01_setup"
    W "   solver start"
    ec = st.RunAnalysis
    W "   run ec=" & ec & " nodes=" & st.Mesh.NodeCount & " elements=" & st.Mesh.ElementCount & " " & Error$: Err.Clear
    If ec <> 0 Then Exit Function
    Set res = st.Results
    v = res.GetMinMaxStress(9, 0, 0, Nothing, 3, ec): vm = v(3)
    v = res.GetMinMaxDisplacement(3, 1, Nothing, 0, ec): ures = v(3)
    v = res.GetMinMaxDisplacement(2, 1, Nothing, 0, ec): uzmin = v(1)
    v = res.GetMinMaxDisplacement(0, 1, Nothing, 0, ec): uxmax = v(3)
    W "   vonMises max " & vm & " MPa | FOS " & Format(32.4 / vm, "0.0") & " | URES " & ures & " mm | UZ min " & uzmin & " | UX max " & uxmax & " " & Error$: Err.Clear
    CsvLine cs & "," & ax & "," & az & "," & vm & "," & Format(32.4 / vm, "0.0") & "," & ures & "," & uzmin & "," & uxmax
    ShowPlot res, "Stress1", cs & "_02_stress_vonMises"
    ShowPlot res, "Displacement1", cs & "_03_displacement"
    RunCase = True
End Function
Sub main()
    Dim swApp As Object, cw As Object, sm As Object, st As Object, lr As Object, ec As Long
    Set swApp = Application.SldWorks
    Set part = swApp.ActiveDoc
    On Error Resume Next
    W "################ step9 start, doc " & part.GetTitle
    ' masses and centres of mass (mm, g)
    Dim mp As Object, cm As Variant, mPl As Double, mPod As Double, mr As Double, rx As Double, ry As Double, rz As Double
    Set mp = part.Extension.CreateMassProperty
    cm = mp.CenterOfMass
    mPl = mp.Volume * 1240# * 1000#
    mPod = 672.6
    mr = mPod - mPl
    rx = (mPod * -0.94 - mPl * cm(0) * 1000) / mr
    ry = (mPod * -1.36 - mPl * cm(1) * 1000) / mr
    rz = (mPod * 40.49 - mPl * cm(2) * 1000) / mr
    W "plate " & Format(mPl, "0.0") & " g at (" & Format(cm(0) * 1000, "0.0") & ", " & Format(cm(1) * 1000, "0.0") & ", " & Format(cm(2) * 1000, "0.0") & ") mm; rest of pod " & Format(mr, "0.0") & " g at (" & Format(rx, "0.0") & ", " & Format(ry, "0.0") & ", " & Format(rz, "0.0") & ") mm " & Error$: Err.Clear
    mr = mr / 1000#
    ' study
    Set cw = swApp.GetAddInObject("SldWorks.Simulation").CosmosWorks
    Set sm = cw.ActiveDoc.StudyManager
    Set st = sm.CreateNewStudy3("PLATE_all_cases", 0, 0, ec)
    If st Is Nothing Then W "study FAILED ec=" & ec & " " & Error$: GoTo Fin
    W "study created ec=" & ec
    ' material
    Dim solMgr As Object, comp As Object, sb As Object, mat As Object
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
    W "material ec=" & ec & " " & Error$: Err.Clear
    ' fixture: rail bottoms + rail front ends
    Dim f1 As Object, f2 As Object, f3 As Object, f4 As Object, arr As Variant, rs As Object
    Set lr = st.LoadsAndRestraintsManager
    Set f1 = PickFace(0, 30, -11): Set f2 = PickFace(0, -30, -11)
    Set f3 = PickFace(90, 30, -8): Set f4 = PickFace(90, -30, -8)
    W "fixture faces: " & IIf(f1 Is Nothing, "-", "A") & IIf(f2 Is Nothing, "-", "B") & IIf(f3 Is Nothing, "-", "C") & IIf(f4 Is Nothing, "-", "D") & " " & Error$: Err.Clear
    arr = Array(f1, f2, f3, f4)
    Set rs = lr.AddRestraint(0, (arr), Nothing, ec)
    W "fixture " & IIf(rs Is Nothing, "FAILED", "OK") & " ec=" & ec & " " & Error$: Err.Clear
    ' gravity
    Dim g As Object
    Set g = lr.AddGravity(part.FeatureByName("Front Plane"), ec)
    W "gravity " & IIf(g Is Nothing, "FAILED", "OK") & " ec=" & ec & " " & Error$: Err.Clear
    ' remote load (type 0 = direct load, location units 0 = mm) on the plate top face
    Dim ftop As Object, rl As Object, lx As Double, ly As Double, lz As Double
    Set ftop = PickFace(-80, -20, 4)
    W "top face " & IIf(ftop Is Nothing, "NOT FOUND", "area " & Format(ftop.GetArea * 1000000#, "0") & " mm2") & " " & Error$: Err.Clear
    arr = Array(ftop)
    Set rl = lr.AddRemoteLoad(0, (arr), 0, rx, ry, rz, ec)
    W "remote load " & IIf(rl Is Nothing, "FAILED", "OK") & " ec=" & ec & " " & Error$: Err.Clear
    If rl Is Nothing Or g Is Nothing Or rs Is Nothing Then GoTo Fin
    rl.GetLocationValues lx, ly, lz
    W "remote location read back: " & lx & ", " & ly & ", " & lz & " (unit code " & rl.LocationUnit & "), force unit code " & rl.ForceOrTranslationUnit & " " & Error$: Err.Clear
    If Dir(CSVF) = "" Then CsvLine "case,ax_g,az_g,vonMises_max_MPa,FOS_vs_32.4MPa,URES_max_mm,UZ_min_mm,UX_max_mm"
    RunCase st, g, rl, mr, "PL_LC1_bump_3g_down", 0#, -3#
    RunCase st, g, rl, mr, "PL_LC2_braking_1g_fwd_plus_1g_down", 1#, -1#
    RunCase st, g, rl, mr, "PL_LC3_severe_5g_down", 0#, -5#
Fin:
    part.Save3 1, ec, 0
    W "saved ec=" & ec
    W "################ step9 end"
    MsgBox "step9 finished - tell Claude"
End Sub
