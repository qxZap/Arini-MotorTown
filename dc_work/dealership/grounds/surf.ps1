$env:PYTHONIOENCODING='utf-8'; Set-Location D:\MTLiveMap\dc_work\metropolis
$p=Start-Process D:\MTLiveMap\.venv315\Scripts\python.exe -ArgumentList '-u','surface.py' -NoNewWindow -PassThru -RedirectStandardOutput ..\dealership\grounds\surf.log -RedirectStandardError ..\dealership\grounds\surf.err
$p.PriorityClass='BelowNormal'; $p.WaitForExit(); "exit $($p.ExitCode)"
