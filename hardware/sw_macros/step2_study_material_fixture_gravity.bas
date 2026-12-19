' step2 - creates ONE study (LC1_bump_3g) on the open tower part:
'   material PLA (custom), fixture on the foot bottom face, gravity 3 g down. NO mesh, NO run.
' Log: C:\Users\ahmed\Desktop\GP36_AI\hardware\fea_v1\step2.txt
' Facts from probe1 (2026-11-29): mm, Z up, foot bottom = plane n(0,0,-1) at Z 4 mm, area 1481.8 mm2.
Option Explicit
Dim t As String
Sub W(s As String)
    t = t & s & vbCrLf
End Sub
Sub main()
    Dim swApp As Object, part As Object, cw As Object, sm As Object
    Dim st As Object, ec As Long
    Set swApp = Application.SldWorks
    Set part = swApp.ActiveDoc
    If part Is Nothing Then MsgBox "Open tower.SLDPRT first": Exit Sub
    On Error Resume Next
    Set cw = swApp.GetAddInObject("SldWorks.Simulation").CosmosWorks
    Set sm = cw.ActiveDoc.StudyManager
    W "Studies before: " & sm.StudyCount & " " & Error$: Err.Clear

    ' 1) study
    Set st = sm.CreateNewStudy3("LC1_bump_3g", 0, 0, ec)
    If st Is Nothing Then W "1 STUDY FAILED ec=" & ec & " " & Error$: GoTo Fin
    W "1 study OK, ec=" & ec

    ' 2) material
    Dim sb As Object, mat As Object
    Set sb = st.SolidManager.GetComponentAt(0, ec).GetSolidBodyAt(0, ec)
    W "2a solid body " & IIf(sb Is Nothing, "NOT FOUND", "OK") & " ec=" & ec & " " & Error$: Err.Clear
    Set mat = sb.GetDefaultMaterial
    W "2b default material object " & IIf(mat Is Nothing, "NOT FOUND", "OK") & " " & Error$: Err.Clear
    mat.MaterialUnits = 0
    mat.MaterialName = "PLA_FDM"
    mat.SetPropertyByName "EX", 2150000000#, 0
    mat.SetPropertyByName "NUXY", 0.36, 0
    mat.SetPropertyByName "GXY", 790400000#, 0
    mat.SetPropertyByName "DENS", 1240#, 0
    mat.SetPropertyByName "SIGXT", 32400000#, 0
    mat.SetPropertyByName "SIGYLD", 32400000#, 0
    W "2c properties set " & Error$: Err.Clear
    ec = sb.SetSolidBodyMaterial(mat)
    W "2d SetSolidBodyMaterial ec=" & ec & " " & Error$: Err.Clear

    ' 3) fixture: plane faces with normal -Z at the lowest Z
    Dim bodies As Variant, b As Object, fc As Object, n As Variant, bx As Variant
    Dim fx() As Object, nf As Long, zmin As Double, va As Variant
    bodies = part.GetBodies2(0, True)
    Set b = bodies(0)
    bx = b.GetBodyBox: zmin = bx(2)
    Set fc = b.GetFirstFace
    Do While Not fc Is Nothing
        If fc.GetSurface.IsPlane Then
            n = fc.Normal: bx = fc.GetBox
            If n(2) < -0.99 And Abs(bx(5) - zmin) < 0.0001 Then
                ReDim Preserve fx(nf): Set fx(nf) = fc: nf = nf + 1
                W "3a fixture face area " & Format(fc.GetArea * 1000000#, "0.0") & " mm2 at Z " & Format(zmin * 1000, "0.00")
            End If
        End If
        Set fc = fc.GetNextFace
    Loop
    va = fx
    Dim rs As Object
    Set rs = st.LoadsAndRestraintsManager.AddRestraint(0, va, Nothing, ec)
    W "3b fixture " & IIf(rs Is Nothing, "FAILED", "OK") & " ec=" & ec & " " & Error$: Err.Clear

    ' 4) gravity 3 g, reference Front Plane (normal = model Z)
    Dim ft As Object, g As Object, gx As Double, gy As Double, gz As Double
    Set ft = part.FeatureByName("Front Plane")
    Set g = st.LoadsAndRestraintsManager.AddGravity(ft, ec)
    If g Is Nothing Then
        W "4a gravity with Feature FAILED ec=" & ec & " " & Error$: Err.Clear
        Set g = st.LoadsAndRestraintsManager.AddGravity(ft.GetSpecificFeature2, ec)
        W "4b gravity with RefPlane " & IIf(g Is Nothing, "FAILED", "OK") & " ec=" & ec & " " & Error$: Err.Clear
    Else
        W "4a gravity OK ec=" & ec
    End If
    If Not g Is Nothing Then
        g.GetGravitationalAcclerationValues gx, gy, gz
        W "4c default values: " & gx & ", " & gy & ", " & gz & " " & Error$: Err.Clear
        g.GravityBeginEdit
        g.SetGravitationalAcclerationValues -29.43, 0, 0
        ec = g.GravityEndEdit
        g.GetGravitationalAcclerationValues gx, gy, gz
        W "4d after edit (ec=" & ec & "): " & gx & ", " & gy & ", " & gz & " " & Error$: Err.Clear
    End If
Fin:
    W "Studies after: " & sm.StudyCount
    part.Save3 1, ec, 0
    W "saved ec=" & ec
    Dim h As Integer: h = FreeFile
    Open "C:\Users\ahmed\Desktop\GP36_AI\hardware\fea_v1\step2.txt" For Output As #h
    Print #h, t
    Close #h
    MsgBox t
End Sub
