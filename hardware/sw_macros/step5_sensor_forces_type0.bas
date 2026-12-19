' step5 - re-adds the 2 sensor forces with type 0 (step4 type 1 came out as "Normal", 1 N per item).
'  The macro removes old forces itself (DeleteLoadsAndRestraints; if that fails it suppresses them). Values are PER ITEM (per hole face):
'  camera 0.653 N total -> 0.3265 N per face; TF-Luna 0.597 N total -> 0.2985 N per face. Direction: Front Plane normal, -Z.
' (old step4 notes below)
'  A) find the study again by code (test: ActiveStudy / GetStudy)
'  B) gravity: probe1-UI check showed default (0,0,1) = +1 m/s2 along +Z (Front Plane normal). Set to (0,0,-29.43) = 3 g down.
'  C) camera force on both camera pivot holes (r1.7, X 82.5, Z 160): 0.653 N down (22.2 g x 3 g)
'     TF-Luna force on both TF-Luna pivot holes (X 82.5, Z 112): 0.597 N down (20.3 g x 3 g)
' Log: C:\Users\ahmed\Desktop\GP36_AI\hardware\fea_v1\step5.txt (notes above line 4 are from step4)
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
    Set frc = lr.AddForce2(0, 0, (arr), ref, ec)
    W nm & " AddForce2(type 0) " & IIf(frc Is Nothing, "FAILED", "OK") & " ec=" & ec & " " & Error$: Err.Clear
    If frc Is Nothing Then Exit Sub
    frc.ForceBeginEdit
    frc.SetForceComponentValues 0, 0, 1, 0#, 0#, -fN
    ok = frc.ForceEndEdit
    W nm & " set (0,0," & -fN & ") EndEdit=" & ok & " " & Error$: Err.Clear
    W nm & " ForceType now = " & frc.ForceType & " " & Error$: Err.Clear
End Sub
Sub main()
    Dim swApp As Object, cwAdd As Object, cw As Object, cdoc As Object, sm As Object
    Dim st As Object, lr As Object, ec As Long
    Set swApp = Application.SldWorks
    Set part = swApp.ActiveDoc
    On Error Resume Next
    Set cwAdd = swApp.GetAddInObject("SldWorks.Simulation")
    Set cw = cwAdd.CosmosWorks
    Set cdoc = cw.ActiveDoc
    Set sm = cdoc.StudyManager
    Set st = sm.GetStudy(sm.ActiveStudy)
    If st Is Nothing Then W "STUDY NOT REACHABLE " & Error$: GoTo Fin
    Set lr = st.LoadsAndRestraintsManager
    W "study " & st.Name & ", loads/restraints now " & lr.Count & " (fixture + gravity + old forces)" & " " & Error$: Err.Clear
    ' remove old forces (names starting with "Force")
    Dim i As Long, o As Object, nm As String, r As Variant
    For i = lr.Count - 1 To 0 Step -1
        Set o = lr.GetLoadsAndRestraints(i, ec)
        nm = o.Name
        If Left(nm, 5) = "Force" Then
            Err.Clear
            r = lr.DeleteLoadsAndRestraints(nm)
            If Err.Number <> 0 Then
                W "D " & nm & " delete by name failed: " & Error$: Err.Clear
                r = lr.DeleteLoadsAndRestraints(i)
            End If
            If Err.Number <> 0 Then
                W "D " & nm & " delete by index failed: " & Error$: Err.Clear
                o.SuppressUnSuppress
                W "D " & nm & " suppressed instead, state=" & o.State & " " & Error$
            Else
                W "D " & nm & " deleted, result=" & r
            End If
            Err.Clear
        End If
    Next i
    W "loads/restraints after cleanup " & lr.Count
    Dim ref As Object
    Set ref = part.FeatureByName("Front Plane")
    AddSensorForce lr, "C1 camera", 0.16, 0.3265, ref
    AddSensorForce lr, "C2 TF-Luna", 0.112, 0.2985, ref
    W "loads/restraints after " & lr.Count
Fin:
    part.Save3 1, ec, 0
    W "saved ec=" & ec
    Dim h As Integer: h = FreeFile
    Open "C:\Users\ahmed\Desktop\GP36_AI\hardware\fea_v1\step5.txt" For Output As #h
    Print #h, t
    Close #h
    MsgBox t
End Sub
