' step8 - opens cad_v5_3\out\adapter_plate.step BY CODE, saves it as fea_v1\adapter_plate.SLDPRT,
' and writes the geometry (bodies, planes, cylinders, slanted faces) to fea_v1\probe_plate.txt. Read only for the geometry.
' RUN: Tools > Macro > Run > step8.swp (no file needs to be open).
Option Explicit
Dim t As String
Sub W(s As String)
    t = t & s & vbCrLf
End Sub
Function F(v As Double) As String
    F = Format(v * 1000, "0.00")
End Function
Sub main()
    Const SRC As String = "C:\Users\ahmed\Desktop\GP36_AI\hardware\cad_v5_3\out\adapter_plate.step"
    Const DST As String = "C:\Users\ahmed\Desktop\GP36_AI\hardware\fea_v1\adapter_plate.SLDPRT"
    Dim swApp As Object, part As Object, impData As Object, errs As Long, ec As Long, wn As Long
    Set swApp = Application.SldWorks
    On Error Resume Next
    Set impData = swApp.GetImportFileData(SRC)
    Set part = swApp.LoadFile4(SRC, "r", impData, errs)
    W "Open STEP: " & IIf(part Is Nothing, "FAILED", "OK") & " errs=" & errs & " " & Error$: Err.Clear
    If part Is Nothing Then GoTo Fin
    part.Extension.SaveAs DST, 0, 1, Nothing, ec, wn
    W "SaveAs " & DST & " ec=" & ec & " warn=" & wn & " " & Error$: Err.Clear
    Dim bodies As Variant, b As Object, bb As Variant, i As Long
    bodies = part.GetBodies2(0, True)
    W "Solid bodies: " & (UBound(bodies) + 1)
    For i = 0 To UBound(bodies)
        Set b = bodies(i)
        bb = b.GetBodyBox
        W "Body " & i & " box mm: X " & F(CDbl(bb(0))) & ".." & F(CDbl(bb(3))) & "  Y " & F(CDbl(bb(1))) & ".." & F(CDbl(bb(4))) & "  Z " & F(CDbl(bb(2))) & ".." & F(CDbl(bb(5))) & "  faces " & b.GetFaceCount
    Next i
    Dim mp As Object
    Set mp = part.Extension.CreateMassProperty
    W "Volume cm3 = " & Format(mp.Volume * 1000000#, "0.00") & " " & Error$: Err.Clear
    Dim fc As Object, s As Object, n As Variant, bx As Variant, cp As Variant, k As Long, nO As Long
    For i = 0 To UBound(bodies)
        Set fc = bodies(i).GetFirstFace
        Do While Not fc Is Nothing
            Set s = fc.GetSurface
            bx = fc.GetBox
            If s.IsPlane Then
                n = fc.Normal
                W "B" & i & " P" & k & " n(" & Format(n(0), "0.00") & "," & Format(n(1), "0.00") & "," & Format(n(2), "0.00") & ") A " & Format(fc.GetArea * 1000000#, "0.0") & " X " & F(CDbl(bx(0))) & ".." & F(CDbl(bx(3))) & " Y " & F(CDbl(bx(1))) & ".." & F(CDbl(bx(4))) & " Z " & F(CDbl(bx(2))) & ".." & F(CDbl(bx(5)))
            ElseIf s.IsCylinder Then
                cp = s.CylinderParams
                W "B" & i & " C" & k & " r " & F(CDbl(cp(6))) & " ax(" & Format(cp(3), "0.00") & "," & Format(cp(4), "0.00") & "," & Format(cp(5), "0.00") & ") X " & F(CDbl(bx(0))) & ".." & F(CDbl(bx(3))) & " Y " & F(CDbl(bx(1))) & ".." & F(CDbl(bx(4))) & " Z " & F(CDbl(bx(2))) & ".." & F(CDbl(bx(5)))
            Else
                nO = nO + 1
            End If
            k = k + 1
            Set fc = fc.GetNextFace
        Loop
    Next i
    W "Faces total " & k & ", other (not plane/cylinder) " & nO
Fin:
    Dim h As Integer: h = FreeFile
    Open "C:\Users\ahmed\Desktop\GP36_AI\hardware\fea_v1\probe_plate.txt" For Output As #h
    Print #h, t
    Close #h
    MsgBox "step8 finished - tell Claude"
End Sub
