#Requires -Version 5.1
[CmdletBinding()]
param(
    [string]$RepoRoot = "C:\AI_VAULT_IBKR",
    [string]$Branch = "codex/day1-local-learning-integration",
    [Parameter(Mandatory = $true)]
    [ValidatePattern("^[0-9a-fA-F]{40}$")]
    [string]$ExpectedHead,
    [switch]$SkipTests,
    [string]$ReceiptRoot = "C:\ProgramData\CodexIBKR",
    [switch]$TestMode
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Invoke-NativeCommand {
    param(
        [Parameter(Mandatory = $true)][string]$FilePath,
        [Parameter(Mandatory = $true)][string[]]$Arguments
    )
    $PreviousPreference = $ErrorActionPreference
    try {
        # Windows PowerShell 5.1 can promote harmless native stderr while Stop is active.
        $ErrorActionPreference = "Continue"
        $Output = @(& $FilePath @Arguments 2>&1)
        $ExitCode = $LASTEXITCODE
    }
    finally {
        $ErrorActionPreference = $PreviousPreference
    }
    return [pscustomobject]@{
        ExitCode = $ExitCode
        Output = @($Output | ForEach-Object { [string]$_ })
    }
}

function Invoke-Git {
    param([Parameter(ValueFromRemainingArguments = $true)][string[]]$Arguments)
    $Result = Invoke-NativeCommand -FilePath "git" -Arguments (@(
        "-C", $script:ResolvedRepoRoot
    ) + $Arguments)
    if ($Result.ExitCode -ne 0) {
        throw "GIT_FAILED:EXIT_CODE=$($Result.ExitCode):git $($Arguments -join ' '):$($Result.Output -join ' | ')"
    }
    return @($Result.Output)
}

function Resolve-ApprovedRepoRoot {
    param([string]$Path, [switch]$AllowTestRoot)
    $Resolved = [IO.Path]::GetFullPath($Path).TrimEnd('\')
    $Approved = [IO.Path]::GetFullPath("C:\AI_VAULT_IBKR").TrimEnd('\')
    if ($AllowTestRoot) {
        if ($env:AI_VAULT_LOCAL_SYNC_TEST_MODE -ne "1") {
            throw "TEST_MODE_ENVIRONMENT_REQUIRED"
        }
        return $Resolved
    }
    if ($Resolved -ine $Approved) {
        throw "REPO_ROOT_NOT_APPROVED:$Resolved"
    }
    return $Resolved
}

function Get-InventoryHash {
    param([string[]]$Paths)
    $Normalized = @(
        $Paths |
            Where-Object { -not [string]::IsNullOrWhiteSpace($_) } |
            ForEach-Object { $_.Replace('\', '/') } |
            Sort-Object -CaseSensitive
    )
    $Bytes = [Text.Encoding]::UTF8.GetBytes($Normalized -join "`n")
    $Sha = [Security.Cryptography.SHA256]::Create()
    try {
        return ([BitConverter]::ToString($Sha.ComputeHash($Bytes))).Replace("-", "").ToLowerInvariant()
    }
    finally {
        $Sha.Dispose()
    }
}

function Get-FileSha256 {
    param([Parameter(Mandatory = $true)][string]$Path)
    $Stream = [IO.File]::OpenRead($Path)
    $Sha = [Security.Cryptography.SHA256]::Create()
    try {
        return ([BitConverter]::ToString($Sha.ComputeHash($Stream))).Replace("-", "").ToLowerInvariant()
    }
    finally {
        $Sha.Dispose()
        $Stream.Dispose()
    }
}

function Get-PathCollisions {
    param([string[]]$LocalPaths, [string[]]$TargetPaths)
    $Local = @{}
    foreach ($Path in $LocalPaths) {
        $Normalized = $Path.Replace('\', '/').Trim('/')
        if ($Normalized) { $Local[$Normalized.ToLowerInvariant()] = $Normalized }
    }
    $Target = @{}
    foreach ($Path in $TargetPaths) {
        $Normalized = $Path.Replace('\', '/').Trim('/')
        if ($Normalized) { $Target[$Normalized.ToLowerInvariant()] = $Normalized }
    }
    $Collisions = New-Object System.Collections.Generic.HashSet[string] ([StringComparer]::OrdinalIgnoreCase)
    foreach ($Key in $Target.Keys) {
        if ($Local.ContainsKey($Key)) { [void]$Collisions.Add($Local[$Key]) }
        $Parts = $Key.Split('/')
        for ($Index = 1; $Index -lt $Parts.Count; $Index++) {
            $Prefix = ($Parts[0..($Index - 1)] -join '/')
            if ($Local.ContainsKey($Prefix)) { [void]$Collisions.Add($Local[$Prefix]) }
        }
    }
    foreach ($Key in $Local.Keys) {
        $Parts = $Key.Split('/')
        for ($Index = 1; $Index -lt $Parts.Count; $Index++) {
            $Prefix = ($Parts[0..($Index - 1)] -join '/')
            if ($Target.ContainsKey($Prefix)) { [void]$Collisions.Add($Local[$Key]) }
        }
    }
    return @($Collisions | Sort-Object)
}

function Get-ReparseInventory {
    param([string]$Root)
    $PrefixLength = $Root.Length + 1
    return @(
        Get-ChildItem -LiteralPath $Root -Force -Recurse -Attributes ReparsePoint -ErrorAction SilentlyContinue |
            ForEach-Object {
                if ($_.FullName.Length -gt $PrefixLength) {
                    $_.FullName.Substring($PrefixLength).Replace('\', '/')
                }
            } |
            Where-Object { $_ }
    )
}

$script:ResolvedRepoRoot = Resolve-ApprovedRepoRoot -Path $RepoRoot -AllowTestRoot:$TestMode
if (-not (Test-Path -LiteralPath $script:ResolvedRepoRoot -PathType Container)) {
    throw "REPO_ROOT_NOT_FOUND:$script:ResolvedRepoRoot"
}
if (-not (Test-Path -LiteralPath (Join-Path $script:ResolvedRepoRoot ".git"))) {
    throw "NOT_A_GIT_WORKTREE:$script:ResolvedRepoRoot"
}
if ($null -eq (Get-Command git -ErrorAction SilentlyContinue)) { throw "GIT_NOT_FOUND" }
if ($null -eq (Get-Command python -ErrorAction SilentlyContinue)) { throw "PYTHON_NOT_FOUND" }
if ([string]::IsNullOrWhiteSpace($Branch) -or $Branch.StartsWith("-") -or $Branch.Contains("..")) {
    throw "INVALID_BRANCH:$Branch"
}
if (-not $TestMode) {
    $Principal = New-Object Security.Principal.WindowsPrincipal(
        [Security.Principal.WindowsIdentity]::GetCurrent()
    )
    if (-not $Principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
        throw "LOCAL_SYNC_REQUIRES_ELEVATED_ADMINISTRATOR"
    }
    if ([IO.Path]::GetFullPath($ReceiptRoot).TrimEnd('\') -ine "C:\ProgramData\CodexIBKR") {
        throw "RECEIPT_ROOT_NOT_APPROVED:$ReceiptRoot"
    }
}

Write-Host "[1/6] Verifying tracked state and inventories"
$OriginalHead = ([string](Invoke-Git -Arguments @("rev-parse", "HEAD") | Select-Object -First 1)).Trim()
$TrackedStatus = @(Invoke-Git -Arguments @("status", "--porcelain=v1", "--untracked-files=no") | Where-Object { $_ })
if ($TrackedStatus.Count -ne 0) {
    throw "LOCAL_SYNC_BLOCKED_TRACKED_TREE:$($TrackedStatus -join ';')"
}
$UntrackedBefore = @(Invoke-Git -Arguments @("ls-files", "--others", "--exclude-standard") | Where-Object { $_ })
$IgnoredBefore = @(Invoke-Git -Arguments @("ls-files", "--others", "--ignored", "--exclude-standard") | Where-Object { $_ })
$ReparseBefore = @(Get-ReparseInventory -Root $script:ResolvedRepoRoot)

Write-Host "[2/6] Fetching and binding the exact remote head"
[void](Invoke-Git -Arguments @("fetch", "origin", "--prune"))
$FetchSpec = "refs/heads/${Branch}:refs/remotes/origin/${Branch}"
[void](Invoke-Git -Arguments @("fetch", "origin", $FetchSpec))
$RemoteHead = ([string](Invoke-Git -Arguments @("rev-parse", "refs/remotes/origin/$Branch") | Select-Object -First 1)).Trim()
if ($RemoteHead -ine $ExpectedHead) {
    throw "LOCAL_SYNC_BLOCKED_REMOTE_HEAD_MISMATCH:EXPECTED=${ExpectedHead}:REMOTE=${RemoteHead}"
}
[void](Invoke-Git -Arguments @("cat-file", "-e", "$ExpectedHead^{commit}"))
$Ancestry = Invoke-NativeCommand -FilePath "git" -Arguments @(
    "-C", $script:ResolvedRepoRoot, "merge-base", "--is-ancestor", $OriginalHead, $ExpectedHead
)
if ($Ancestry.ExitCode -ne 0) {
    $MergeBaseResult = Invoke-NativeCommand -FilePath "git" -Arguments @(
        "-C", $script:ResolvedRepoRoot, "merge-base", $OriginalHead, $ExpectedHead
    )
    $MergeBase = if ($MergeBaseResult.ExitCode -eq 0) {
        ([string]($MergeBaseResult.Output | Select-Object -First 1)).Trim()
    }
    else { "NONE" }
    throw "LOCAL_SYNC_BLOCKED_NON_FAST_FORWARD:CURRENT=${OriginalHead}:TARGET=${ExpectedHead}:MERGE_BASE=${MergeBase}"
}

$ScriptRelative = "SYNC_LOCAL_CODEX_IBKR.ps1"
$ExecutingBlob = ([string](Invoke-Git -Arguments @("hash-object", "--", $PSCommandPath) | Select-Object -First 1)).Trim()
$TargetBlob = ([string](Invoke-Git -Arguments @("rev-parse", "${ExpectedHead}:$ScriptRelative") | Select-Object -First 1)).Trim()
if ($ExecutingBlob -ine $TargetBlob) {
    throw "LOCAL_SYNC_BLOCKED_SCRIPT_PROVENANCE:EXECUTING_BLOB=${ExecutingBlob}:TARGET_BLOB=${TargetBlob}"
}

Write-Host "[3/6] Checking untracked, ignored, case, directory, and reparse collisions"
$TargetPaths = @(Invoke-Git -Arguments @("ls-tree", "-r", "--name-only", $ExpectedHead))
$PreservedPaths = @($UntrackedBefore + $IgnoredBefore + $ReparseBefore | Select-Object -Unique)
$Collisions = @(Get-PathCollisions -LocalPaths $PreservedPaths -TargetPaths $TargetPaths)
if ($Collisions.Count -ne 0) {
    throw "LOCAL_SYNC_BLOCKED_PATH_COLLISION:COUNT=$($Collisions.Count):PATHS=$($Collisions -join ';')"
}

Write-Host "[4/6] Advancing the canonical checkout to the exact verified commit"
[void](Invoke-Git -Arguments @("checkout", "--detach", "--no-overwrite-ignore", $ExpectedHead))
$LocalHead = ([string](Invoke-Git -Arguments @("rev-parse", "HEAD") | Select-Object -First 1)).Trim()
if ($LocalHead -ine $ExpectedHead) { throw "LOCAL_HEAD_MISMATCH:LOCAL=${LocalHead}:EXPECTED=${ExpectedHead}" }

$RequiredFiles = @(
    "CODEX_HANDOFF_AUTONOMOUS_IBKR_V1.md",
    "CODEX_IBKR_AUTONOMOUS_RESEARCH_V1.md",
    "IBKR_PREREQUISITE_FINALIZATION_RUNBOOK.md",
    "FINALIZE_IBKR_PREREQUISITES.ps1",
    "RUN_IBKR_MARKET_DATA_GATE.ps1",
    "ibkr_paper_30d\autonomous_research.py",
    "ibkr_paper_30d\ibkr_research_tools.py",
    "ibkr_paper_30d\autonomous_execution.py",
    "ibkr_paper_30d\autonomous_runtime.py",
    "ibkr_paper_30d\autonomous_state.py",
    "ibkr_paper_30d\autonomous_service.py",
    "ibkr_paper_30d\experiment_ledger.py",
    "EXTERNAL_AUDIT_REMEDIATION_V1.md",
    "ibkr_paper_30d\runtime_integrity.py",
    "ibkr_paper_30d\experiment_control.py",
    "ibkr_paper_30d\prerequisite_tools.py"
)
$Missing = @($RequiredFiles | Where-Object {
    -not (Test-Path -LiteralPath (Join-Path $script:ResolvedRepoRoot $_) -PathType Leaf)
})
if ($Missing.Count -ne 0) { throw "REQUIRED_FILES_MISSING:$($Missing -join ',')" }

Write-Host "[5/6] Running local validation"
$ValidationOutput = $null
$ValidationExitCode = $null
if (-not $SkipTests) {
    $Validation = Invoke-NativeCommand -FilePath "python" -Arguments @(
        "-m", "pytest", "-q", "tests/ibkr_paper_30d"
    )
    $ValidationExitCode = $Validation.ExitCode
    $ValidationOutput = $Validation.Output -join [Environment]::NewLine
    if ($Validation.ExitCode -ne 0) {
        throw "LOCAL_VALIDATION_FAILED:EXIT_CODE=$($Validation.ExitCode):$($Validation.Output -join ' | ')"
    }
}

$PostTrackedStatus = @(Invoke-Git -Arguments @("status", "--porcelain=v1", "--untracked-files=no") | Where-Object { $_ })
if ($PostTrackedStatus.Count -ne 0) {
    throw "WORKTREE_TRACKED_STATE_CHANGED_AFTER_SYNC:$($PostTrackedStatus -join ';')"
}
$UntrackedAfter = @(Invoke-Git -Arguments @("ls-files", "--others", "--exclude-standard") | Where-Object { $_ })
$IgnoredAfter = @(Invoke-Git -Arguments @("ls-files", "--others", "--ignored", "--exclude-standard") | Where-Object { $_ })

Write-Host "[6/6] Writing a truthful, versioned sync receipt"
[void](New-Item -ItemType Directory -Path $ReceiptRoot -Force)
$RequiredHashes = [ordered]@{}
foreach ($Relative in $RequiredFiles) {
    $RequiredHashes[$Relative] = Get-FileSha256 -Path (
        Join-Path $script:ResolvedRepoRoot $Relative
    )
}
$CompletedAt = [DateTime]::UtcNow.ToString("o").Replace("+00:00", "Z")
$Stamp = [DateTime]::UtcNow.ToString("yyyyMMddTHHmmssfffZ")
$Receipt = [ordered]@{
    schema = "AI_VAULT_LOCAL_SYNC_RECEIPT_V2"
    completed_at_utc = $CompletedAt
    repo_root = $script:ResolvedRepoRoot
    branch = $Branch
    expected_head = $ExpectedHead.ToLowerInvariant()
    original_head = $OriginalHead.ToLowerInvariant()
    local_head = $LocalHead.ToLowerInvariant()
    remote_head = $RemoteHead.ToLowerInvariant()
    synchronized = ($LocalHead -ieq $RemoteHead -and $LocalHead -ieq $ExpectedHead)
    tracked_tree_clean_before = ($TrackedStatus.Count -eq 0)
    tracked_tree_clean_after = ($PostTrackedStatus.Count -eq 0)
    worktree_has_untracked = ($UntrackedAfter.Count -ne 0)
    untracked_count = $UntrackedAfter.Count
    untracked_inventory_sha256 = Get-InventoryHash -Paths $UntrackedAfter
    ignored_count = $IgnoredAfter.Count
    ignored_inventory_sha256 = Get-InventoryHash -Paths $IgnoredAfter
    reparse_point_count_before = $ReparseBefore.Count
    collision_count = $Collisions.Count
    executing_script_blob = $ExecutingBlob
    target_script_blob = $TargetBlob
    required_files_sha256 = $RequiredHashes
    local_validation_executed = -not $SkipTests
    local_validation_command = "python -m pytest -q tests/ibkr_paper_30d"
    local_validation_exit_code = $ValidationExitCode
    local_validation_output = $ValidationOutput
    paper_execution_armed = ([string]$env:IBKR_AUTONOMOUS_PAPER_ARMED).ToLowerInvariant() -eq "true"
}
$Json = $Receipt | ConvertTo-Json -Depth 10
$Encoding = New-Object Text.UTF8Encoding($false)
$VersionedReceipt = Join-Path $ReceiptRoot "local_repository_sync_receipt-$Stamp-$($LocalHead.Substring(0, 12)).json"
$LatestReceipt = Join-Path $ReceiptRoot "local_repository_sync_receipt.json"
$VersionedTemp = "$VersionedReceipt.tmp-$PID"
$LatestTemp = "$LatestReceipt.tmp-$PID"
[IO.File]::WriteAllText($VersionedTemp, $Json, $Encoding)
Move-Item -LiteralPath $VersionedTemp -Destination $VersionedReceipt
[IO.File]::WriteAllText($LatestTemp, $Json, $Encoding)
Move-Item -LiteralPath $LatestTemp -Destination $LatestReceipt -Force

if (-not $TestMode) {
    $Identities = @(
        New-Object Security.Principal.SecurityIdentifier("S-1-5-32-544"),
        New-Object Security.Principal.SecurityIdentifier("S-1-5-18"),
        ([Security.Principal.WindowsIdentity]::GetCurrent()).User
    )
    foreach ($Path in @($VersionedReceipt, $LatestReceipt)) {
        $Acl = Get-Acl -LiteralPath $Path
        $Acl.SetAccessRuleProtection($true, $true)
        foreach ($Identity in $Identities) {
            $Rule = New-Object Security.AccessControl.FileSystemAccessRule(
                $Identity, "FullControl", "Allow"
            )
            [void]$Acl.AddAccessRule($Rule)
        }
        Set-Acl -LiteralPath $Path -AclObject $Acl
    }
}

[ordered]@{
    status = "PASS"
    branch = $Branch
    head = $LocalHead
    local_matches_remote = $true
    preserved_untracked = $UntrackedAfter.Count
    preserved_ignored = $IgnoredAfter.Count
    collision_count = $Collisions.Count
    receipt = $LatestReceipt
    versioned_receipt = $VersionedReceipt
    paper_execution_armed = $Receipt.paper_execution_armed
} | ConvertTo-Json -Depth 6
