' step3 - fixes the 2 failed items of step2 in the EXISTING study LC1_bump_3g.
'  material: keep every COM object in its own variable (step2 chained calls -> "object disconnected").
'  fixture : select the foot bottom face by a point (X 30, Y 0, Z 4 mm) like the official SW example.
' Log: C:\Users\ahmed\Desktop\GP36_AI\hardware\fea_v1\step3.txt
Option Explicit
Dim t As String
Sub W(s As String)
    t = t & s & vbCrLf
End Sub
Sub main()
    Dim swApp As Object, part As Object, cwAdd As Object, cw As Object, cdoc As Object, sm As Object
    Dim st As Object, ec As Long, i As Long
    Set swApp = Application.SldWorks
    Set part = swApp.ActiveDoc
    On Error Resume Next
    Set cwAdd = swApp.GetAddInObject("SldWorks.Simulation")
    Set cw = cwAdd.CosmosWorks
    Set cdoc = cw.ActiveDoc
    Set sm = cdoc.StudyManager
    For i = 0 To sm.StudyCount - 1
        Set st = sm.GetStudy(i)
        W "study " & i & ": " & st.Name
        If st.Name = "LC1_bump_3g" Then Exit For
    Next i
    W "StudyCount = " & sm.StudyCount & " " & Error$: Err.Clear
    Dim isNew As Boolean
    If st Is Nothing Then
        Set st = sm.CreateNewStudy3("LC1_bump_3g", 0, 0, ec)
        isNew = True
        W "study not found -> created new: " & IIf(st Is Nothing, "FAILED", "OK") & " ec=" & ec & " " & Error$: Err.Clear
        If st Is Nothing Then GoTo Fin
    Else
        sm.ActiveStudy = i
    End If
    Err.Clear

    ' material
    Dim solMgr As Object, comp As Object, sb As Object, mat As Object
    Set solMgr = st.SolidManager
    Set comp = solMgr.GetComponentAt(0, ec)
    Set sb = comp.GetSolidBodyAt(0, ec)
    W "M1 body " & IIf(sb Is Nothing, "NOT FOUND", "OK") & " ec=" & ec & " " & Error$: Err.Clear
    Set mat = sb.GetDefaultMaterial
    W "M2 material obj " & IIf(mat Is Nothing, "NOT FOUND", "OK") & " name now: " & mat.MaterialName & " " & Error$: Err.Clear
    mat.MaterialUnits = 0
    mat.SetPropertyByName "EX", 2150000000#, 0
    mat.SetPropertyByName "NUXY", 0.36, 0
    mat.SetPropertyByName "GXY", 790400000#, 0
    mat.SetPropertyByName "DENS", 1240#, 0
    mat.SetPropertyByName "SIGXT", 32400000#, 0
    mat.SetPropertyByName "SIGYLD", 32400000#, 0
    W "M3 props " & Error$: Err.Clear
    ec = sb.SetSolidBodyMaterial(mat)
    W "M4 SetSolidBodyMaterial ec=" & ec & " " & Error$: Err.Clear
    W "M5 read back EX=" & mat.GetPropertyByName("EX", 0, ec) & " DENS=" & mat.GetPropertyByName("DENS", 0, ec) & " " & Error$: Err.Clear

    ' fixture
    Dim lr As Object, selMgr As Object, fc As Object, arr As Variant, rs As Object, ok As Boolean
    Set lr = st.LoadsAndRestraintsManager
    part.ClearSelection2 True
    ok = part.Extension.SelectByID2("", "FACE", 0.03, 0#, 0.004, False, 0, Nothing, 0)
    Set selMgr = part.SelectionManager
    Set fc = selMgr.GetSelectedObject6(1, -1)
    W "F1 select by point " & ok & ", face " & IIf(fc Is Nothing, "NONE", "area " & Format(fc.GetArea * 1000000#, "0.0") & " mm2") & " " & Error$: Err.Clear
    arr = Array(fc)
    Set rs = lr.AddRestraint(0, (arr), Nothing, ec)
    W "F2 fixture " & IIf(rs Is Nothing, "FAILED", "OK") & " ec=" & ec & " " & Error$: Err.Clear
    part.ClearSelection2 True

    ' gravity again only if the study is new
    If isNew Then
        Dim ft As Object, g As Object, gx As Double, gy As Double, gz As Double
        Set ft = part.FeatureByName("Front Plane")
        Set g = lr.AddGravity(ft, ec)
        W "G1 gravity " & IIf(g Is Nothing, "FAILED", "OK") & " ec=" & ec & " " & Error$: Err.Clear
        If Not g Is Nothing Then
            g.GetGravitationalAcclerationValues gx, gy, gz
            W "G2 default values: " & gx & ", " & gy & ", " & gz
        End If
    End If
Fin:
    part.Save3 1, ec, 0
    W "saved ec=" & ec
    Dim h As Integer: h = FreeFile
    Open "C:\Users\ahmed\Desktop\GP36_AI\hardware\fea_v1\step3.txt" For Output As #h
    Print #h, t
    Close #h
    MsgBox t
End Sub
