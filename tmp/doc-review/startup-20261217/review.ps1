$ErrorActionPreference = 'Stop'
$auditFolder = 'D:\Ian\github\bakerydemo\tmp\doc-review\startup-20261217'
$sourcePath = 'D:\Ian\SEMI E187\文件\SEMI_E187_安裝與設定手冊_20261217.docx'
$sourceHash = (Get-FileHash -LiteralPath $sourcePath -Algorithm SHA256).Hash
$reviewPath = Join-Path $auditFolder 'review-copy.docx'
Copy-Item -LiteralPath $sourcePath -Destination $reviewPath
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
$word.AutomationSecurity = 3
$word.Options.UpdateLinksAtOpen = $false
try {
    $document = $word.Documents.Open($reviewPath, $false, $true, $false)
    try {
        $document.Repaginate()
        $headings = @()
        foreach ($paragraph in $document.Paragraphs) {
            if ($paragraph.OutlineLevel -le 3) {
                $headings += [PSCustomObject]@{
                    text = $paragraph.Range.Text.Trim()
                    page = $paragraph.Range.Information(3)
                }
            }
        }
        $document.ExportAsFixedFormat((Join-Path $auditFolder 'review.pdf'), 17)
        [PSCustomObject]@{
            pages = $document.ComputeStatistics(2)
            sourceHash = $sourceHash
            headings = $headings
        } | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $auditFolder 'layout.json') -Encoding utf8
    } finally { $document.Close(0) }
} finally { $word.Quit(0) }
if ((Get-FileHash -LiteralPath $sourcePath -Algorithm SHA256).Hash -ne $sourceHash) {
    throw 'Source was changed unexpectedly'
}
Get-Content -LiteralPath (Join-Path $auditFolder 'layout.json') -Raw
