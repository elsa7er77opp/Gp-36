' step6b - LC1_bump_3g: mesh (high quality, 3 mm, tol 0.15 mm, study's DEFAULT mesher), run, read results.
' step6 (2 mm + standard mesher forced) hung >60 min in CreateMesh (2026-11-29). Log is now written line-by-line so a hang shows where.
' Result calls copied from the official SW Simulation VBA example (Add Remote Load ... Example):
'   GetMinMaxDisplacement(3, 1, Nothing, 0, ec)  component 3 = URES
'   GetMinMaxStress(9, 0, 0, Nothing, 3, ec)     component 9 = von Mises; array = (node, min, node, max)
' Unit codes are printed raw; Claude converts them. Also UZ (component 2) to check the load direction.
' Screenshots (whole screen) -> hardware\fea_v1\screens\LC1_*.png via sw_macros\fullscreen_shot.ps1
' RUN IT FROM SOLIDWORKS: Tools > Macro > Run > step6.swp (close the VBA editor first, so it is not in the pictures).
' Log: C:\Users\ahmed\Desktop\GP36_AI\hardware\fea_v1\step6b.txt
Option Explicit
Dim t As String
Sub W(s As String)
    Dim h As Integer
    t = t & s & vbCrLf
    h = FreeFile
    Open "C:\Users\ahmed\Desktop\GP36_AI\hardware\fea_v1\step6b.txt" For Append As #h
    Print #h, Format(Now, "hh:nn:ss") & "  " & s
    Close #h
End Sub
Function A(v As Variant) As String
    Dim i As Long
    On Error Resume Next
    For i = LBound(v) To UBound(v)
        A = A & v(i) & IIf(i < UBound(v), " | ", "")
    Next i
End Function
Sub Shot(part As Object, nm As String)
    Dim cmd As String, tEnd As Single
    On Error Resume Next
    part.ViewZoomtofit2
    part.GraphicsRedraw2
    tEnd = Timer + 2: Do While Timer < tEnd: DoEvents: Loop
    cmd = "powershell -NoProfile -ExecutionPolicy Bypass -File ""C:\Users\ahmed\Desktop\GP36_AI\hardware\sw_macros\fullscreen_shot.ps1"" -out ""C:\Users\ahmed\Desktop\GP36_AI\hardware\fea_v1\screens\" & nm & ".png"""
    CreateObject("WScript.Shell").Run cmd, 0, True
    W "P screenshot " & nm & ".png " & Error$: Err.Clear
End Sub
Sub ShowPlot(res As Object, part As Object, plotName As String, shotName As String)
    Dim pl As Object, ec As Long
    On Error Resume Next
    Set pl = res.GetPlot(plotName, ec)
    If pl Is Nothing Then W "P plot " & plotName & " not found ec=" & ec & " " & Error$: Err.Clear: Exit Sub
    pl.ActivatePlot
    W "P plot " & plotName & " activated " & Error$: Err.Clear
    Shot part, shotName
End Sub
Sub main()
    Dim swApp As Object, part As Object, cw As Object, sm As Object, st As Object
    Dim msh As Object, res As Object, ec As Long, v As Variant, mp As Object
    Set swApp = Application.SldWorks
    Set part = swApp.ActiveDoc
    On Error Resume Next
    Set cw = swApp.GetAddInObject("SldWorks.Simulation").CosmosWorks
    Set sm = cw.ActiveDoc.StudyManager
    Set st = sm.GetStudy(sm.ActiveStudy)
    If st Is Nothing Then W "STUDY NOT REACHABLE " & Error$: GoTo Fin
    W "study " & st.Name & ", loads/restraints " & st.LoadsAndRestraintsManager.Count
    ' volume for the hand check (mass = volume x 1240)
    Set mp = part.Extension.CreateMassProperty
    W "V volume m3 = " & mp.Volume & "  -> PLA mass g = " & Format(mp.Volume * 1240 * 1000, "0.0") & " " & Error$: Err.Clear
    Shot part, "LC1b_01_setup_loads_fixture"
    ' mesh
    Set msh = st.Mesh
    msh.Quality = 1
    W "M mesher type (default) = " & msh.MesherType & ", starting mesh 3 mm ..."
    ec = st.CreateMesh(0, 0.003, 0.00015)
    W "M mesh ec=" & ec & " nodes=" & msh.NodeCount & " elements=" & msh.ElementCount & " " & Error$: Err.Clear
    If ec <> 0 Then GoTo Fin
    Shot part, "LC1b_02_mesh"
    W "R starting solver ..."
    ' run
    ec = st.RunAnalysis
    W "R run ec=" & ec & " " & Error$: Err.Clear
    If ec <> 0 Then GoTo Fin
    Set res = st.Results
    If res Is Nothing Then W "R NO RESULTS " & Error$: GoTo Fin
    v = res.GetMinMaxStress(9, 0, 0, Nothing, 3, ec)
    W "S vonMises (unit code 3) ec=" & ec & ": " & A(v) & " " & Error$: Err.Clear
    v = res.GetMinMaxDisplacement(3, 1, Nothing, 0, ec)
    W "D URES (unit code 0) ec=" & ec & ": " & A(v) & " " & Error$: Err.Clear
    v = res.GetMinMaxDisplacement(2, 1, Nothing, 0, ec)
    W "D UZ (unit code 0) ec=" & ec & ": " & A(v) & " " & Error$: Err.Clear
    v = res.GetMinMaxDisplacement(0, 1, Nothing, 0, ec)
    W "D UX (unit code 0) ec=" & ec & ": " & A(v) & " " & Error$: Err.Clear
    ShowPlot res, part, "Stress1", "LC1b_03_stress_vonMises"
    ShowPlot res, part, "Displacement1", "LC1b_04_displacement"
Fin:
    part.Save3 1, ec, 0
    W "saved ec=" & ec
    MsgBox t
End Sub
