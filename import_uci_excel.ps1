# Run on Windows with desktop Microsoft Excel installed. Creates a new copy only.
param([string]$OutputFolder = 'uci_integrated')
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$folder = Join-Path $root $OutputFolder
$original = Join-Path $root 'source\stage10_master.xlsx'
$destination = Join-Path $folder 'FIN360_Module2_Genuine_Research_Master.xlsx'
if (!(Test-Path $original)) { throw "Missing workbook: $original" }
if (Test-Path $destination) { throw "Output workbook already exists. Rename it before running again: $destination" }
$map = [ordered]@{'UCI Datasets'='research_dataset.csv'; 'UCI Models'='research_model.csv'; 'UCI Checks'='research_check.csv'; 'UCI SHAP'='research_s8_shap_global.csv'}
foreach ($f in $map.Values) { if (!(Test-Path (Join-Path $folder "excel\$f"))) { throw "Missing generated CSV: $f. Run integrate_uci.py first." } }
$numeric = @('rows','events','development_n','calibration_n','test_n','source_checks','test_events','auc','gini','ks','brier','mean_probability','observed_rate','cv_auc','selected','mean_abs_shap')
$percentage = @('mean_probability','observed_rate')
$decimal = @('auc','gini','ks','brier','cv_auc','mean_abs_shap')
$excel = $null; $book = $null
try {
    $excel = New-Object -ComObject Excel.Application
    $excel.Visible = $false; $excel.DisplayAlerts = $false; $excel.AutomationSecurity = 3
    $book = $excel.Workbooks.Open($original, 0, $true)
    $before = $book.Worksheets.Count
    if ($before -ne 107) { throw "Expected 107 baseline sheets, found $before. Check source workbook." }
    foreach ($entry in $map.GetEnumerator()) {
        $rows = @(Import-Csv -LiteralPath (Join-Path $folder ("excel\" + $entry.Value)) -Encoding UTF8)
        if ($rows.Count -eq 0) { throw "Empty CSV: $($entry.Value)" }
        $headers = @($rows[0].PSObject.Properties.Name)
        $sheet = $book.Worksheets.Add([Type]::Missing, $book.Worksheets.Item($book.Worksheets.Count))
        $sheet.Name = $entry.Key
        $matrix = New-Object 'object[,]' ($rows.Count + 1), $headers.Count
        for ($j=0; $j -lt $headers.Count; $j++) {
            $h = $headers[$j]; $matrix[0,$j] = [string]$h
            for ($i=0; $i -lt $rows.Count; $i++) {
                $v = $rows[$i].PSObject.Properties[$h].Value
                if ($numeric -contains $h) {
                    if ($v -ne '') { $matrix[($i+1),$j] = [double]::Parse($v,[System.Globalization.CultureInfo]::InvariantCulture) }
                } else { $matrix[($i+1),$j] = [string]$v }
            }
        }
        $range = $sheet.Range($sheet.Cells.Item(1,1),$sheet.Cells.Item(($rows.Count+1),$headers.Count))
        # Text columns are literal strings (never executable spreadsheet formulas).
        for ($j=0; $j -lt $headers.Count; $j++) { if ($numeric -notcontains $headers[$j]) { $sheet.Columns.Item($j+1).NumberFormat = '@' } }
        $range.Value2 = $matrix
        $header = $sheet.Range($sheet.Cells.Item(1,1),$sheet.Cells.Item(1,$headers.Count))
        $header.Interior.Color = 0x543622; $header.Font.Color = 0xFFFFFF; $header.Font.Bold = $true; $header.RowHeight = 28
        for ($j=0; $j -lt $headers.Count; $j++) {
            $col = $sheet.Columns.Item($j+1)
            if ($percentage -contains $headers[$j]) { $col.NumberFormat = '0.00%' }
            elseif ($decimal -contains $headers[$j]) { $col.NumberFormat = '0.0000' }
            elseif ($numeric -contains $headers[$j]) { $col.NumberFormat = '0' }
            $col.AutoFit() | Out-Null
            if ($col.ColumnWidth -gt 48) { $col.ColumnWidth = 48; $col.WrapText = $true }
            if ($col.ColumnWidth -lt 13) { $col.ColumnWidth = 13 }
        }
        $range.Rows.AutoFit() | Out-Null
        $range.AutoFilter() | Out-Null
        Write-Host "Added $($entry.Key): $($rows.Count) rows"
        [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($sheet)
    }
    if ($book.Worksheets.Count -ne 111) { throw 'Unexpected final worksheet count' }
    $book.SaveAs($destination,51)
    Write-Host "Created $destination (111 sheets). Original source workbook unchanged."
} finally {
    if ($null -ne $book) { $book.Close($false); [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($book) }
    if ($null -ne $excel) { $excel.Quit(); [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($excel) }
    [GC]::Collect(); [GC]::WaitForPendingFinalizers()
}
