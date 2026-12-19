' fea_tower_setup - SOLIDWORKS 2025 Simulation macro (VBA, late binding: no References needed).
' Builds 3 static studies on the OPEN tower part (tower.step from hardware\cad_v5_3\out saved as tower_fea.sldprt):
'   material PLA (layer direction), fixed bottom of the tower foot, gravity (self weight) per load case, mesh, run.
' Camera and TF-Luna masses are added by hand after the macro (2 forces per study, values printed at the end).
' HOW TO RUN: open tower_fea.sldprt, Tools > Macro > New > save as fea_tower_setup.swp, paste this file, F5.
' A log is written to C:\Users\ahmed\Desktop\GP36_AI\hardware\fea_v1\macro_log.txt (send it to Claude if anything fails).
Option Explicit
Dim swApp As Object, part As Object, logTxt As String

Sub Lg(s As String)
    logTxt = logTxt & s & vbCrLf
    Debug.Print s
End Sub

Sub main()
    Set swApp = Application.SldWorks
    Set part = swApp.ActiveDoc
    If part Is Nothing Then MsgBox "Open tower_fea.sldprt first.": Exit Sub
    If part.GetType <> 1 Then MsgBox "The active document must be the PART tower_fea (not an assembly).": Exit Sub
    Dim cwCB As Object, cw As Object, actDoc As Object, smgr As Object
    Set cwCB = swApp.GetAddInObject("SldWorks.Simulation")
    If cwCB Is Nothing Then MsgBox "SOLIDWORKS Simulation add-in is not loaded (Tools > Add-Ins).": Exit Sub
    Set cw = cwCB.CosmosWorks
    Set actDoc = cw.ActiveDoc
    Set smgr = actDoc.StudyManager
    Lg "Part: " & part.GetTitle

    ' --- faces for the fixture: planar faces facing down (-Z) at the lowest Z of the body
    Dim bodies As Variant, body As Object, f As Object, n As Variant, bx As Variant
    Dim zMin As Double, faces() As Object, nf As Long, i As Long
    bodies = part.GetBodies2(0, True)
    If IsEmpty(bodies) Then Lg "ERROR: no solid body": GoTo Done
    Set body = bodies(0)
    zMin = 1E+30
    Set f = body.GetFirstFace
    Do While Not f Is Nothing
        bx = f.GetBox
        If bx(2) < zMin Then zMin = bx(2)
        Set f = f.GetNextFace
    Loop
    nf = 0
    Set f = body.GetFirstFace
    Do While Not f Is Nothing
        If f.GetSurface.IsPlane Then
            n = f.Normal
            bx = f.GetBox
            If n(2) < -0.99 And Abs(bx(5) - zMin) < 0.0002 Then
                ReDim Preserve faces(nf): Set faces(nf) = f: nf = nf + 1
            End If
        End If
        Set f = f.GetNextFace
    Loop
    Lg "Fixture faces found (bottom, -Z, z = " & Format(zMin * 1000, "0.00") & " mm): " & nf
    If nf = 0 Then Lg "ERROR: no bottom face found": GoTo Done

    ' --- load cases: name, gravity direction (reference plane), multiplier
    Dim names As Variant, planes As Variant, mult As Variant, k As Long
    names = Array("LC1_bump_3g_down", "LC2_braking_1g_forward", "LC3_severe_5g_down")
    planes = Array("Front Plane", "Right Plane", "Front Plane")   ' Front Plane normal = Z, Right Plane normal = X
    mult = Array(3#, 1#, 5#)
    For k = 0 To 2
        BuildStudy smgr, CStr(names(k)), CStr(planes(k)), CDbl(mult(k)), faces
    Next k
Done:
    Lg ""
    Lg "MANUAL STEP for each study (right-click External Loads > Force, 'Selected direction', reference = Front Plane for LC1/LC3, Right Plane for LC2):"
    Lg "  Camera pivot hole faces (top pair of holes on the side flanges, ~160 mm): LC1 0.653 N, LC2 0.218 N, LC3 1.089 N"
    Lg "  TF-Luna pivot hole faces (pair at ~112 mm):                              LC1 0.597 N, LC2 0.199 N, LC3 0.996 N"
    Lg "  (mass x g x multiplier: camera+bracket 22.2 g, TF-Luna+bracket 20.3 g; same direction as the gravity arrow). Then re-run the study."
    Dim fso As Integer
    fso = FreeFile
    Open "C:\Users\ahmed\Desktop\GP36_AI\hardware\fea_v1\macro_log.txt" For Output As #fso
    Print #fso, logTxt
    Close #fso
    MsgBox logTxt
End Sub

Sub BuildStudy(smgr As Object, sname As String, planeName As String, m As Double, faces() As Object)
    Dim ec As Long, st As Object, sm As Object, comp As Object, sb As Object, mat As Object
    Dim lr As Object, rs As Object, g As Object, ref As Object, msh As Object, v As Variant
    On Error Resume Next
    Lg "=== " & sname
    Set st = smgr.CreateNewStudy3(sname, 0, 0, ec)
    If st Is Nothing Then Lg "  ERROR create study (" & ec & ") " & Error$: Exit Sub
    Lg "  study created"
    ' material: PLA, weakest (layer) direction - PolyMax PLA TDS v5.4; Poisson ASSUMED 0.36
    Set sm = st.SolidManager
    Set comp = sm.GetComponentAt(0, ec)
    Set sb = comp.GetSolidBodyAt(0, ec)
    Set mat = sb.GetDefaultMaterial
    mat.MaterialUnits = 0
    mat.MaterialName = "PLA_FDM_Zdir"
    Err.Clear
    mat.SetPropertyByName "EX", 2150000000#, 0
    mat.SetPropertyByName "NUXY", 0.36, 0
    mat.SetPropertyByName "GXY", 790400000#, 0
    mat.SetPropertyByName "DENS", 1240#, 0
    mat.SetPropertyByName "SIGXT", 32400000#, 0
    mat.SetPropertyByName "SIGYLD", 32400000#, 0
    ec = sb.SetSolidBodyMaterial(mat)
    If Err.Number <> 0 Or ec <> 0 Then Lg "  ERROR material (" & ec & ") " & Error$: Err.Clear Else Lg "  material PLA set (E 2150 MPa, nu 0.36, rho 1240, strength 32.4 MPa)"
    ' fixture
    Set lr = st.LoadsAndRestraintsManager
    Dim va As Variant
    va = faces
    Set rs = lr.AddRestraint(0, va, Nothing, ec)
    If rs Is Nothing Then Lg "  ERROR fixture (" & ec & ") " & Error$: Err.Clear Else Lg "  fixture on " & (UBound(faces) + 1) & " bottom face(s)"
    ' gravity (self weight) x multiplier
    Set ref = part.FeatureByName(planeName)
    Set g = lr.AddGravity(ref, ec)
    If g Is Nothing Then
        Lg "  ERROR gravity (" & ec & ") " & Error$: Err.Clear
    Else
        g.GravityBeginEdit
        g.SetGravitationalAcclerationValues -9.81 * m, 0, 0
        g.GravityEndEdit
        Dim gx As Double, gy As Double, gz As Double
        g.GetGravitationalAcclerationValues gx, gy, gz
        Lg "  gravity on " & planeName & ": " & gx & ", " & gy & ", " & gz & " m/s2  (CHECK the arrow: down for LC1/LC3, forward +X for LC2)"
    End If
    ' mesh (2nd order tets, 3 mm, tol 0.15 mm) and run
    Set msh = st.Mesh
    msh.Quality = 1
    ec = st.CreateMesh(0, 3#, 0.15)
    If ec <> 0 Then Lg "  ERROR mesh (" & ec & ")" Else Lg "  mesh OK (3 mm)"
    ec = st.RunAnalysis
    If ec <> 0 Then Lg "  ERROR run (" & ec & ")" Else Lg "  run OK (self weight only - add the 2 forces and re-run)"
    Err.Clear
End Sub
