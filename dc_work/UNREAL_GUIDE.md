# Editing DC vehicles in Unreal (MTMapAddon)

Everything a DC vehicle is built from lives in the **MTMapAddon** editor under `Content/DC/Vehicles/<Car>/`.
The build reads three things you can change there: **sockets** (where things sit), **material slots** (what a
face is: paint, glass, headlight, ...) and **collision**. After an edit, save **only that asset** (right-click the
asset > Save, or Ctrl+S inside its editor). Never use *File > Save All* while the stuck
`GenSlick_02_L` wheel is open. Then tell me "rebuild" (and the car's name).

---

## 1. Open a vehicle body
1. Content Browser > `Content/DC/Vehicles/<Car>/` (e.g. `ZenkiTourer`).
2. Double-click `SM_<Car>_Body`. The **Static Mesh Editor** opens.
3. Doors, tailgates and beds are separate meshes next to it (`SM_<Car>_Tailgate`, `SM_<Car>_Bed`, ...);
   parts are in `Parts/`.

## 2. Sockets: move things without touching the mesh
A socket is a named point (location, rotation, scale) on the mesh. The build reads them every round, and **your
position always wins**: if a socket exists, the build never moves it, it only adds the ones that are missing.

**Where:** Static Mesh Editor > *Window* > **Socket Manager** (usually docked on the right).
- Click a socket in the list to select it; move/rotate/scale it with the gizmo (W / E / R) in the viewport, or type
  numbers in *Details* > *Relative Location / Rotation / Scale*.
- *Create Socket* (+) adds one; double-click a name to rename it. Names must match exactly (case too).

**The sockets and what they do**

| Socket | What it sets |
|---|---|
| `DC_Driver_Bum` | the driver's backside on the seat (the seat sits here) |
| `DC_Driver_Knee`, `DC_Driver_Knee_2` | knees (the 2nd is optional, makes scale easier to judge) |
| `DC_Driver_Foot` | foot on the pedals |
| `DC_Driver_Neck` | base of the neck. Bum to neck = back tilt, bum to knee = thigh tilt |
| `DC_Driver_POV` | the first-person camera |
| `DC_Passenger_1_Bum` (`_2_`, ...) | each passenger seat. The bum alone is enough; missing joints copy the driver's |
| `DC_Dashboard` | where the dashboard sits |
| `DC_Wheel_1` `_2` `_3` `_4` ... | wheel hubs: 1 front-left, 2 front-right, 3 rear-left, 4 rear-right, 5+ extra axles |
| `DC_ControlPanel` (`_2`, ...) | trucks/trailers: where the control panel you walk up to sits (rollback: `_2` is the right-hand one). Read back already |
| `DC_InteriorLight` | the dome light |
| `DC_RearViewMirror` | the room mirror |
| `DC_HeadLight_Tail_1` / `_2` | headlight beams, left / right (`_1` = left) |
| `DC_HighBeamLight_Tail_N` | high beams |
| `DC_LeftIndicatorLight_Tail_N`, `DC_RightIndicatorLight_Tail_N` | indicators (front `_1`, rear `_2`) |
| `DC_BrakeLight_Tail_N`, `DC_ReverseLight_Tail_N` | brake and reverse lights |
| `DC_SpotLight_Tail_N` | extra spot lights |
| `SteeringWheel`, `Exhaust_Left/Right`, `TrailerHitch`, `Handle_L/R`, `Hook`, `TaxiRoofSign`, `Winch0`, `DoorHinge_*` | the game's own sockets |

On lamp sockets, the **scale** will set the size of the light and the **rotation** its aim (X axis = forward);
set them already, the build starts reading them next.

Read back today: seat, camera, passenger seat, lamp positions and wheel hubs. The other joints (knees, feet,
neck, dashboard, interior light, mirror), lamp size and aim are seeded and get used as that work lands.

## 3. Material slots: what a face is
Every face belongs to a **material slot**, and the slot's NAME decides what it does in game:

| Slot | In game |
|---|---|
| `Body_0`, `Body_1` | paint channel 1 / 2 |
| `Trim` | the pack texture (unpainted details) |
| `Windows` | **glass** (see-through, takes the window tint) |
| `HeadLight` | headlight (lit with lights on) |
| `HeadLight_HighBeam` | lit on high beam only |
| `LeftSignalLight`, `RightSignalLight` | indicators |
| `LeftTailLight`, `RightTailLight` | tail lamps that ALSO flash as indicators (US style) |
| `TailLight` | tail lamp, no flashing |
| `BrakeLight` | brake only |
| `ReverseLight` | reverse |
| `SideMarkerLight` | side / roof markers |
| `EmergencyRed`, `EmergencyBlue` | flashing light bar |
| `Seat_01`, `Seat_02`, `Dashboard_01`, `SoftTop`, `RollCage_01`, `WindowTrim_01` | their own colour channels |

**To make faces glass / a headlight / anything else:**
1. Open the body in the Static Mesh Editor, or select it in a level and switch to **Modeling Mode** (Shift+5).
2. Use **TriSel** (Modeling Mode > *Attributes* or *Select* category, depending on layout) to select the faces:
   click, Shift+click to add, or paint-select.
3. In the tool panel choose **Set Material** and pick the material of the slot you want (each slot has its own
   material, e.g. the headlight slot uses `M_HeadLight`, glass uses `M_Glass_Base`).
4. Accept, then save the asset.

**Important:** a round re-imports bodies from my build files, which would undo face edits. When you have
hand-edited a car's faces, add its name to `dc_work/editor_locked.json`, e.g. `["ZenkiTourer"]`. The import then
leaves that car alone and the build ships your version. Sockets survive either way.

## 4. Pivots: where a part turns
- **Doors, tailgates, ramps, beds:** they turn about their `DoorHinge_<Name>` socket on the door mesh. Move or rotate
  that socket to move the hinge; don't move the mesh.
- **Lamps:** their position is the lamp socket (section 2).
- **A whole mesh's pivot:** Modeling Mode > *Xform* > **Pivot** (Edit Pivot). Don't move a body's pivot: it is the
  vehicle's origin, and everything else is measured from it.

## 5. Collision
Static Mesh Editor > *Show* > **Simple Collision** shows the hulls (green). Bodies carry our `UCX_` hulls; open
boxes (box van, camper, trailers) are floor, wall and roof slabs so you can walk in. If a hull blocks a door or
sticks out, tell me the car and where; collision is rebuilt by the build, so edits there would be overwritten.

## 6. Telling me what to rebuild
"rebuild ZenkiTourer" is enough. If you also changed faces, make sure the car is in `editor_locked.json` first.
