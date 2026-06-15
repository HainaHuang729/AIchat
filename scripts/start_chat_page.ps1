$ErrorActionPreference = "Stop"

$Python = "C:\Users\Amadeus\miniconda3\envs\voice-vits\python.exe"
$Script = Join-Path $PSScriptRoot "start_chat_page.py"

& $Python $Script
