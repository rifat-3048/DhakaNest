# Use the installed Word renderer for DOCX layout verification, without UI.
$ErrorActionPreference = 'Stop'
$root = 'D:\DhakaNest\research\results\supervisor_documents_v1'
$qa = Join-Path $root 'qa\word_render'
New-Item -ItemType Directory -Path $qa -Force | Out-Null
$word = $null
$records = @()
try {
    $word = New-Object -ComObject Word.Application
    $word.Visible = $false
    $word.DisplayAlerts = 0
    $word.AutomationSecurity = 3
    foreach ($name in @('DhakaNest_Complete_Research_and_Development_Report', 'DhakaNest_Academic_Research_Paper')) {
        $path = Join-Path $root ($name + '.docx')
        $backup = Join-Path $qa ($name + '.before_word.docx')
        if (Test-Path -LiteralPath $backup) { throw 'Preserve earlier Word rendering evidence.' }
        Copy-Item -LiteralPath $path -Destination $backup
        $document = $null
        try {
            $document = $word.Documents.Open($path, $false, $false)
            $document.Fields.Update() | Out-Null
            foreach ($toc in $document.TablesOfContents) { $toc.Update() }
            $document.Repaginate()
            $pages = $document.ComputeStatistics(2)
            $document.Save()
            $pdf = Join-Path $qa ($name + '.word.pdf')
            $document.ExportAsFixedFormat($pdf, 17)
            $records += [pscustomobject]@{ document = $name; word_pages = $pages; pdf = $pdf; word_version = $word.Version }
        }
        finally {
            if ($null -ne $document) { $document.Close(0) }
        }
    }
    $records | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $qa 'word_render_results.json') -Encoding utf8
    $records | Format-Table document, word_pages, word_version
}
finally {
    if ($null -ne $word) { $word.Quit() }
}
