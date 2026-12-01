$OutputEncoding = [System.Text.Encoding]::UTF8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
& "$PSScriptRoot\venv\Scripts\python.exe" "$PSScriptRoot\main.py" $args
