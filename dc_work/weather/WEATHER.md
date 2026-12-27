# Storm Weather: fog, wind, storms (26 Dec 2026)

Own DLL `mt_plugin_StormWeather.dll` + `plugins\storm_weather.ini` (re-read one second after saving). Source: `mt_loader/plugins/storm_weather.cpp`,
`storm_model.hpp` (the weather as pure functions, self-tested), `storm_fog_data.inc` (snow zone grid + cloud cap, from `make_fog_data.py`),
`include/bt_weather.h` (how other plugins ask for it). Build: `mt_loader/build_weather3.bat` -> `out_weather3/`.

## Fog: what was chosen and why
- **Inside: the second layer of the level's ExponentialHeightFog**, driven by where the camera is. The game (UMTEnv) rewrites the FIRST layer's
  density and start distance every frame from the weather config, so driving that one means fighting it; it never touches the second.
  Density by altitude inside the snow zone, soft at the zone's border (300 m grid), back to the level's own values outside.
- **Outside: a cloud cap of soft LocalFogVolumes** over the high ground. The map's 31 volumes are hidden while it runs. They look like bulbs because
  each is one isolated sphere with a visible edge; the cap's spheres overlap, are nearly transparent each and sit on the terrain.
- Rejected: the game's volumetric cloud layer (global, cannot be kept over one mountain), fog cards (popping, sorting), post process (no outside view).
- Limits: 32 local fog volumes per screen tile in UE 5.5 (cap 24 + 9 for banks/storm); fog altitude follows the CAMERA, not each pixel.

## Weather
- Everything comes from (UTC seconds, seed, place): no networking. UTC instead of the server's world time, because that restarts at 0 each session.
- `BT_WeatherAt(x, y, z, BtWeather*)`: wind vector (cm/s), mean, gust, from, turbulence, storm, fog, jam, compassErr.
- Read by (each only when this DLL is present, no dependency): `heli.hpp` (wind force, wind mark on both panels, compass error),
  `sub_dash.hpp` (radar clutter), `boats.cpp` sail() (leeway 2 % of the wind).
- Storm: the game's own Rain (weather index 2) through ClientSetWeatherIndex on this machine only; server calls that arrive meanwhile are kept and
  applied on leaving. What a storm looks and sounds like: next section.
- Instruments: the MinimapWidget / WorldMapWidget instances are pushed off the screen by their render translation, then put back where

## The thunderstorm (27 Dec 2026, `storm_sky.hpp` + `StormWeather_P.pak`; seen only in off-screen renders so far)
- Cloud, shelf, rain curtain, inner glow and bolt: ONE ray march in a box, `ue/storm_cloud.hlsl` in M_StormCloud (translucent, unlit, back faces only,
  so it works from inside). Shape = a rough distance field + the engine's VT_PerlinWorley_Balanced (vanilla pak). `Quality` = steps, fewer per pixel above 1440p.
- The air in front of it is thinned (height fog x 0.7, aerial light x 0.35): at full strength a base 8 km off is as pale as the horizon.
- Rain near you: `ue/storm_rain.hlsl`, streaks along wind + own speed, splashes; off under a roof (a trace 4 times a second).
- Dark: MTSunSky's own intensity fields scaled, the sky factor raised in step, an own post process volume. All put back when the shade is gone.
  In the game's rain the sun is 100 lux, so the *_Rain values follow the dry ones; rain fog 0.2 (50 m) -> RainFog.
- Lightning: 2-5 strokes in one channel, written every drawn frame; 55 % reach the sea; a point light there; thunder after distance / 343 m/s.
- GPU at 1440p on the RTX 4080 SUPER, ProfileGPU: 0.9 ms far, 0.9 at the edge, 0.6 inside with rain.
- Chain: `ue/run_ue.sh py ue/build_assets.py` (SkyLab scratch project) -> `run_ue.sh shoot` (renders, `job_storm.json`) -> `ue/pack.sh`.

## Round three (27 Dec, after the user flew it; nothing of it seen in the game yet)
- **Maps:** the game makes a new WorldMapWidget each time a map opens; ours was found by a scan up to 3 s later, so the real map showed, and the way in flickered on purpose.
  Now one switch with hysteresis (jam 0.3 on, 0.15 off), the class defaults and menu templates are pushed off screen too (new maps are born there; `mapsBack()` must always
  put them back, they outlive a world), and `MotorTownInGameHUD.WorldMapWidget` is read every drawn frame. NO SIGNAL is painted over the whole screen only while that widget IsVisible.
- **Fully dark:** two causes. Inside the cloud nothing was lit (the user was at 998 m), and the storm's dimming stacked on the night. Now a floor (`DarkFloor`) and `dayNow()`.
- **Storms:** 45 min slots, 45 % have 1-3; none anywhere 68 % of the time (self-test, a week).
- **Seen from afar:** material parameter Far (seen 0..1, fog per m round the camera, floor). Folds fade from 0.8 to 3.3 km.
- **Air:** BtWeather.upset (deg/s) and real up/down currents in wind[2]; BtWeather grew, the export accepts the old size.
- **Sea:** BT_Storms export -> boats.cpp stormSea() moves the water material's free wave zones under the storms ([WaveZones] StormWaves=4 m). No water cook.

## Testing
`run_weather.py <label> <script>`: takes GAME_LOCK, the throwaway "loadtest" character, camera spots, screenshots to `shots/<label>/`.
The player's body stays where it spawned, on land, with movement off while the camera tours (ground streams with the view; under water a player passes out).

## Found in the game (26 Dec, sessions s1-s4)
- **A spawned LocalFogVolume is registered before FinishSpawning**, so raw writes of its fields are not drawn until something marks its render state
  dirty. It looked like huge opaque white domes (class defaults: radial 1, height 1). Fix: write the fields raw, then push one through its setter
  with a DIFFERENT value than the raw one (the setters return early when equal). K2_SetActorLocation does not refresh the parameters.
- LocalFogVolume transmittance: optical depth straight through the middle is 2 x RadialFogExtinction x R(metres). Above ~1 a ball shows a rim.
- Local fog volumes are drawn OVER the height fog: inside thick fog they show through as discs, so the cap fades out where our fog is thick.
- The game's map widgets paint roads in native code: RenderOpacity does nothing to them; hidden (Visibility) they stop hearing the key that closes
  the map. SetRenderTranslation off the screen works for both and the M key still closes the map.
- Weather index 2 (rain) brings its own fog 0.2 (40-50 m of sight), so our storm density is small.
- Cost of round one: tick 40 us at 20 Hz. HUD drawing only while the instruments fail (the wind dial was removed on 27 Dec).

`python run_weather.py s7 s7.txt` = the storm session (~6 min in game). It puts the installed StormWeather files aside and back; `run_weather.py restore` after a cut-off one.
