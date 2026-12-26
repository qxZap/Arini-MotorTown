# Storm Weather: fog, wind, storms (26 Dec 2026)

Own DLL `mt_plugin_StormWeather.dll` + `plugins\storm_weather.ini` (re-read one second after saving). Source: `mt_loader/plugins/storm_weather.cpp`,
`storm_model.hpp` (the weather as pure functions, self-tested), `storm_fog_data.inc` (snow zone grid + cloud cap, from `make_fog_data.py`),
`include/bt_weather.h` (how other plugins ask for it). Build: `mt_loader/build_weather.bat` -> `out_weather/`.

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
  applied on leaving. No thunder asset exists in the game: FireworkBurst_01 at pitch 0.42.
- Instruments: the MinimapWidget / WorldMapWidget instances are pushed off the screen by their render translation, then put back where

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
- The gloom and the flashes use PlayerCameraManager.SetManualCameraFade: it covers the scene, not the HUD.
- Cost: tick 40 us at 20 Hz + dial 43 us per frame = about 0.055 ms per frame at 70 fps, no difference in the fps counter.
