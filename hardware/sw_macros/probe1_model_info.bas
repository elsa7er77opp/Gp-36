' probe1_model_info - READ ONLY. Changes nothing in the model.
' Writes what Claude needs (units, geometry, faces, planes, Simulation API) to
' C:\Users\ahmed\Desktop\GP36_AI\hardware\fea_v1\probe1.txt
Option Explicit
Dim t As String
Sub W(s As String)
    t = t & s & vbCrLf
End Sub
Function F(v As Double) As String
    F = Format(v * 1000, "0.00")
End Function
Sub main()
    Dim swApp As Object, part As Object
    Set swApp = Application.SldWorks
    W "SW revision: " & swApp.RevisionNumber
    Set part = swApp.ActiveDoc
    If part Is Nothing Then MsgBox "Open tower_fea.sldprt first": Exit Sub
    W "Title: " & part.GetTitle & " | Path: " & part.GetPathName & " | Type: " & part.GetType & " (1=part, 2=assembly)"
    On Error Resume Next
    ' units
    Dim u As Variant: u = part.GetUnits
    W "Units linear code: " & u(0) & " (0=mm, 2=m...)"
    ' features (to get plane names)
    Dim ft As Object, nft As Long
    Set ft = part.FirstFeature
    Do While Not ft Is Nothing And nft < 40
        W "Feature: " & ft.Name & " [" & ft.GetTypeName2 & "]"
        Set ft = ft.GetNextFeature: nft = nft + 1
    Loop
    ' bodies
    Dim bodies As Variant, b As Object, bb As Variant, i As Long
    bodies = part.GetBodies2(0, True)
    If IsEmpty(bodies) Then W "NO SOLID BODY" Else W "Solid bodies: " & (UBound(bodies) + 1)
    For i = 0 To UBound(bodies)
        Set b = bodies(i)
        bb = b.GetBodyBox
        W "Body " & i & " box mm: X " & F(CDbl(bb(0))) & ".." & F(CDbl(bb(3))) & "  Y " & F(CDbl(bb(1))) & ".." & F(CDbl(bb(4))) & "  Z " & F(CDbl(bb(2))) & ".." & F(CDbl(bb(5))) & "  faces " & b.GetFaceCount
    Next i
    ' faces of body 0: planes (normal, box) and cylinders (radius, axis, origin)
    Dim fc As Object, s As Object, n As Variant, bx As Variant, cp As Variant
    Dim nP As Long, nC As Long, nO As Long, k As Long
    Set b = bodies(0)
    Set fc = b.GetFirstFace
    Do While Not fc Is Nothing
        Set s = fc.GetSurface
        bx = fc.GetBox
        If s.IsPlane Then
            n = fc.Normal
            W "P" & k & " n(" & Format(n(0), "0.00") & "," & Format(n(1), "0.00") & "," & Format(n(2), "0.00") & ") area " & Format(fc.GetArea * 1000000#, "0.0") & " mm2 box X " & F(CDbl(bx(0))) & ".." & F(CDbl(bx(3))) & " Y " & F(CDbl(bx(1))) & ".." & F(CDbl(bx(4))) & " Z " & F(CDbl(bx(2))) & ".." & F(CDbl(bx(5)))
            nP = nP + 1
        ElseIf s.IsCylinder Then
            cp = s.CylinderParams
            W "C" & k & " r " & F(CDbl(cp(6))) & " axis(" & Format(cp(3), "0.00") & "," & Format(cp(4), "0.00") & "," & Format(cp(5), "0.00") & ") box X " & F(CDbl(bx(0))) & ".." & F(CDbl(bx(3))) & " Y " & F(CDbl(bx(1))) & ".." & F(CDbl(bx(4))) & " Z " & F(CDbl(bx(2))) & ".." & F(CDbl(bx(5)))
            nC = nC + 1
        Else
            nO = nO + 1
        End If
        k = k + 1
        Set fc = fc.GetNextFace
    Loop
    W "Faces: planes " & nP & ", cylinders " & nC & ", other " & nO
    ' Simulation API
    Err.Clear
    Dim cb As Object, cw As Object, ad As Object
    Set cb = swApp.GetAddInObject("SldWorks.Simulation")
    If cb Is Nothing Then
        W "Simulation add-in object: NOT FOUND " & Error$
    Else
        Set cw = cb.CosmosWorks
        Set ad = cw.ActiveDoc
        W "Simulation: CosmosWorks " & IIf(cw Is Nothing, "NO", "OK") & ", ActiveDoc " & IIf(ad Is Nothing, "NO", "OK") & ", studies now " & ad.StudyManager.StudyCount & " " & Error$
    End If
    Dim h As Integer: h = FreeFile
    Open "C:\Users\ahmed\Desktop\GP36_AI\hardware\fea_v1\probe1.txt" For Output As #h
    Print #h, t
    Close #h
    MsgBox "Done - tell Claude. Lines: " & k + nft + 10
End Sub
