Set-Location D:\MTLiveMap
foreach($c in 'dealership_bays_eu.json|EU|studio,lounge,showroom','dealership_bays.json|US|showroom,lounge'){ $f,$i,$s=$c.Split('|')
$p=Start-Process 'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe' -ArgumentList '-b','-t','2','-P','dc_work\dealership_stage28\dealership.py','--',"dc_work\dealership_stage28\$f",'--shots',$s -NoNewWindow -PassThru -RedirectStandardOutput "dc_work\dealership\grounds\gens_$i.log" -RedirectStandardError "dc_work\dealership\grounds\gens_$i.err"
$p.PriorityClass='Idle'; $p.WaitForExit(); "$i exit $($p.ExitCode)"}
