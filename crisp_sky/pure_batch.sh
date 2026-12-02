#!/bin/bash
# Pure-style look batch (10 Nov 2026): Natural vs three Assetto-Pure-like variants, then Natural redeployed.
cd /d/MTLiveMap || exit 1
V=crisp_sky/variant.sh
bash $V pure0_natural
bash $V pure1_pure --set sky.AerialPespectiveViewDistanceScale=1.6 --set sky.MieScatteringScale=0.006 --set pp.FilmShoulder=0.32 --set pp.LocalExposureHighlightContrastScale=0.75 --set weather.Sunny.ColorSaturation=0.95
bash $V pure2_clear --set sky.AerialPespectiveViewDistanceScale=1.25 --set pp.FilmShoulder=0.3 --set pp.LocalExposureHighlightContrastScale=0.7 --set pp.LocalExposureShadowContrastScale=0.8 --set weather.Sunny.ColorContrast=1.03
bash $V pure3_haze --set sky.AerialPespectiveViewDistanceScale=2.2 --set sky.MieScatteringScale=0.008 --set sky.MieAnisotropy=0.85 --set pp.FilmShoulder=0.32 --set pp.WhiteTemp=6100 --set pp.LocalExposureHighlightContrastScale=0.75 --set weather.Sunny.ColorSaturation=0.92
python crisp_sky/build.py | tail -1
