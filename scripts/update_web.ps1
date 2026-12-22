$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$pythonPath = "C:\Users\FMV\AppData\Local\Python\bin\python.exe"
$excelPath = Join-Path $repoRoot "data-source\東陵中PTAバレー分析レポート2027.xlsx"
$converterPath = Join-Path $repoRoot "scripts\excel_to_json\convert.py"
$memoPath = Join-Path $repoRoot "scripts\excel_to_json\out\memo_review.txt"
$commitCreated = $false

function Invoke-Git {
    param([Parameter(Mandatory = $true)][string[]]$Arguments)

    $output = & git @Arguments 2>&1
    $exitCode = $LASTEXITCODE
    if ($exitCode -ne 0) {
        $details = ($output | ForEach-Object { [string]$_ }) -join [Environment]::NewLine
        throw "git $($Arguments -join ' ') が終了コード $exitCode で失敗しました。`n$details"
    }
    return $output
}

function Assert-JsonOnlyStatus {
    param(
        [string[]]$Entries,
        [switch]$RequireStagedOnly
    )

    foreach ($entry in $Entries) {
        $line = [string]$entry
        if ($line.Length -lt 4) {
            throw "git status の出力を解析できません: $line"
        }

        $status = $line.Substring(0, 2)
        $path = $line.Substring(3)
        if ($status.Contains("R") -or $status.Contains("C")) {
            throw "リネームまたはコピーが検出されました。安全のため中止します: $line"
        }
        if ($path -notmatch '^public/data/.+\.json$') {
            throw "public/data/ 内のJSON以外の変更を検出しました。安全のため中止します: $line"
        }
        if ($RequireStagedOnly -and ($status[0] -eq " " -or $status[1] -ne " ")) {
            throw "ステージング外の変更、またはJSON以外のステージング状態を検出しました: $line"
        }
    }
}

Set-Location $repoRoot

try {
    if (-not (Test-Path -LiteralPath $pythonPath -PathType Leaf)) {
        throw "指定されたPython実行ファイルがありません: $pythonPath"
    }
    if (-not (Test-Path -LiteralPath $excelPath -PathType Leaf)) {
        throw "Excelファイルがありません: $excelPath"
    }
    if (-not (Test-Path -LiteralPath $converterPath -PathType Leaf)) {
        throw "変換スクリプトがありません: $converterPath"
    }

    $branch = (Invoke-Git -Arguments @("branch", "--show-current") | Select-Object -First 1).Trim()
    if ($branch -ne "main") {
        throw "現在のブランチは '$branch' です。main ブランチで実行してください。"
    }

    $initialStatus = @(Invoke-Git -Arguments @("status", "--porcelain=v1", "--untracked-files=all"))
    if ($initialStatus.Count -gt 0) {
        $details = $initialStatus -join [Environment]::NewLine
        throw "開始前に未コミットの変更があります。内容を整理してから再実行してください。`n$details"
    }

    Write-Host "ExcelからJSONへ変換しています..."
    & $pythonPath $converterPath $excelPath
    $converterExitCode = $LASTEXITCODE
    if ($converterExitCode -ne 0) {
        throw "Excel変換が終了コード $converterExitCode で失敗しました。不一致などを確認してください。"
    }

    if (-not (Test-Path -LiteralPath $memoPath -PathType Leaf)) {
        throw "確認用メモが見つかりません: $memoPath"
    }
    Write-Host ""
    Write-Host "公開前に次のファイルを開き、個人を特定できる情報が含まれていないことを確認してください:"
    Write-Host $memoPath
    $memoApproval = Read-Host "確認が完了したら「はい」と入力してください（それ以外は中止）"
    if ($memoApproval -cne "はい") {
        Write-Host "中止しました。メモ確認の承認が得られていません。"
        exit 1
    }

    $changedEntries = @(Invoke-Git -Arguments @("status", "--porcelain=v1", "--untracked-files=all"))
    Assert-JsonOnlyStatus -Entries $changedEntries
    if ($changedEntries.Count -eq 0) {
        Write-Host "成功: public/data/ に変更はありません。ステージング・コミット・pushは行いません。"
        exit 0
    }

    $jsonPaths = @($changedEntries | ForEach-Object { ([string]$_).Substring(3) })
    Invoke-Git -Arguments (@("add", "--") + $jsonPaths) | Out-Null

    $stagedNames = @(Invoke-Git -Arguments @("diff", "--cached", "--name-only", "--"))
    foreach ($path in $stagedNames) {
        if ([string]$path -notmatch '^public/data/.+\.json$') {
            throw "JSON以外のファイルがステージングされています。安全のため中止します: $path"
        }
    }
    if ($stagedNames.Count -eq 0) {
        throw "ステージング対象がありません。安全のため中止します。"
    }
    $expectedPaths = @($jsonPaths | Sort-Object -Unique)
    $actualPaths = @($stagedNames | Sort-Object -Unique)
    $pathDifferences = @(Compare-Object -ReferenceObject $expectedPaths -DifferenceObject $actualPaths)
    if ($pathDifferences.Count -gt 0) {
        throw "検出した更新JSONとステージング内容が一致しません。安全のため中止します。"
    }

    $stagedStatus = @(Invoke-Git -Arguments @("status", "--porcelain=v1", "--untracked-files=all"))
    Assert-JsonOnlyStatus -Entries $stagedStatus -RequireStagedOnly

    Write-Host ""
    Write-Host "=== コミット対象の変更 ==="
    Invoke-Git -Arguments @("diff", "--cached", "--stat", "--")
    Invoke-Git -Arguments @("diff", "--cached", "--name-status", "--")
    Write-Host ""
    Invoke-Git -Arguments @("diff", "--cached", "--", "public/data")

    $commitApproval = Read-Host "表示された変更をコミットしますか？「はい」と入力してください"
    if ($commitApproval -cne "はい") {
        Invoke-Git -Arguments (@("restore", "--staged", "--") + $stagedNames) | Out-Null
        Write-Host "中止しました。変更はコミットしていません（JSONの変更は作業ツリーに残っています）。"
        exit 1
    }

    $commitMessage = "データ更新 $(Get-Date -Format 'yyyy-MM-dd')"
    Invoke-Git -Arguments @("commit", "-m", $commitMessage)
    $commitCreated = $true

    $pushApproval = Read-Host "コミットが成功しました。main へ git push しますか？「はい」と入力してください"
    if ($pushApproval -cne "はい") {
        Write-Host "成功: コミットしました。pushは行っていません。"
        exit 0
    }

    Invoke-Git -Arguments @("push")
    Write-Host "成功: JSONの更新をコミットし、git push しました。"
    exit 0
}
catch {
    Write-Host "失敗: $($_.Exception.Message)" -ForegroundColor Red
    if ($commitCreated) {
        Write-Host "コミットは作成済みです。pushの状態を確認してください。" -ForegroundColor Yellow
    }
    exit 1
}
