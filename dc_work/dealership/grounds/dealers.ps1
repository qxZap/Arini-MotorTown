Set-Location D:\MTLiveMap
foreach($c in 'dealership_bays_EU.json|EU|studio,lounge,showroom','dealership_bays.json|US|showroom,lounge'){ $f,$i,$s=$c.Split('|')
$p=Start-Process 'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe' -ArgumentList '-b','-t','5','-P','dc_work\dealership\dealership.py','--',"dc_work\dealership\$f",'--shots',$s -NoNewWindow -PassThru -RedirectStandardOutput "dc_work\dealership\grounds\gen_$i.log" -RedirectStandardError "dc_work\dealership\grounds\gen_$i.err"
$p.PriorityClass='BelowNormal'; $p.WaitForExit(); "$i exit $($p.ExitCode)"}
