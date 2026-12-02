param(
    [string]$Model = "gemini-3.5-flash-lite",
    [ValidateSet("compare", "triage", "single", "team")]
    [string]$Mode = "compare",
    [ValidateSet("expanded", "pilot", "blind")]
    [string]$Suite = "expanded",
    [string]$Output = "benchmark/runs/live-comparison.json",
    [string]$BlindDirectory,
    [string[]]$Case,
    [int]$RequestsPerMinute = 12,
    [int]$ParallelCases = 2,
    [switch]$CompactPacket,
    [switch]$AuditTeam,
    [switch]$ProofAudit,
    [switch]$Resume
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root ".venv/Scripts/python.exe"
if (-not (Test-Path -LiteralPath $python)) {
    throw "Ejecuta uv sync --locked en Grants antes de iniciar el benchmark."
}

$Host.UI.RawUI.WindowTitle = "Grants - Gemini benchmark"
$providerFlag = $env:GOOGLE_GENAI_USE_ENTERPRISE
if (-not $providerFlag) { $providerFlag = $env:GOOGLE_GENAI_USE_VERTEXAI }

Push-Location -LiteralPath $root
try {
    $env:PYTHONUTF8 = "1"
    $arguments = @("benchmark/run.py", "--mode", $Mode, "--suite", $Suite, "--split", "all", "--model", $Model, "--out", $Output)
    if ($RequestsPerMinute -gt 0) {
        $arguments += @("--requests-per-minute", $RequestsPerMinute.ToString())
    }
    $arguments += @("--parallel-cases", $ParallelCases.ToString())
    if ($providerFlag -notin "true", "1") {
        switch ($Model) {
            "gemini-3.1-flash-lite" { $arguments += @("--input-usd-per-million", "0.25", "--output-usd-per-million", "1.50") }
            "gemini-3.5-flash-lite" { $arguments += @("--input-usd-per-million", "0.30", "--output-usd-per-million", "2.50") }
            "gemini-3.7-flash" { $arguments += @("--input-usd-per-million", "0.75", "--output-usd-per-million", "3.75") }
            "gemini-4-hydrogen" { $arguments += @("--input-usd-per-million", "1.50", "--output-usd-per-million", "7.50") }
            "gemma-4-31b-it" { $arguments += @("--input-usd-per-million", "0", "--output-usd-per-million", "0") }
            "gemma-4-26b-a4b-it" { $arguments += @("--input-usd-per-million", "0", "--output-usd-per-million", "0") }
        }
    }
    if ($BlindDirectory) { $arguments += @("--blind-dir", $BlindDirectory) }
    foreach ($caseId in $Case) { $arguments += @("--case", $caseId) }
    if ($CompactPacket) { $arguments += "--compact-packet" }
    if ($AuditTeam) { $arguments += "--audit-team" }
    if ($ProofAudit) { $arguments += "--proof-audit" }
    if ($Resume) { $arguments += "--resume" }
    & $python -u "scripts/gemini_credential.py" run -- $python -u @arguments
    $status = $LASTEXITCODE
} finally {
    Pop-Location
}
exit $status
