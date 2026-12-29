Set-Location D:\MTLiveMap\dc_work\metropolis
$p=Start-Process 'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe' -ArgumentList '-b','-t','2','--python','blender_proto.py','--','--export-surface' -NoNewWindow -PassThru -RedirectStandardOutput ..\dealership\grounds\surfexp.log -RedirectStandardError ..\dealership\grounds\surfexp.err
$null=$p.Handle; $p.PriorityClass='Idle'; $p.WaitForExit(); "exit $($p.ExitCode)"
