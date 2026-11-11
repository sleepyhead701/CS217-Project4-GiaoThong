param(
    [string]$ReportPath = (Join-Path $PSScriptRoot 'report/Bao_cao_Project4.docx')
)

$ErrorActionPreference = 'Stop'
$resolvedReport = (Resolve-Path -LiteralPath $ReportPath).Path
$pdfPath = [IO.Path]::ChangeExtension($resolvedReport, '.pdf')
$wordInstance = $null
$reportDocument = $null
try {
    $wordInstance = New-Object -ComObject Word.Application
    $wordInstance.Visible = $false
    $wordInstance.DisplayAlerts = 0
    $reportDocument = $wordInstance.Documents.Open($resolvedReport, $false, $true)
    $reportDocument.Fields.Update() | Out-Null
    $reportDocument.ExportAsFixedFormat($pdfPath, 17)
    Write-Output $pdfPath
}
finally {
    if ($null -ne $reportDocument) {
        $reportDocument.Close(0)
        [Runtime.InteropServices.Marshal]::ReleaseComObject($reportDocument) | Out-Null
    }
    if ($null -ne $wordInstance) {
        try {
            $wordInstance.Quit()
        }
        catch [Runtime.InteropServices.COMException] {
            if ($_.Exception.HResult -ne -2147023174) {
                throw
            }
        }
        [Runtime.InteropServices.Marshal]::ReleaseComObject($wordInstance) | Out-Null
    }
}
