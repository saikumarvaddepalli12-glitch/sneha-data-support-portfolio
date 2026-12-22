Attribute VB_Name = "InventoryAutomation"
Option Explicit

' Paste into a standard module in Excel (Alt + F11 -> Insert -> Module).
' Highlights Stockout (light red) and Reorder Now (light amber) rows on the
' Inventory sheet and updates a status message with the exact counts.
Public Sub HighlightLowStockAndSummarize()
    Dim ws As Worksheet
    Dim lastRow As Long
    Dim r As Long
    Dim statusVal As String
    Dim stockoutCount As Long
    Dim reorderCount As Long

    Set ws = ThisWorkbook.Sheets("Inventory")
    lastRow = ws.Cells(ws.Rows.Count, "A").End(xlUp).Row

    Application.ScreenUpdating = False
    For r = 2 To lastRow
        statusVal = Trim(ws.Cells(r, "K").Value)
        ws.Range(ws.Cells(r, "A"), ws.Cells(r, "K")).Interior.ColorIndex = xlNone

        If statusVal = "Stockout" Then
            ws.Range(ws.Cells(r, "A"), ws.Cells(r, "K")).Interior.Color = RGB(254, 226, 226)
            stockoutCount = stockoutCount + 1
        ElseIf statusVal = "Reorder Now" Then
            ws.Range(ws.Cells(r, "A"), ws.Cells(r, "K")).Interior.Color = RGB(254, 243, 199)
            reorderCount = reorderCount + 1
        End If
    Next r

    ws.Columns("A:K").AutoFit
    Application.ScreenUpdating = True

    MsgBox "Inventory check complete!" & vbCrLf & _
           "Stockout SKUs: " & stockoutCount & vbCrLf & _
           "Reorder Now SKUs: " & reorderCount, vbInformation, "Weekly Stock Alert"
End Sub
