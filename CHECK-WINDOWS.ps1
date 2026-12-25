$ErrorActionPreference='Continue'
Write-Host 'Checking SKYDIVE AI + JARVIS prerequisites' -ForegroundColor Cyan
foreach($cmd in @('python','node','npm')) { $c=Get-Command $cmd -ErrorAction SilentlyContinue; if($c){Write-Host "$cmd : $($c.Source)" -ForegroundColor Green} else {Write-Host "$cmd : MISSING" -ForegroundColor Red} }
try { Invoke-RestMethod http://127.0.0.1:8000/health | ConvertTo-Json } catch { Write-Host 'Backend is not running at http://127.0.0.1:8000' -ForegroundColor Yellow }
try { $r=Invoke-WebRequest http://127.0.0.1:3000 -UseBasicParsing; Write-Host "Frontend HTTP: $($r.StatusCode)" -ForegroundColor Green } catch { Write-Host 'Frontend is not running at http://127.0.0.1:3000' -ForegroundColor Yellow }
