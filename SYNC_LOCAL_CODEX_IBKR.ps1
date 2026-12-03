#Requires -Version 5.1
[CmdletBinding()]
param(
    [string]$RepoRoot = "C:\AI_VAULT_IBKR",
    [string]$Branch = "codex/day1-review-fixes",
    [Parameter(Mandatory = $true)]
    [ValidatePattern("^[0-9a-fA-F]{40}$")]
    [string]$ExpectedHead,
    [switch]$SkipTests,
    [string]$ReceiptRoot = "C:\ProgramData\CodexIBKR",
    [string]$StateBackupManifest,
    [switch]$TestMode,
    [switch]$TestFailAfterCheckout,
    [switch]$TestFailAfterReceipt,
    [switch]$TestFailReceiptInvalidation,
    [switch]$RequireBackupEvidenceInTestMode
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

function Assert-VisibleGitIndex {
    # ls-files -v lowercases assume-unchanged tags and uses S for skip-worktree.
    $HiddenEntries = @(Invoke-Git -Arguments @("ls-files", "-v") | Where-Object {
        $_ -cmatch '^(?:[a-z]|S) '
    })
    if ($HiddenEntries.Count -ne 0) {
        throw "LOCAL_SYNC_BLOCKED_HIDDEN_INDEX_STATE:COUNT=$($HiddenEntries.Count):FIRST=$($HiddenEntries[0])"
    }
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

function Protect-ReceiptFile {
    param([Parameter(Mandatory = $true)][string]$Path)
    $Identities = @(
        [Security.Principal.SecurityIdentifier]::new("S-1-5-32-544"),
        [Security.Principal.SecurityIdentifier]::new("S-1-5-18"),
        ([Security.Principal.WindowsIdentity]::GetCurrent()).User
    )
    $Acl = Get-Acl -LiteralPath $Path
    $Acl.SetAccessRuleProtection($true, $true)
    foreach ($Identity in $Identities) {
        $Rule = [Security.AccessControl.FileSystemAccessRule]::new(
            $Identity,
            [Security.AccessControl.FileSystemRights]::FullControl,
            [Security.AccessControl.AccessControlType]::Allow
        )
        [void]$Acl.AddAccessRule($Rule)
    }
    Set-Acl -LiteralPath $Path -AclObject $Acl
    return (Get-Acl -LiteralPath $Path).Sddl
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

function Get-OperationalMaterialFingerprint {
    param([Parameter(Mandatory = $true)][string]$Root)
    $StateRoot = Join-Path $Root "state\ibkr_paper_30d"
    if (-not (Test-Path -LiteralPath $StateRoot -PathType Container)) {
        return [pscustomobject]@{
            Count = 0
            Sha256 = Get-InventoryHash -Paths @()
            SqliteCount = 0
            SqliteMetadataSha256 = Get-InventoryHash -Paths @()
        }
    }
    $Files = @(
        Get-ChildItem -LiteralPath $StateRoot -File -Force -Recurse -ErrorAction Stop |
            Sort-Object FullName -Unique
    )
    $ContentRows = New-Object System.Collections.Generic.List[string]
    $SqliteRows = New-Object System.Collections.Generic.List[string]
    foreach ($File in $Files) {
        $Relative = $File.FullName.Substring($Root.Length + 1).Replace('\', '/')
        if ($File.Name -match '(?i)\.(sqlite3|sqlite|db)(-wal|-shm)?$') {
            [void]$SqliteRows.Add(("{0}|{1}|{2}" -f (
                $Relative,
                $File.Length,
                $File.LastWriteTimeUtc.ToString("o")
            )))
        }
        else {
            $Relative = $File.FullName.Substring($Root.Length + 1).Replace('\', '/')
            [void]$ContentRows.Add(("{0}|{1}|{2}|{3}" -f (
                $Relative,
                $File.Length,
                $File.LastWriteTimeUtc.ToString("o"),
                (Get-FileSha256 -Path $File.FullName)
            )))
        }
    }
    return [pscustomobject]@{
        Count = $ContentRows.Count
        Sha256 = Get-InventoryHash -Paths $ContentRows
        SqliteCount = $SqliteRows.Count
        SqliteMetadataSha256 = Get-InventoryHash -Paths $SqliteRows
    }
}

function Get-SqliteBackupVerification {
    param(
        [Parameter(Mandatory = $true)][string]$Source,
        [Parameter(Mandatory = $true)][string]$Backup
    )
    $Code = @'
import hashlib, json, sqlite3, struct, sys
from pathlib import Path

def quoted(value):
    return '"' + value.replace('"', '""') + '"'

def feed(digest, value):
    if value is None:
        data = b"n"
    elif isinstance(value, bytes):
        data = b"b" + value
    elif isinstance(value, int):
        data = b"i" + str(value).encode("ascii")
    elif isinstance(value, float):
        data = b"f" + struct.pack(">d", value)
    else:
        data = b"s" + str(value).encode("utf-8", "surrogatepass")
    digest.update(len(data).to_bytes(8, "big"))
    digest.update(data)

def identity(path, *, integrity=False, immutable=False):
    target = Path(path).resolve()
    suffix = "&immutable=1" if immutable else ""
    connection = sqlite3.connect(f"{target.as_uri()}?mode=ro{suffix}", uri=True)
    try:
        connection.execute("BEGIN")
        check = connection.execute("PRAGMA integrity_check").fetchone()[0] if integrity else None
        schema = connection.execute(
            "SELECT type,name,tbl_name,COALESCE(sql,'') FROM sqlite_schema ORDER BY type,name"
        ).fetchall()
        tables = [row[0] for row in connection.execute(
            "SELECT name FROM sqlite_schema WHERE type='table' "
            "AND (name = 'sqlite_sequence' OR name NOT GLOB 'sqlite_*') ORDER BY name"
        )]
        digest = hashlib.sha256()
        feed(digest, json.dumps(schema, separators=(",", ":"), default=str))
        for table in tables:
            feed(digest, table)
            cursor = connection.cursor()
            try:
                cursor.execute(f"SELECT rowid,* FROM {quoted(table)} ORDER BY rowid")
            except sqlite3.Error:
                columns = [row[1] for row in connection.execute(
                    f"PRAGMA table_info({quoted(table)})"
                )]
                primary = [row[1] for row in sorted(
                    connection.execute(f"PRAGMA table_info({quoted(table)})"),
                    key=lambda row: row[5] or 10**9,
                ) if row[5]]
                order = primary or columns
                order_clause = ",".join(quoted(column) for column in order)
                cursor.execute(
                    f"SELECT * FROM {quoted(table)}"
                    + (f" ORDER BY {order_clause}" if order_clause else "")
                )
            count = 0
            while True:
                rows = cursor.fetchmany(512)
                if not rows:
                    break
                for row in rows:
                    for value in row:
                        feed(digest, value)
                    count += 1
            feed(digest, count)
        return digest.hexdigest(), check
    finally:
        connection.close()

source, backup = map(Path, sys.argv[1:3])
if source.samefile(backup):
    raise ValueError("SQLITE_BACKUP_ALIASES_SOURCE")
source_sha, _ = identity(source)
backup_sha, integrity = identity(backup, integrity=True, immutable=True)
Path(sys.argv[3]).write_text(
    json.dumps({"source_identity_sha256": source_sha,
                "backup_identity_sha256": backup_sha,
                "backup_integrity_check": integrity}, sort_keys=True),
    encoding="utf-8",
)
'@
    $ResultPath = [IO.Path]::GetTempFileName()
    $ScriptPath = "$ResultPath.py"
    try {
        [IO.File]::WriteAllText(
            $ScriptPath,
            $Code,
            (New-Object Text.UTF8Encoding($false))
        )
        $Result = Invoke-NativeCommand -FilePath "python" -Arguments @(
            $ScriptPath, $Source, $Backup, $ResultPath
        )
        if ($Result.ExitCode -ne 0) {
            throw "SQLITE_BACKUP_INDEPENDENT_VERIFICATION_FAILED:$($Result.Output -join ' | ')"
        }
        if (-not (Test-Path -LiteralPath $ResultPath -PathType Leaf)) {
            throw "SQLITE_BACKUP_INDEPENDENT_RESULT_MISSING"
        }
        return [IO.File]::ReadAllText($ResultPath, [Text.Encoding]::UTF8)
    }
    finally {
        if (Test-Path -LiteralPath $ResultPath) {
            Remove-Item -LiteralPath $ResultPath -Force
        }
        if (Test-Path -LiteralPath $ScriptPath) {
            Remove-Item -LiteralPath $ScriptPath -Force
        }
    }
}

function Invoke-SourceProvenanceVerification {
    param([string]$VerifierRoot, [string]$TargetRoot, [string]$Head)
    $VerificationCode = @'
import json, subprocess, sys
from pathlib import Path

verifier_root = Path.cwd().resolve()
sys.path.insert(0, str(verifier_root))
from ibkr_paper_30d.kernel_manifest import verify_kernel_manifest
from ibkr_paper_30d.runtime_provenance import build_approved_runtime_material, verify_runtime_provenance

head = sys.argv[1]
root = Path(sys.argv[2]).resolve()
manifest_name = "IMMUTABLE_EXECUTION_KERNEL_MANIFEST.json"
manifest_bytes = subprocess.check_output(["git", "show", f"{head}:{manifest_name}"])
if (root / manifest_name).read_bytes() != manifest_bytes:
    raise ValueError("KERNEL_MANIFEST_BYTES_DO_NOT_MATCH_APPROVED_TARGET")
kernel = verify_kernel_manifest(root, json.loads(manifest_bytes))
material = build_approved_runtime_material(verifier_root, head)
runtime = verify_runtime_provenance(root, material, loaded_module_files=[])
for report in (kernel, runtime):
    report["verified_repo_root"] = str(root)
print(json.dumps({"kernel": kernel, "runtime": runtime}, sort_keys=True))
raise SystemExit(0 if kernel.get("verified") and runtime.get("gate_status") == "PASS" else 1)
'@
    # Windows PowerShell 5.1 can strip embedded double quotes from native argv.
    $VerificationBytes = [Text.Encoding]::UTF8.GetBytes($VerificationCode)
    $EncodedVerification = [Convert]::ToBase64String($VerificationBytes)
    $VerificationBootstrap = "exec(__import__('base64').b64decode('$EncodedVerification'))"
    Push-Location -LiteralPath $VerifierRoot
    try {
        $Verification = Invoke-NativeCommand -FilePath "python" -Arguments @(
            "-I", "-B", "-c", $VerificationBootstrap, $Head, $TargetRoot
        )
    }
    finally {
        Pop-Location
    }
    if ($Verification.ExitCode -ne 0) {
        throw "LOCAL_PROVENANCE_VALIDATION_FAILED:ROOT=${TargetRoot}:EXIT_CODE=$($Verification.ExitCode):$($Verification.Output -join ' | ')"
    }
    return (($Verification.Output | Select-Object -Last 1) | ConvertFrom-Json)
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
if (($TestFailAfterCheckout -or $TestFailAfterReceipt -or $TestFailReceiptInvalidation -or $RequireBackupEvidenceInTestMode) -and -not $TestMode) {
    throw "TEST_FAILURE_INJECTION_REQUIRES_TEST_MODE"
}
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
    "ibkr_paper_30d\prerequisite_tools.py",
    "IMMUTABLE_EXECUTION_KERNEL_MANIFEST.json"
)

Write-Host "[1/8] Verifying tracked state, material fingerprints, and backup evidence"
$OriginalHead = ([string](Invoke-Git -Arguments @("rev-parse", "HEAD") | Select-Object -First 1)).Trim()
Assert-VisibleGitIndex
$TrackedStatus = @(Invoke-Git -Arguments @("status", "--porcelain=v1", "--untracked-files=no") | Where-Object { $_ })
if ($TrackedStatus.Count -ne 0) {
    throw "LOCAL_SYNC_BLOCKED_TRACKED_TREE:$($TrackedStatus -join ';')"
}
$StateBackupEvidence = $null
if (-not $TestMode -or $RequireBackupEvidenceInTestMode) {
    if ([string]::IsNullOrWhiteSpace($StateBackupManifest)) {
        throw "CONSISTENT_STATE_BACKUP_MANIFEST_REQUIRED"
    }
    $ResolvedBackupManifest = [IO.Path]::GetFullPath($StateBackupManifest)
    if (-not (Test-Path -LiteralPath $ResolvedBackupManifest -PathType Leaf)) {
        throw "CONSISTENT_STATE_BACKUP_MANIFEST_NOT_FOUND:$ResolvedBackupManifest"
    }
    $StateBackupEvidence = Get-Content -LiteralPath $ResolvedBackupManifest -Raw | ConvertFrom-Json
    $ExpectedDatabase = [IO.Path]::GetFullPath(
        (Join-Path $script:ResolvedRepoRoot "state\ibkr_paper_30d\autonomous.sqlite3")
    )
    $BackupDatabase = [IO.Path]::GetFullPath([string]$StateBackupEvidence.backup)
    [DateTimeOffset]$CreatedAt = [DateTimeOffset]::MinValue
    if (-not [DateTimeOffset]::TryParse([string]$StateBackupEvidence.created_at_utc, [ref]$CreatedAt)) {
        throw "CONSISTENT_STATE_BACKUP_VERIFICATION_FAILED:INVALID_CREATED_AT:$ResolvedBackupManifest"
    }
    $BackupAgeSeconds = ([DateTimeOffset]::UtcNow - $CreatedAt.ToUniversalTime()).TotalSeconds
    if (
        [string]$StateBackupEvidence.schema -ne "DAY1_SQLITE_CONSISTENT_BACKUP_V2" -or
        [IO.Path]::GetFullPath([string]$StateBackupEvidence.source) -ine $ExpectedDatabase -or
        $BackupDatabase -ieq $ExpectedDatabase -or
        $BackupAgeSeconds -lt -60 -or
        $BackupAgeSeconds -gt 14400 -or
        [string]$StateBackupEvidence.integrity_check -ne "ok" -or
        -not (Test-Path -LiteralPath $ExpectedDatabase -PathType Leaf) -or
        (Get-Item -LiteralPath $ExpectedDatabase).Length -ne [long]$StateBackupEvidence.source_size -or
        -not (Test-Path -LiteralPath $BackupDatabase -PathType Leaf) -or
        (Get-Item -LiteralPath $BackupDatabase).Length -ne [long]$StateBackupEvidence.backup_size -or
        (Get-FileSha256 -Path $BackupDatabase) -ine [string]$StateBackupEvidence.backup_sha256
    ) {
        throw "CONSISTENT_STATE_BACKUP_VERIFICATION_FAILED:$ResolvedBackupManifest"
    }
    $IndependentVerificationJson = [string](Get-SqliteBackupVerification `
        -Source $ExpectedDatabase `
        -Backup $BackupDatabase)
    if ([string]::IsNullOrWhiteSpace($IndependentVerificationJson)) {
        throw "CONSISTENT_STATE_BACKUP_INDEPENDENT_RESULT_EMPTY:$ResolvedBackupManifest"
    }
    $IndependentVerification = $IndependentVerificationJson | ConvertFrom-Json
    $IndependentProperties = @(
        $IndependentVerification | Get-Member -MemberType NoteProperty | Select-Object -ExpandProperty Name
    )
    if (
        $IndependentProperties -notcontains "backup_integrity_check" -or
        $IndependentProperties -notcontains "source_identity_sha256" -or
        $IndependentProperties -notcontains "backup_identity_sha256"
    ) {
        throw "CONSISTENT_STATE_BACKUP_INDEPENDENT_RESULT_INVALID:$ResolvedBackupManifest"
    }
    if (
        [string]$IndependentVerification.backup_integrity_check -ne "ok" -or
        [string]$IndependentVerification.source_identity_sha256 -ine [string]$StateBackupEvidence.source_identity_sha256 -or
        [string]$IndependentVerification.backup_identity_sha256 -ine [string]$StateBackupEvidence.backup_identity_sha256 -or
        [string]$IndependentVerification.source_identity_sha256 -ine [string]$IndependentVerification.backup_identity_sha256
    ) {
        throw "CONSISTENT_STATE_BACKUP_IDENTITY_MISMATCH:$ResolvedBackupManifest"
    }
    $StateBackupEvidence = [ordered]@{
        manifest_path = $ResolvedBackupManifest
        manifest_sha256 = Get-FileSha256 -Path $ResolvedBackupManifest
        created_at_utc = $CreatedAt.ToUniversalTime().ToString("o")
        backup_age_seconds = [Math]::Round($BackupAgeSeconds, 3)
        source_path = $ExpectedDatabase
        source_size = (Get-Item -LiteralPath $ExpectedDatabase).Length
        source_identity_sha256 = ([string]$IndependentVerification.source_identity_sha256).ToLowerInvariant()
        backup_path = $BackupDatabase
        backup_sha256 = ([string]$StateBackupEvidence.backup_sha256).ToLowerInvariant()
        backup_size = [long]$StateBackupEvidence.backup_size
        backup_identity_sha256 = ([string]$IndependentVerification.backup_identity_sha256).ToLowerInvariant()
        integrity_check = [string]$IndependentVerification.backup_integrity_check
    }
}

# A read-only WAL connection can create or refresh SQLite's coordination files.
# Capture the preservation baseline after verification has closed that connection.
$UntrackedBefore = @(Invoke-Git -Arguments @("ls-files", "--others", "--exclude-standard") | Where-Object { $_ })
$IgnoredBefore = @(Invoke-Git -Arguments @("ls-files", "--others", "--ignored", "--exclude-standard") | Where-Object { $_ })
$ReparseBefore = @(Get-ReparseInventory -Root $script:ResolvedRepoRoot)
$OperationalMaterialBefore = Get-OperationalMaterialFingerprint -Root $script:ResolvedRepoRoot

Write-Host "[2/8] Fetching and binding the exact remote head"
[string]$OriginUrl = ([string](Invoke-Git -Arguments @("remote", "get-url", "origin") | Select-Object -First 1)).Trim()
if (-not $TestMode) {
    $ApprovedOrigins = @(
        "https://github.com/cesarmanuel8102/AI_Vault.git",
        "https://github.com/cesarmanuel8102/AI_Vault",
        "git@github.com:cesarmanuel8102/AI_Vault.git"
    )
    if ($ApprovedOrigins -notcontains $OriginUrl) {
        throw "LOCAL_SYNC_BLOCKED_UNEXPECTED_ORIGIN:$OriginUrl"
    }
}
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

Write-Host "[3/8] Checking untracked, ignored, case, directory, and reparse collisions"
$TargetPaths = @(Invoke-Git -Arguments @("ls-tree", "-r", "--name-only", $ExpectedHead))
$PreservedPaths = @($UntrackedBefore + $IgnoredBefore + $ReparseBefore | Select-Object -Unique)
$Collisions = @(Get-PathCollisions -LocalPaths $PreservedPaths -TargetPaths $TargetPaths)
if ($Collisions.Count -ne 0) {
    throw "LOCAL_SYNC_BLOCKED_PATH_COLLISION:COUNT=$($Collisions.Count):PATHS=$($Collisions -join ';')"
}

Write-Host "[4/8] Validating the target in an isolated temporary worktree"
$ValidationOutput = $null
$ValidationExitCode = $null
$ValidationRoot = Join-Path ([IO.Path]::GetTempPath()) (
    "codex-day1-sync-validation-{0}-{1}" -f $PID, ([Guid]::NewGuid().ToString("N"))
)
# Keep the isolated verifier available through canonical receipt publication.
try {
    [void](Invoke-Git -Arguments @("worktree", "add", "--detach", $ValidationRoot, $ExpectedHead))
    $Missing = @($RequiredFiles | Where-Object {
        -not (Test-Path -LiteralPath (Join-Path $ValidationRoot $_) -PathType Leaf)
    })
    if ($Missing.Count -ne 0) { throw "REQUIRED_FILES_MISSING:$($Missing -join ',')" }
    Push-Location -LiteralPath $ValidationRoot
    try {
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
    }
    finally {
        Pop-Location
    }
    $CandidateVerification = Invoke-SourceProvenanceVerification `
        -VerifierRoot $ValidationRoot -TargetRoot $ValidationRoot -Head $ExpectedHead

Write-Host "[5/8] Preflighting receipt storage and ACL policy"
$ReceiptRootPresentBefore = Test-Path -LiteralPath $ReceiptRoot
$ReceiptRootSddlBefore = if ($TestMode) {
    $null
}
elseif ($ReceiptRootPresentBefore) {
    (Get-Acl -LiteralPath $ReceiptRoot).Sddl
}
else { $null }
[void](New-Item -ItemType Directory -Path $ReceiptRoot -Force)
$ReceiptRootSddlAfter = if ($TestMode) {
    $null
}
else { (Get-Acl -LiteralPath $ReceiptRoot).Sddl }
$ReceiptAclProbeSddl = $null
if (-not $TestMode) {
    $Probe = Join-Path $ReceiptRoot (".local-sync-acl-probe-{0}-{1}.tmp" -f $PID, ([Guid]::NewGuid().ToString("N")))
    try {
        [IO.File]::WriteAllText($Probe, "LOCAL_SYNC_ACL_PROBE", (New-Object Text.UTF8Encoding($false)))
        $ReceiptAclProbeSddl = Protect-ReceiptFile -Path $Probe
    }
    finally {
        if (Test-Path -LiteralPath $Probe) { Remove-Item -LiteralPath $Probe -Force }
    }
}

if (([string](Invoke-Git -Arguments @("rev-parse", "HEAD") | Select-Object -First 1)).Trim() -ine $OriginalHead) {
    throw "CANONICAL_HEAD_CHANGED_DURING_VALIDATION"
}
Assert-VisibleGitIndex
$TrackedBeforeAdvance = @(Invoke-Git -Arguments @("status", "--porcelain=v1", "--untracked-files=no") | Where-Object { $_ })
if ($TrackedBeforeAdvance.Count -ne 0) {
    throw "CANONICAL_TRACKED_STATE_CHANGED_DURING_VALIDATION:$($TrackedBeforeAdvance -join ';')"
}

Write-Host "[6/8] Advancing the canonical checkout after validation passed"
$CheckoutAdvanced = $false
$CreatedPassReceipts = New-Object System.Collections.Generic.List[string]
$PendingReceiptFiles = New-Object System.Collections.Generic.List[string]
$SyncCommitted = $false
try {
[void](Invoke-Git -Arguments @("checkout", "--detach", "--no-overwrite-ignore", $ExpectedHead))
$CheckoutAdvanced = $true
$LocalHead = ([string](Invoke-Git -Arguments @("rev-parse", "HEAD") | Select-Object -First 1)).Trim()
if ($LocalHead -ine $ExpectedHead) { throw "LOCAL_HEAD_MISMATCH:LOCAL=${LocalHead}:EXPECTED=${ExpectedHead}" }
if ($TestFailAfterCheckout) { throw "TEST_INJECTED_POST_CHECKOUT_FAILURE" }

$PostTrackedStatus = @(Invoke-Git -Arguments @("status", "--porcelain=v1", "--untracked-files=no") | Where-Object { $_ })
if ($PostTrackedStatus.Count -ne 0) {
    throw "WORKTREE_TRACKED_STATE_CHANGED_AFTER_SYNC:$($PostTrackedStatus -join ';')"
}
$UntrackedAfter = @(Invoke-Git -Arguments @("ls-files", "--others", "--exclude-standard") | Where-Object { $_ })
$IgnoredAfter = @(Invoke-Git -Arguments @("ls-files", "--others", "--ignored", "--exclude-standard") | Where-Object { $_ })
$ReparseAfter = @(Get-ReparseInventory -Root $script:ResolvedRepoRoot)
$OperationalMaterialAfter = Get-OperationalMaterialFingerprint -Root $script:ResolvedRepoRoot
$UntrackedHashBefore = Get-InventoryHash -Paths $UntrackedBefore
$UntrackedHashAfter = Get-InventoryHash -Paths $UntrackedAfter
$IgnoredHashBefore = Get-InventoryHash -Paths $IgnoredBefore
$IgnoredHashAfter = Get-InventoryHash -Paths $IgnoredAfter
$ReparseHashBefore = Get-InventoryHash -Paths $ReparseBefore
$ReparseHashAfter = Get-InventoryHash -Paths $ReparseAfter
if (
    $UntrackedBefore.Count -ne $UntrackedAfter.Count -or
    $UntrackedHashBefore -ne $UntrackedHashAfter -or
    $IgnoredBefore.Count -ne $IgnoredAfter.Count -or
    $IgnoredHashBefore -ne $IgnoredHashAfter -or
    $ReparseBefore.Count -ne $ReparseAfter.Count -or
    $ReparseHashBefore -ne $ReparseHashAfter -or
    $OperationalMaterialBefore.Count -ne $OperationalMaterialAfter.Count -or
    $OperationalMaterialBefore.Sha256 -ne $OperationalMaterialAfter.Sha256 -or
    $OperationalMaterialBefore.SqliteCount -ne $OperationalMaterialAfter.SqliteCount -or
    $OperationalMaterialBefore.SqliteMetadataSha256 -ne $OperationalMaterialAfter.SqliteMetadataSha256
) {
    throw "OPERATING_STATE_INVENTORY_CHANGED_DURING_SYNC"
}

Write-Host "[7/8] Writing a truthful, versioned sync receipt"
$RequiredHashes = [ordered]@{}
foreach ($Relative in $RequiredFiles) {
    $RequiredHashes[$Relative] = Get-FileSha256 -Path (
        Join-Path $script:ResolvedRepoRoot $Relative
    )
}
$Stamp = [DateTime]::UtcNow.ToString("yyyyMMddTHHmmssfffZ")
$VersionedReceipt = Join-Path $ReceiptRoot "local_repository_sync_receipt-$Stamp-$($LocalHead.Substring(0, 12)).json"
$LatestReceipt = Join-Path $ReceiptRoot "local_repository_sync_receipt.json"
$AclEvidenceReceipt = Join-Path $ReceiptRoot "local_repository_sync_acl-$Stamp-$($LocalHead.Substring(0, 12)).json"
$Receipt = [ordered]@{
    schema = "AI_VAULT_LOCAL_SYNC_RECEIPT_V3"
    status = "PENDING_CANONICAL_COMMIT"
    completed_at_utc = $null
    repo_root = $script:ResolvedRepoRoot
    branch = $Branch
    origin_url = $OriginUrl
    expected_head = $ExpectedHead.ToLowerInvariant()
    original_head = $OriginalHead.ToLowerInvariant()
    local_head = $LocalHead.ToLowerInvariant()
    remote_head = $RemoteHead.ToLowerInvariant()
    synchronized = ($LocalHead -ieq $RemoteHead -and $LocalHead -ieq $ExpectedHead)
    tracked_tree_clean_before = ($TrackedStatus.Count -eq 0)
    tracked_tree_clean_after = ($PostTrackedStatus.Count -eq 0)
    worktree_has_untracked = ($UntrackedAfter.Count -ne 0)
    untracked_count_before = $UntrackedBefore.Count
    untracked_count_after = $UntrackedAfter.Count
    untracked_inventory_sha256_before = $UntrackedHashBefore
    untracked_inventory_sha256_after = $UntrackedHashAfter
    ignored_count_before = $IgnoredBefore.Count
    ignored_count_after = $IgnoredAfter.Count
    ignored_inventory_sha256_before = $IgnoredHashBefore
    ignored_inventory_sha256_after = $IgnoredHashAfter
    reparse_point_count_before = $ReparseBefore.Count
    reparse_point_count_after = $ReparseAfter.Count
    reparse_inventory_sha256_before = $ReparseHashBefore
    reparse_inventory_sha256_after = $ReparseHashAfter
    operational_material_count_before = $OperationalMaterialBefore.Count
    operational_material_count_after = $OperationalMaterialAfter.Count
    operational_material_sha256_before = $OperationalMaterialBefore.Sha256
    operational_material_sha256_after = $OperationalMaterialAfter.Sha256
    sqlite_material_count_before = $OperationalMaterialBefore.SqliteCount
    sqlite_material_count_after = $OperationalMaterialAfter.SqliteCount
    sqlite_material_metadata_sha256_before = $OperationalMaterialBefore.SqliteMetadataSha256
    sqlite_material_metadata_sha256_after = $OperationalMaterialAfter.SqliteMetadataSha256
    consistent_state_backup = $StateBackupEvidence
    collision_count = $Collisions.Count
    executing_script_blob = $ExecutingBlob
    target_script_blob = $TargetBlob
    kernel_manifest_verification = $null
    runtime_provenance = $null
    candidate_kernel_manifest_verification = $CandidateVerification.kernel
    candidate_runtime_provenance = $CandidateVerification.runtime
    required_files_sha256 = $RequiredHashes
    local_validation_executed = -not $SkipTests
    local_validation_command = "python -m pytest -q tests/ibkr_paper_30d"
    local_validation_exit_code = $ValidationExitCode
    local_validation_output = $ValidationOutput
    receipt_root_present_before = $ReceiptRootPresentBefore
    receipt_root_sddl_before = $ReceiptRootSddlBefore
    receipt_root_sddl_after = $ReceiptRootSddlAfter
    receipt_acl_probe_sddl = $ReceiptAclProbeSddl
    receipt_acl_applied = -not $TestMode
    receipt_acl_evidence_path = $AclEvidenceReceipt
    canonical_receipt_published_last = $true
    paper_execution_armed = ([string]$env:IBKR_AUTONOMOUS_PAPER_ARMED).ToLowerInvariant() -eq "true"
}
$PreparedJson = $Receipt | ConvertTo-Json -Depth 10
$Encoding = New-Object Text.UTF8Encoding($false)
$VersionedTemp = "$VersionedReceipt.tmp-$PID"
$LatestTemp = "$LatestReceipt.tmp-$PID"
[IO.File]::WriteAllText($VersionedTemp, $PreparedJson, $Encoding)
[void]$PendingReceiptFiles.Add($VersionedTemp)
[IO.File]::WriteAllText($LatestTemp, $PreparedJson, $Encoding)
[void]$PendingReceiptFiles.Add($LatestTemp)
if (-not $TestMode) {
    [void](Protect-ReceiptFile -Path $VersionedTemp)
    [void](Protect-ReceiptFile -Path $LatestTemp)
}
Move-Item -LiteralPath $VersionedTemp -Destination $VersionedReceipt
[void]$CreatedPassReceipts.Add($VersionedReceipt)

Write-Host "[8/8] Verifying receipt ACLs and final state"
$ReceiptAclEvidence = if ($TestMode) {
    [ordered]@{
        schema = "AI_VAULT_LOCAL_SYNC_ACL_EVIDENCE_V1"
        status = "PENDING_CANONICAL_COMMIT"
        receipt_sha256 = Get-FileSha256 -Path $VersionedReceipt
        versioned_receipt_sddl = $null
        latest_receipt_sddl = $null
    }
}
else {
    [ordered]@{
        schema = "AI_VAULT_LOCAL_SYNC_ACL_EVIDENCE_V1"
        status = "PENDING_CANONICAL_COMMIT"
        receipt_sha256 = Get-FileSha256 -Path $VersionedReceipt
        versioned_receipt_sddl = (Get-Acl -LiteralPath $VersionedReceipt).Sddl
        latest_receipt_sddl = (Get-Acl -LiteralPath $LatestTemp).Sddl
    }
}
$AclEvidenceTemp = "$AclEvidenceReceipt.tmp-$PID"
[IO.File]::WriteAllText(
    $AclEvidenceTemp,
    ($ReceiptAclEvidence | ConvertTo-Json -Depth 6),
    $Encoding
)
[void]$PendingReceiptFiles.Add($AclEvidenceTemp)
if (-not $TestMode) {
    [void](Protect-ReceiptFile -Path $AclEvidenceTemp)
}
Move-Item -LiteralPath $AclEvidenceTemp -Destination $AclEvidenceReceipt
[void]$CreatedPassReceipts.Add($AclEvidenceReceipt)
if ($TestFailAfterReceipt) { throw "TEST_INJECTED_POST_RECEIPT_FAILURE" }
# Use the validated checkout's verifier while measuring the canonical checkout.
$CanonicalVerification = Invoke-SourceProvenanceVerification `
    -VerifierRoot $ValidationRoot -TargetRoot $script:ResolvedRepoRoot -Head $ExpectedHead
if (
    $CanonicalVerification.kernel.actual_sha256 -cne $CandidateVerification.kernel.actual_sha256 -or
    $CanonicalVerification.runtime.material_sha256 -cne $CandidateVerification.runtime.material_sha256
) {
    throw "CANONICAL_PROVENANCE_DIFFERS_FROM_VALIDATED_TARGET"
}
Assert-VisibleGitIndex
$FinalHead = ([string](Invoke-Git -Arguments @("rev-parse", "HEAD") | Select-Object -First 1)).Trim()
$FinalTrackedStatus = @(Invoke-Git -Arguments @("status", "--porcelain=v1", "--untracked-files=no") | Where-Object { $_ })
if ($FinalHead -ine $ExpectedHead -or $FinalTrackedStatus.Count -ne 0) {
    throw "CANONICAL_TRACKED_STATE_CHANGED_BEFORE_RECEIPT_COMMIT"
}
$Receipt.kernel_manifest_verification = $CanonicalVerification.kernel
$Receipt.runtime_provenance = $CanonicalVerification.runtime
$Receipt.completed_at_utc = [DateTime]::UtcNow.ToString("o").Replace("+00:00", "Z")
$Receipt.status = "PASS"
$Json = $Receipt | ConvertTo-Json -Depth 10
[IO.File]::WriteAllText($LatestTemp, $Json, $Encoding)
Move-Item -LiteralPath $LatestTemp -Destination $LatestReceipt -Force
[void]$CreatedPassReceipts.Add($LatestReceipt)
$SyncCommitted = $true

$VersionedCommitTemp = "$VersionedReceipt.commit-$PID"
[IO.File]::WriteAllText($VersionedCommitTemp, $Json, $Encoding)
if (-not $TestMode) {
    [void](Protect-ReceiptFile -Path $VersionedCommitTemp)
}
Move-Item -LiteralPath $VersionedCommitTemp -Destination $VersionedReceipt -Force
$CommittedAclEvidence = if ($TestMode) {
    [ordered]@{
        schema = "AI_VAULT_LOCAL_SYNC_ACL_EVIDENCE_V1"
        status = "PASS"
        receipt_sha256 = Get-FileSha256 -Path $VersionedReceipt
        versioned_receipt_sddl = $null
        latest_receipt_sddl = $null
    }
}
else {
    [ordered]@{
        schema = "AI_VAULT_LOCAL_SYNC_ACL_EVIDENCE_V1"
        status = "PASS"
        receipt_sha256 = Get-FileSha256 -Path $VersionedReceipt
        versioned_receipt_sddl = (Get-Acl -LiteralPath $VersionedReceipt).Sddl
        latest_receipt_sddl = (Get-Acl -LiteralPath $LatestReceipt).Sddl
    }
}
$AclCommitTemp = "$AclEvidenceReceipt.commit-$PID"
[IO.File]::WriteAllText(
    $AclCommitTemp,
    ($CommittedAclEvidence | ConvertTo-Json -Depth 6),
    $Encoding
)
if (-not $TestMode) {
    [void](Protect-ReceiptFile -Path $AclCommitTemp)
}
Move-Item -LiteralPath $AclCommitTemp -Destination $AclEvidenceReceipt -Force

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
    acl_evidence_receipt = $AclEvidenceReceipt
    paper_execution_armed = $Receipt.paper_execution_armed
} | ConvertTo-Json -Depth 6
}
catch {
    $Failure = $_.Exception.Message
    if ($SyncCommitted) {
        throw "LOCAL_SYNC_COMMITTED_REPORTING_FAILURE:$Failure"
    }
    $RollbackStatus = "NOT_REQUIRED"
    $FailureStamp = [DateTime]::UtcNow.ToString("yyyyMMddTHHmmssfffZ")
    $ReceiptInvalidationErrors = New-Object System.Collections.Generic.List[string]
    foreach ($PendingReceipt in $PendingReceiptFiles) {
        try {
            if (Test-Path -LiteralPath $PendingReceipt -PathType Leaf) {
                Remove-Item -LiteralPath $PendingReceipt -Force
            }
        }
        catch {
            [void]$ReceiptInvalidationErrors.Add("PENDING:$($_.Exception.Message)")
        }
    }
    foreach ($CreatedReceipt in $CreatedPassReceipts) {
        try {
            if ($TestFailReceiptInvalidation) {
                throw "TEST_INJECTED_RECEIPT_INVALIDATION_FAILURE:$CreatedReceipt"
            }
            if (Test-Path -LiteralPath $CreatedReceipt -PathType Leaf) {
                Move-Item `
                    -LiteralPath $CreatedReceipt `
                    -Destination "$CreatedReceipt.invalidated-$FailureStamp" `
                    -Force
            }
        }
        catch {
            [void]$ReceiptInvalidationErrors.Add($_.Exception.Message)
        }
    }
    if ($CheckoutAdvanced) {
        $ObservedHeadResult = Invoke-NativeCommand -FilePath "git" -Arguments @(
            "-C", $script:ResolvedRepoRoot, "rev-parse", "HEAD"
        )
        $ObservedHead = if ($ObservedHeadResult.ExitCode -eq 0) {
            ([string]($ObservedHeadResult.Output | Select-Object -First 1)).Trim()
        }
        else { "UNKNOWN" }
        $ObservedTracked = Invoke-NativeCommand -FilePath "git" -Arguments @(
            "-C", $script:ResolvedRepoRoot, "status", "--porcelain=v1", "--untracked-files=no"
        )
        $ObservedIndexVisible = $true
        try {
            Assert-VisibleGitIndex
        }
        catch {
            $ObservedIndexVisible = $false
        }
        if (
            $ObservedHead -ieq $ExpectedHead -and
            $ObservedIndexVisible -and
            $ObservedTracked.ExitCode -eq 0 -and
            @($ObservedTracked.Output | Where-Object { $_ }).Count -eq 0
        ) {
            $Rollback = Invoke-NativeCommand -FilePath "git" -Arguments @(
                "-C", $script:ResolvedRepoRoot, "checkout", "--detach", "--no-overwrite-ignore", $OriginalHead
            )
            $RollbackStatus = if ($Rollback.ExitCode -eq 0) { "ROLLED_BACK" } else { "ROLLBACK_FAILED" }
        }
        else {
            $RollbackStatus = "UNSAFE_TO_ROLL_BACK"
        }
    }
    foreach ($CreatedReceipt in $CreatedPassReceipts) {
        try {
            if ($TestFailReceiptInvalidation) {
                throw "TEST_INJECTED_RECEIPT_INVALIDATION_RETRY_FAILURE:$CreatedReceipt"
            }
            if (Test-Path -LiteralPath $CreatedReceipt -PathType Leaf) {
                Move-Item `
                    -LiteralPath $CreatedReceipt `
                    -Destination "$CreatedReceipt.invalidated-$FailureStamp-retry" `
                    -Force
            }
        }
        catch {
            [void]$ReceiptInvalidationErrors.Add("RETRY:$($_.Exception.Message)")
        }
    }
    try {
        $FailurePath = Join-Path $ReceiptRoot "local_repository_sync_incomplete-$FailureStamp.json"
        $FailureEvidence = [ordered]@{
            schema = "AI_VAULT_LOCAL_SYNC_INCOMPLETE_V1"
            status = $RollbackStatus
            occurred_at_utc = [DateTime]::UtcNow.ToString("o").Replace("+00:00", "Z")
            original_head = $OriginalHead
            expected_head = $ExpectedHead
            failure = $Failure
            receipt_invalidation_errors = @($ReceiptInvalidationErrors)
        }
        [IO.File]::WriteAllText(
            $FailurePath,
            ($FailureEvidence | ConvertTo-Json -Depth 5),
            (New-Object Text.UTF8Encoding($false))
        )
        if (-not $TestMode) { [void](Protect-ReceiptFile -Path $FailurePath) }
    }
    catch {
        Write-Warning "LOCAL_SYNC_FAILURE_EVIDENCE_WRITE_FAILED:$($_.Exception.Message)"
    }
    if ($RollbackStatus -eq "ROLLED_BACK") {
        throw "LOCAL_SYNC_ROLLED_BACK_AFTER_FAILURE:$Failure"
    }
    throw "LOCAL_SYNC_INCOMPLETE_REQUIRES_MANUAL_RECOVERY:ROLLBACK=${RollbackStatus}:$Failure"
}
}
finally {
    $Cleanup = Invoke-NativeCommand -FilePath "git" -Arguments @(
        "-C", $script:ResolvedRepoRoot, "worktree", "remove", "--force", $ValidationRoot
    )
    if ($Cleanup.ExitCode -ne 0 -and (Test-Path -LiteralPath $ValidationRoot)) {
        Write-Warning "TEMPORARY_VALIDATION_WORKTREE_CLEANUP_FAILED:$($Cleanup.Output -join ' | ')"
    }
}
