# First two-player test, 28 Dec 2026: what the two SyncTest logs show

P259 = host, P260 = guest. t = seconds of the shared server clock. Host log clock: 19:37:34 = t 616, 19:46:34 = t 1154, 20:02:04 = t 2074, 20:07:18 = t 2385, 20:18:40 = t 3066.
Nobody pressed F2/F3, so everything is matched by time and place. The guest sent only SyncTest logs: what his other plugins did is not known.
Made with `dc_work/tests/sync_compare.py` (a pairing fault fixed on 28 Dec: attachments of one boat share an identity and were compared crosswise, "36 m apart"). Full list: `host/SyncTest/sync_report.html`.

## Connection
- Messages over bt_net (reliable), both ways: 25 of 25 every run, long ones 5 of 5, 61-87 ms there and back. USE THIS.
- Host to guest by the unreliable call: 13-14 of 30 in the first two runs, 30 of 30 in the last two. Guest to host: 30 of 30.
- A replicated field written by a plugin (raw memory): 0 of 4 arrived, every run. NEVER use this. Fields the game sets itself do arrive.

## Per reported item
**1. Net and crane** (guest saw nothing) -- PROVEN.
- The levers BTNET0_* did exist on both PCs, and door control works through the game: at t 749 the GUEST's "Full deploy" set E, L and A on both PCs (state 2, sequence 1).
- Our plugin read Net_DoorProgress, which the game does not move for these levers, so an accepted press did nothing. The guest's panel then showed OUR text "the host refused it -- you need permission". The game had refused nothing.
- The host's own presses (t 778) wrote the field raw, so they never reached the guest. The same goes for the catch and the net depth (Net_LightColor: host A 16-20 / B 100, guest 1 / 1).

**2. Anchor** (guest saw nothing) -- PROVEN, the same fault.
- t 2056: the guest's "Drop anchor" arrived (BTANC_A state 2 on both PCs) and was ignored. t 2074: the host's press never left his PC.

**3. Swallow** (guest saw no creature eat) -- PROVEN that the host's creature never reached the guest.
- `SM_SW_Leviathan_Front` is in the host's log at t 2373 and 2453 and never in the guest's. A replicated actor spawned by the plugin does not arrive; why is not known.
- With others near, the old code also made the creature swim off without the host, so he came out beside nothing.

**4. Submarine** (glass outside the sub, as if two) -- SUSPECTED.
- There is no second sub and no doubled part in either log; both PCs agree on its place within 1-40 cm. The nearest other sub (dealer display) was 26 m off.
- The underwater picture effect paints the sub's glass a second time, at a pose the plugin feeds. On the PC that does not simulate the sub, that pose is a frame off.

**5. "Waiting for the other player's permission."** (host, 19:46:52-54) -- PROVEN: the game's ServerAttachWinch (exe+59338c1 -> 5ce62a0). The host was hooking the speedboat's winch to the trawler the guest drove. At 19:46:59 it was hooked. Not a crane or anchor message.

**6. Ramp and stairs, boat pulls boat, car pulls car**: reported good, and it was. The list below shows the Catamaran's two stern ramp pieces far off their place on the guest's PC from t 2895: that is a fault of the recorder, not of the ramp. A piece on a joint has its place in world coordinates while it moves, which SyncTest skipped, so the host's log kept its first value. The guest's few values are places on the hull, and every one lies on the ramp's own hinges within 0-26 cm, at the angle the game reports. Fixed in SyncTest 4.

**Who may use a boat's levers** (the game's own check, read from the exe, unchanged): the owner; others by the owner's setting "who may drive" -- everyone, party only, owner only; company vehicles have their own company check; and within 30 m of the boat's centre.

## All differences, by item

### Net and crane: 22 differences
- 1x, from t 779 s: our object StaticMeshActor:SM_BT_WireRope stands up to 13.2 m apart
- 2x, from t 744 s: our object BP_BT_NetCrane_C:SM_BT_NetCraneBase (a762/MTVehicleAttachmentPartComponent): MTLightControl.Net_LightColor.A is 20 at P259, 1 at P260, never equal again
- 6x, from t 684 s: our object BP_BT_NetCrane_C:SM_BT_NetCraneBase: MTLightControl.Net_LightColor.A is 16 at P259, 1 at P260, never equal again
- 1x, from t 779 s: our object BP_BT_NetCrane_C:SM_BT_NetCraneBase (a762/MTVehicleAttachmentPartComponent): S3.place is 0,0,-200,-44,-180,180 at P259, 0,0,-200,0,0,0 at P260, never equal again
- 1x, from t 779 s: our object BP_BT_NetCrane_C:SM_BT_NetCraneBase (a762/MTVehicleAttachmentPartComponent): S2.place is -0,0,220,-41,-180,180 at P259, 0,0,220,0,0,0 at P260, never equal again
- 1x, from t 779 s: our object BP_BT_NetCrane_C:SM_BT_NetCraneBase (a762/MTVehicleAttachmentPartComponent): S1.place is 0,-0,25,34,0,0 at P259, 0,0,25,0,0,0 at P260, never equal again
- 1x, from t 780 s: our object BP_BT_NetCrane_C:SM_BT_NetCraneBase (a762/MTVehicleAttachmentPartComponent): Bag.place is -363,85,483,-62,180,-180 at P259, 4,85,37,2,0,2 at P260, never equal again
- 1x, from t 780 s: our object BP_BT_NetCrane_C:SM_BT_NetCraneBase (a762/MTVehicleAttachmentPartComponent): Hook.place is -53,89,200,-62,180,-179 at P259, 2,88,111,2,0,2 at P260, never equal again
- 2x, from t 783 s: our object StaticMeshActor:SM_BT_WireRope is only at P259, not at P260
- 1x, from t 1224 s: our object BP_BT_NetCrane_C:SM_BT_NetBagStowed (a758/MTVehicleAttachmentPartComponent) is only at P259, not at P260
- 1x, from t 1232 s: our object BP_BT_NetCrane_C:SM_BT_NetCraneBase (a758/MTVehicleAttachmentPartComponent) is only at P260, not at P259
- 1x, from t 2001 s: our object BP_BT_NetCrane_C:SM_BT_NetCraneBase (a762/MTVehicleAttachmentPartComponent): Bag.place is 3,84,37,1,0,2 at P259, 0,90,56,0,0,0 at P260, equal 1.8 s later
- 1x, from t 2001 s: our object BP_BT_NetCrane_C:SM_BT_NetCraneBase (a762/MTVehicleAttachmentPartComponent): Hook.place is 1,88,111,1,0,2 at P259, 0,90,136,0,0,0 at P260, equal 1.8 s later
- 1x, from t 744 s: our object BP_BT_NetCrane_C:SM_BT_NetCraneBase (a762/MTVehicleAttachmentPartComponent): Bag.place is 2,95,37,1,0,-2 at P259, 0,90,56,0,0,0 at P260, equal 1.4 s later
- ... 1 more kinds, see sync_report.html

### Anchor: 1 differences
- 1x, from t 2076 s: our object StaticMeshActor:SM_BT_AnchorS is only at P259, not at P260

### Swallow: 0 differences

### Submarine: 17 differences
- 1x, from t 545 s: vehicle Sub_Explorer_Kd1_C: QX_Radar.place is turning at P259, -275,0,356,0,0,0 at P260, never equal again
- 2x, from t 3080 s: vehicle Sub_Explorer_Kd1_C: NetLC_EngineHotState.bIgnitionOn is 0 at P259, 1 at P260, never equal again
- 1x, from t 3147 s: vehicle Sub_Explorer_Kd1_C: SubProp.place is -595,-0,193,-33,-90,180 at P259, -595,0,192,44,-90,180 at P260, never equal again
- 1x, from t 3096 s: vehicle Sub_Explorer_Kd1_C: SubProp.place is turning at P259, -595,0,192,3,90,0 at P260, equal 12.2 s later
- 1x, from t 3072 s: vehicle Sub_Explorer_Kd1_C: SubProp.place is -595,-0,193,63,90,-0 at P259, turning at P260, equal 4.4 s later
- 1x, from t 3142 s: vehicle Sub_Explorer_Kd1_C: SubRudder.place is -515,-0,193,-0,-14,0 at P259, -515,0,192,-0,0,0 at P260, equal 3.8 s later
- 1x, from t 3069 s: vehicle Sub_Explorer_Kd1_C: SubProp.place is -595,0,192,53,-90,180 at P259, -595,0,192,6,90,-0 at P260, equal 3.0 s later
- 1x, from t 3234 s: vehicle Sub_Explorer_Kd1_C: QX_Radar.place is turning at P259, -275,0,357,0,-113,0 at P260, equal 3.0 s later
- 1x, from t 3067 s: vehicle Sub_Explorer_Kd1_C: QX_Radar.place is turning at P259, -275,-0,356,-0,-14,0 at P260, equal 3.0 s later
- 1x, from t 3109 s: vehicle Sub_Explorer_Kd1_C: SubPlanes.place is -505,0,192,-15,0,-0 at P259, -505,-0,192,0,-0,-0 at P260, equal 1.3 s later
- 1x, from t 3149 s: vehicle Sub_Explorer_Kd1_C: SubPlanes.place is -505,0,192,-0,-0,0 at P259, -505,-0,193,-14,0,-0 at P260, equal 1.3 s later
- 1x, from t 3176 s: vehicle Sub_Explorer_Kd1_C: SubPlanes.place is -505,0,192,-15,0,0 at P259, -505,-0,193,-0,0,-0 at P260, equal 1.3 s later
- 1x, from t 3130 s: vehicle Sub_Explorer_Kd1_C: SubPlanes.place is -505,0,192,-5,-0,0 at P259, -505,-0,193,8,-0,-0 at P260, equal 1.3 s later
- 1x, from t 3123 s: vehicle Sub_Explorer_Kd1_C: SubRudder.place is -515,-0,193,0,-13,-0 at P259, -515,-0,193,0,6,0 at P260, equal 1.2 s later
- ... 2 more kinds, see sync_report.html

### Winch and towing: 29 differences
- 1x, from t 564 s: vehicle Zino_C (v206): SM_QX_Tongue.place is -253,-18,25,61,56,85 at P259, -221,-35,23,47,-40,-79 at P260, never equal again
- 3x, from t 545 s: vehicle Zino_C (v206): SM_QX_Tongue~10.place is -259,-48,28,41,-33,-76 at P259, -221,-47,26,25,19,74 at P260, never equal again
- 6x, from t 545 s: vehicle Zino_C (v206): SM_QX_Tongue~2.place is -244,-23,25,61,56,85 at P259, -220,-35,23,71,-50,-66 at P260, never equal again
- 1x, from t 569 s: vehicle Zino_C (v206): SM_QX_Tongue~5.place is -253,-24,27,61,53,80 at P259, -219,-35,23,76,52,65 at P260, never equal again
- 1x, from t 545 s: vehicle Zino_C (v206): SM_QX_Tongue~9.place is -263,-53,29,42,-33,-74 at P259, -219,-47,23,29,-27,-85 at P260, never equal again
- 1x, from t 1217 s: vehicle Boat_Speedy_Kd01_C (v716): PropSpinR.place is -255,0,7,-41,90,-0 at P259, -255,-0,7,62,90,-0 at P260, never equal again
- 1x, from t 1165 s: vehicle Boat_Speedy_Kd01_C (v716): PropSpinR.place is -255,0,7,-20,-90,180 at P259, -255,-0,7,28,-90,180 at P260, equal 38.5 s later
- 1x, from t 545 s: vehicle Zino_C (v206): SM_QX_Tongue~5.place is -253,-24,27,61,53,80 at P259, -240,-42,31,52,31,59 at P260, equal 21.8 s later
- 1x, from t 545 s: vehicle Zino_C (v206): SM_QX_Tongue~10.place is -248,-39,25,40,-34,-80 at P259, -261,-52,25,39,-33,-80 at P260, equal 21.5 s later
- 1x, from t 545 s: vehicle Zino_C (v206): SM_QX_Tongue~11.place is -244,-46,26,85,0,0 at P259, -257,-47,24,46,-38,-79 at P260, equal 21.4 s later
- 1x, from t 1153 s: vehicle Boat_Speedy_Kd01_C (v716): NetLC_EngineHotState.bIgnitionOn is 0 at P259, 1 at P260, equal 12.3 s later
- 1x, from t 1158 s: vehicle Boat_Speedy_Kd01_C (v716): PropSpinR.place is -255,0,7,-79,90,-0 at P259, -255,-0,7,24,-90,-180 at P260, equal 3.3 s later
- 1x, from t 1211 s: vehicle Boat_Speedy_Kd01_C (v716): PropSpinR.place is -255,0,7,67,90,0 at P259, -255,0,7,42,-90,180 at P260, equal 3.1 s later
- 1x, from t 1204 s: vehicle Boat_Speedy_Kd01_C (v716): PropSpinR.place is -255,0,7,-16,-90,180 at P259, -255,0,7,75,90,0 at P260, equal 3.0 s later
- ... 7 more kinds, see sync_report.html

### Ship ramp, stairs, doors: 30 differences
- 5x, from t 2603 s: vehicle Plane_AirlineCgo_C: LoaderRamp2.Net_CurrentAngle is 180 at P259, 175 at P260, never equal again
- 1x, from t 2895 s: vehicle Ferry_Catamaran1_C: SternRamp.place is 2250,-0,0,0,0,-0 at P259, -5094,-0,3560,90,-0,-0 at P260, never equal again
- 1x, from t 2895 s: vehicle Ferry_Catamaran1_C: SternRampLower.place is 2250,-0,0,0,0,-0 at P259, -6652,0,-2880,-90,180,-180 at P260, never equal again
- 13x, from t 2543 s: vehicle Plane_AirlineCgo_C: LoaderRamp1.Net_CurrentAngle is 130 at P259, 128 at P260, equal 23.8 s later
- 1x, from t 2679 s: vehicle Plane_Airline_Kd_C: BellyRampF1.place is turning at P259, 670,76,200,0,-0,94 at P260, equal 3.6 s later
- 1x, from t 2909 s: vehicle Ferry_Catamaran1_C: Constraint_RampB.Net_TargetPosition is 5.033 at P259, 6.634 at P260, equal 1.7 s later
- 1x, from t 2902 s: vehicle Ferry_Catamaran1_C: Constraint_RampFoldB.Net_TargetPosition is -10.37 at P259, -7.289 at P260, equal 1.3 s later
- 1x, from t 2767 s: vehicle Plane_Airline_Kd_C: AirStair.place is turning at P259, -420,-190,296,-0,-0,-161 at P260, equal 1.3 s later
- 1x, from t 2767 s: vehicle Plane_Airline_Kd_C: AirStairLower.place is turning at P259, -0,94,177,0,-0,-177 at P260, equal 1.3 s later
- 1x, from t 2025 s: vehicle Boat_Trawler_Kd1_C (v762): StairLid.place is -984,-0,168,-90,180,180 at P259, -984,0,168,-87,0,-0 at P260, equal 1.3 s later
- 1x, from t 2774 s: vehicle Plane_Airline_Kd_C: StairRailLL.place is 45,-4,-30,-0,0,-0 at P259, turning at P260, equal 1.3 s later
- 1x, from t 2774 s: vehicle Plane_Airline_Kd_C: StairRailLR.place is -45,-4,-30,-0,0,-0 at P259, turning at P260, equal 1.3 s later
- 1x, from t 2774 s: vehicle Plane_Airline_Kd_C: StairRailUL.place is 45,32,9,-0,0,-0 at P259, turning at P260, equal 1.3 s later
- 1x, from t 2774 s: vehicle Plane_Airline_Kd_C: StairRailUR.place is -45,32,9,-0,0,-0 at P259, turning at P260, equal 1.3 s later

### Other boats: 29 differences
- 2x, from t 755 s: vehicle Boat_Trawler_Kd1_C (v762): PropSpinR.place is -1800,0,-180,17,90,0 at P259, -1800,0,-180,79,90,0 at P260, never equal again
- 1x, from t 1134 s: vehicle Boat_Trawler_Kd1_C: PropSpinR.place is -1800,-0,-180,-51,-90,-180 at P259, -1800,0,-180,0,90,0 at P260, never equal again
- 1x, from t 1371 s: vehicle Boat_Trawler_Kd1_C: PropSpinR.place is -1800,-0,-180,-39,-90,180 at P259, -1800,0,-180,-24,-90,180 at P260, never equal again
- 1x, from t 1127 s: vehicle Boat_Trawler_Kd1_C: NetLC_EngineHotState.bIgnitionOn is 1 at P259, 0 at P260, never equal again
- 1x, from t 726 s: vehicle Boat_Trawler_Kd1_C: PropSpinR.place is -1800,-0,-180,-51,-90,-180 at P259, -1800,-0,-180,-56,90,-0 at P260, never equal again
- 1x, from t 744 s: vehicle Boat_Trawler_Kd1_C (v762): NetLC_EngineHotState.bIgnitionOn is 0 at P259, 1 at P260, equal 27.1 s later
- 2x, from t 699 s: vehicle Boat_Trawler_Kd1_C: NetLC_EngineHotState.bIgnitionOn is 0 at P259, 1 at P260, equal 26.1 s later
- 1x, from t 1150 s: vehicle Boat_Trawler_Kd1_C: PropSpinR.place is -1800,0,-180,44,90,0 at P259, -1800,-0,-180,-64,90,-0 at P260, equal 19.2 s later
- 1x, from t 1174 s: vehicle Boat_Trawler_Kd1_C: PropSpinR.place is turning at P259, -1800,-0,-180,27,90,-0 at P260, equal 14.3 s later
- 1x, from t 699 s: vehicle Boat_Trawler_Kd1_C: PropSpinR.place is -1800,0,-180,-70,-90,180 at P259, -1800,-0,-180,6,90,-0 at P260, equal 10.9 s later
- 1x, from t 2001 s: vehicle Boat_Trawler_Kd1_C (v762): QX_Radar.place is turning at P259, 828,-0,824,-0,-174,0 at P260, equal 5.2 s later
- 2x, from t 635 s: vehicle Boat_Trawler_Kd1_C floats 0.8 m higher or lower over the sea
- 1x, from t 1194 s: vehicle Boat_Trawler_Kd1_C: TrawlerRudder.place is -1920,-0,-66,-0,12,-0 at P259, -1920,-0,-66,0,25,0 at P260, equal 4.7 s later
- 1x, from t 747 s: vehicle Boat_Trawler_Kd1_C (v762): PropSpinR.place is turning at P259, -1800,-0,-180,-26,-90,180 at P260, equal 3.3 s later
- ... 11 more kinds, see sync_report.html

### Electrician, restaurants, Explorer objects: 10 differences
- 5x, from t 1647 s: our object IT_EL_Relay_C:SM_EL_Relay is turned 126 degrees apart
- 1x, from t 949 s: our object StaticMeshActor:SM_EX_Estate_Vault: SM_EX_Estate_Gate~2.place is 0,0,0,0,0,0 at P259, 0,0,235,0,0,0 at P260, never equal again
- 1x, from t 2237 s: our object IT_EX_ChutePack_C:SM_EX_ChutePack is turned 133 degrees apart
- 1x, from t 1529 s: our object IT_EL_Fuse_C:SM_EL_Fuse is turned 84 degrees apart
- 1x, from t 2327 s: player MTPlayerCharacter_C (P259): montage is AM_EX_ChuteHang at P259, - at P260, equal 20.2 s later
- 1x, from t 2328 s: player MTPlayerCharacter_C (P260): montage is - at P259, AM_EX_ChuteHang at P260, equal 15.6 s later

### Aircraft: 106 differences
- 1x, from t 1371 s: vehicle Helicopter_Mi8Kd_C (v787): HdgCard.place is 428,-12,207,-0,-0,26 at P259, 428,-12,207,0,0,0 at P260, never equal again
- 1x, from t 1371 s: vehicle Helicopter_Mi8Kd_C (v787): MainRotor.place is 30,0,495,0,172,-0 at P259, 30,0,495,-0,-63,-0 at P260, never equal again
- 1x, from t 1382 s: vehicle Helicopter_Mi8Kd_C (v787): TailRotor.place is -1125,-42,485,-15,0,-0 at P259, -1125,-42,485,-55,-180,180 at P260, never equal again
- 1x, from t 2617 s: vehicle Plane_Airline_Kd_C: HdgCard.place is 1013,-12,375,0,0,178 at P259, 1013,-12,375,0,0,102 at P260, never equal again
- 1x, from t 2785 s: vehicle Plane_Airline_Kd_C: NetLC_EngineHotState.bIgnitionOn is 1 at P259, 0 at P260, never equal again
- 1x, from t 2612 s: vehicle Plane_AirlineCgo_C: HdgCard.place is 1013,-12,375,-0,-0,-137 at P259, 1013,-12,375,0,0,89 at P260, never equal again
- 1x, from t 2824 s: vehicle Plane_Airline_Kd_C: CtlLever.place is 962,-0,358,17,-0,-0 at P259, 962,-0,358,-18,0,-0 at P260, never equal again
- 1x, from t 2830 s: vehicle Plane_Airline_Kd_C: Elevator_L.place is -1472,-340,484,-4,-0,0 at P259, -1472,-340,484,-18,0,-0 at P260, never equal again
- 1x, from t 2830 s: vehicle Plane_Airline_Kd_C: Elevator_R.place is -1472,340,484,-4,-0,0 at P259, -1472,340,484,-18,0,-0 at P260, never equal again
- 1x, from t 2617 s: vehicle Plane_Airline_Kd_C: NetLC_ColdState.SirenIndex is 7700 at P259, -1 at P260, equal 157.0 s later
- 2x, from t 2647 s: vehicle Plane_Airline_Kd_C: Prop_L1.place is 462,-520,263,0,0,0 at P259, 462,-520,263,-0,-0,-141 at P260, equal 127.8 s later
- 2x, from t 2647 s: vehicle Plane_Airline_Kd_C: Prop_R1.place is 462,520,263,0,0,0 at P259, 462,520,263,-0,-0,-141 at P260, equal 127.8 s later
- 1x, from t 2512 s: vehicle Plane_AirlineCgo_C: HdgCard.place is 1013,-12,375,-0,-0,-137 at P259, 1013,-12,375,0,0,0 at P260, equal 98.3 s later
- 1x, from t 2619 s: vehicle Plane_Airline_Kd_C: NetLC_EngineHotState.bIgnitionOn is 0 at P259, 1 at P260, equal 25.4 s later
- ... 67 more kinds, see sync_report.html

### Players: 79 differences
- 46x, from t 548 s: player MTPlayerCharacter_C (P260) is turned 180 degrees apart
- 6x, from t 1387 s: player MTPlayerCharacter_C (P259): capsule is 32x50 at P259, 39x86 at P260, never equal again
- 26x, from t 844 s: player MTPlayerCharacter_C (P259): capsule is 32x50 at P259, 39x86 at P260, equal 40.4 s later
- 1x, from t 1150 s: player MTPlayerCharacter_C (P259): Net_Seat is MTSeatComponent at P259, - at P260, equal 2.0 s later

### Cargo: 17 differences
- 1x, from t 2929 s: cargo TreasureTeapot stands up to 3.7 m apart
- 1x, from t 1071 s: cargo TreasureCaptainsLantern is turned 110 degrees apart
- 1x, from t 813 s: cargo TreasureBeerBottle: Net_SenderActor is MilitarySupplyBoxEmptySpawner_01_C at P259, - at P260, never equal again
- 1x, from t 816 s: cargo TreasureMarineChronometer: Net_SenderActor is MilitarySupplyBoxEmptySpawner_01_C at P259, - at P260, never equal again
- 1x, from t 816 s: cargo TreasureTeapot: Net_SenderActor is MilitarySupplyBoxEmptySpawner_01_C at P259, - at P260, never equal again
- 2x, from t 816 s: cargo TreasureCaptainsLantern: Net_SenderActor is MilitarySupplyBoxEmptySpawner_01_C at P259, - at P260, never equal again
- 2x, from t 633 s: cargo TreasureCaptainsLantern stands up to 2.7 m apart
- 2x, from t 633 s: cargo TreasureFishermanBoot stands up to 2.7 m apart
- 4x, from t 2544 s: cargo BoxPallete_03 is only at P260, not at P259
- 1x, from t 1198 s: cargo TreasureGlassJar: Net_bEnableSimulation is 1 at P259, 0 at P260, equal 4.6 s later
- 1x, from t 1537 s: cargo None is turned 19 degrees apart

### Traffic and everything else: 237 differences
- 4x, from t 644 s: vehicle Kira_Tanker_C stands up to 34.0 m apart
- 1x, from t 1469 s: vehicle Panther_C stands up to 16.3 m apart
- 2x, from t 1467 s: vehicle Liliput_C stands up to 10.7 m apart
- 2x, from t 1467 s: vehicle Micky_C stands up to 13.0 m apart
- 1x, from t 1451 s: vehicle Bora_C stands up to 9.5 m apart
- 2x, from t 1772 s: vehicle Atlas_4x2_Semi_C stands up to 13.8 m apart
- 3x, from t 1455 s: vehicle Panther_C (v113) is turned 161 degrees apart
- 2x, from t 1428 s: vehicle Cora_C (v745): MTVehicleAttachmentPartComponent.Net_PartSlot is 66 at P259, 255 at P260, never equal again
- 64x, from t 1428 s: vehicle Cora_C (v745): MTVehicleAttachmentPartComponent~10.Net_PartSlot is 228 at P259, 246 at P260, never equal again
- 2x, from t 545 s: vehicle EVan_C: NetLC_EngineHotState.bIgnitionOn is 0 at P259, 1 at P260, never equal again
- 1x, from t 624 s: our object BP_BT_RollNet_C:SM_BT_RollNetDrum: MTLightControl.Net_LightColor.A is 16 at P259, 1 at P260, never equal again
- 1x, from t 2980 s: vehicle Zydro_Police_C: NetLC_EngineHotState.bIgnitionOn is 0 at P259, 1 at P260, never equal again
- 1x, from t 2958 s: vehicle Ferry_Catamaran1_C: PropSpinL.place is -2800,-900,-195,-67,-90,180 at P259, -2800,-900,-195,-22,90,0 at P260, never equal again
- 1x, from t 2958 s: vehicle Ferry_Catamaran1_C: PropSpinR.place is -2800,900,-195,-67,-90,180 at P259, -2800,900,-195,-22,90,0 at P260, never equal again
- ... 109 more kinds, see sync_report.html

Decoration that each PC draws for itself (`_SW_`, wildlife, crowd ...) is left out of the automatic comparison; the swallow finding was read from the raw logs.
