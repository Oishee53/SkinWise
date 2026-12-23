<#
.SYNOPSIS
  The Makefile targets for Windows PowerShell, where `make` is not installed.

.EXAMPLE
  .\scripts\skinwise.ps1 up      # start web, api and db (http://127.0.0.1:5173)
  .\scripts\skinwise.ps1 test    # lint, types and every unit and integration test, in Docker
  .\scripts\skinwise.ps1 e2e     # the browser journeys on a throw-away stack
  .\scripts\skinwise.ps1 types   # rewrite frontend/src/api/schema.d.ts from the API
  .\scripts\skinwise.ps1 seed    # reload the catalogue (sample data unless PRODUCT_SOURCE=skinnora)
  .\scripts\skinwise.ps1 down    # stop the stack (data is kept)
#>
param(
  [Parameter(Mandatory = $true)]
  [ValidateSet("up", "down", "logs", "test", "e2e", "types", "seed")]
  [string]$Target
)

$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)

if (-not (Test-Path ".env")) {
  throw "Copy .env.example to .env and set POSTGRES_PASSWORD (letters and digits only) first."
}

function Invoke-Step([string]$Command) {
  Write-Host "> $Command"
  & cmd /c $Command
  if ($LASTEXITCODE -ne 0) { throw "Failed ($LASTEXITCODE): $Command" }
}

$test = "docker compose -p skinwise-test --profile test"
$openapi = "python -c ""import json; from app.main import create_app; print(json.dumps(create_app().openapi()))"""

switch ($Target) {
  "up" { Invoke-Step "docker compose up --build --detach --wait" }
  "down" { Invoke-Step "docker compose down" }
  "logs" { Invoke-Step "docker compose logs --follow" }
  "seed" { Invoke-Step "docker compose exec api python -m app.seed" }
  "test" {
    $env:POSTGRES_DB = "skinwise_test"
    try {
      Invoke-Step "$test build api-test web-test"
      Invoke-Step "$test run --rm api-test"
      Invoke-Step "$test run --rm --no-deps web-test"
      Invoke-Step "$test run --rm --no-deps -T api-test $openapi | $test run --rm --no-deps -T web-test npm run --silent check:types"
    }
    finally {
      & cmd /c "$test down --volumes" | Out-Null
      Remove-Item Env:POSTGRES_DB
    }
  }
  "types" {
    $env:POSTGRES_DB = "skinwise_test"
    try {
      Invoke-Step "$test build api-test web-test"
      $src = (Resolve-Path "frontend/src").Path
      Invoke-Step "$test run --rm --no-deps -T api-test $openapi | $test run --rm --no-deps -T -v ""${src}:/app/src"" web-test npm run --silent gen:types"
    }
    finally { Remove-Item Env:POSTGRES_DB }
  }
  "e2e" {
    # Shell values beat .env, so the run fails if compose.e2e.yaml stops forcing the fakes.
    $env:LLM_PROVIDER = "claude"; $env:PRODUCT_SOURCE = "skinnora"; $env:ANTHROPIC_API_KEY = "not-a-real-key"
    $e2e = "docker compose -p skinwise-e2e -f compose.yaml -f compose.e2e.yaml --profile e2e"
    try {
      Invoke-Step "$e2e up --build --detach --wait web"
      Invoke-Step "$e2e run --rm --build e2e"
    }
    finally {
      & cmd /c "$e2e down --volumes" | Out-Null
      Remove-Item Env:LLM_PROVIDER, Env:PRODUCT_SOURCE, Env:ANTHROPIC_API_KEY
    }
  }
}
