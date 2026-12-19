' step4 - on the EXISTING study LC1_bump_3g (open its tab first):
'  A) find the study again by code (test: ActiveStudy / GetStudy)
'  B) gravity: probe1-UI check showed default (0,0,1) = +1 m/s2 along +Z (Front Plane normal). Set to (0,0,-29.43) = 3 g down.
'  C) camera force on both camera pivot holes (r1.7, X 82.5, Z 160): 0.653 N down (22.2 g x 3 g)
'     TF-Luna force on both TF-Luna pivot holes (X 82.5, Z 112): 0.597 N down (20.3 g x 3 g)
' Log: C:\Users\ahmed\Desktop\GP36_AI\hardware\fea_v1\step4.txt
Option Explicit
Dim t As String
Dim part As Object
Sub W(s As String)
    t = t & s & vbCrLf
End Sub
Function PickFace(x As Double, y As Double, z As Double) As Object
    Dim ok As Boolean
    part.ClearSelection2 True
    ok = part.Extension.SelectByID2("", "FACE", x, y, z, False, 0, Nothing, 0)
    Set PickFace = part.SelectionManager.GetSelectedObject6(1, -1)
    part.ClearSelection2 True
End Function
Sub AddSensorForce(lr As Object, nm As String, zc As Double, fN As Double, ref As Object)
    Dim f1 As Object, f2 As Object, arr As Variant, frc As Object, ec As Long, ok As Long
    Dim bx As Long, by As Long, bz As Long, vx As Double, vy As Double, vz As Double
    Set f1 = PickFace(0.0825, 0.023, zc + 0.0017)
    Set f2 = PickFace(0.0825, -0.023, zc + 0.0017)
    W nm & " faces: " & IIf(f1 Is Nothing, "NONE", "r-face A ok") & " / " & IIf(f2 Is Nothing, "NONE", "r-face B ok") & " " & Error$: Err.Clear
    If f1 Is Nothing Or f2 Is Nothing Then Exit Sub
    arr = Array(f1, f2)
    Set frc = lr.AddForce2(1, 0, (arr), ref, ec)
    W nm & " AddForce2(type 1) " & IIf(frc Is Nothing, "FAILED", "OK") & " ec=" & ec & " " & Error$: Err.Clear
    If frc Is Nothing Then Exit Sub
    frc.ForceBeginEdit
    frc.SetForceComponentValues 0, 0, 1, 0#, 0#, -fN
    ok = frc.ForceEndEdit
    W nm & " set (0,0," & -fN & ") EndEdit=" & ok & " " & Error$: Err.Clear
    frc.GetForceComponentValues bx, by, bz, vx, vy, vz
    W nm & " read back flags " & bx & by & bz & " values " & vx & ", " & vy & ", " & vz & " type " & frc.ForceType & " " & Error$: Err.Clear
End Sub
Sub main()
    Dim swApp As Object, cwAdd As Object, cw As Object, cdoc As Object, sm As Object
    Dim st As Object, lr As Object, ec As Long, i As Long, o As Object, n As Long
    Set swApp = Application.SldWorks
    Set part = swApp.ActiveDoc
    On Error Resume Next
    Set cwAdd = swApp.GetAddInObject("SldWorks.Simulation")
    Set cw = cwAdd.CosmosWorks
    Set cdoc = cw.ActiveDoc
    Set sm = cdoc.StudyManager
    W "A StudyCount=" & sm.StudyCount & " ActiveStudy=" & sm.ActiveStudy & " " & Error$: Err.Clear
    Set st = sm.GetStudy(sm.ActiveStudy)
    If st Is Nothing Then Err.Clear: Set st = sm.GetStudy(0)
    If st Is Nothing Then W "A STUDY NOT REACHABLE " & Error$: GoTo Fin
    W "A study name: " & st.Name: Err.Clear
    Set lr = st.LoadsAndRestraintsManager
    n = lr.Count
    W "A loads/restraints count=" & n & " " & Error$: Err.Clear

    ' B gravity
    Dim gx As Double, gy As Double, gz As Double, found As Boolean
    For i = 0 To n - 1
        Set o = lr.GetLoadsAndRestraints(i, ec)
        Err.Clear
        o.GetGravitationalAcclerationValues gx, gy, gz
        If Err.Number = 0 Then
            found = True
            W "B gravity at index " & i & " now: " & gx & ", " & gy & ", " & gz
            o.GravityBeginEdit
            o.SetGravitationalAcclerationValues 0#, 0#, -29.43
            ec = o.GravityEndEdit
            o.GetGravitationalAcclerationValues gx, gy, gz
            W "B gravity after (EndEdit=" & ec & "): " & gx & ", " & gy & ", " & gz & " " & Error$
            Exit For
        End If
        Err.Clear
    Next i
    If Not found Then W "B gravity object NOT found by code"
    Err.Clear

    ' C sensor forces, direction reference = Front Plane (normal = model Z)
    Dim ref As Object
    Set ref = part.FeatureByName("Front Plane")
    AddSensorForce lr, "C1 camera", 0.16, 0.653, ref
    AddSensorForce lr, "C2 TF-Luna", 0.112, 0.597, ref
Fin:
    part.Save3 1, ec, 0
    W "saved ec=" & ec
    Dim h As Integer: h = FreeFile
    Open "C:\Users\ahmed\Desktop\GP36_AI\hardware\fea_v1\step4.txt" For Output As #h
    Print #h, t
    Close #h
    MsgBox t
End Sub
