# Capitalist Economy (DLL)

Cargo pay as code instead of table copies. A `version.dll` placed next to
`MotorTown-Win64-Shipping.exe` recomputes every cargo's pay live, from the
cargo's real weight, its size and the straight-line distance between pickup
and drop-off. No pak, so no table collision with any other mod, and no UE4SS.

Build: `build.bat` (MSVC 2022). Install: copy `out\version.dll` into
`MotorTown\Binaries\Win64\`. Remove: delete it. Proton/Linux: launch option
`WINEDLLOVERRIDES="version=n,b" %command%`. Must run on the dedicated server
too: the server pays, a client-only copy only changes the number shown.

## Where pay lives (from the mappings)

Every physical cargo is an `MTCargo` actor carrying everything the formula needs:

| field | use |
|---|---|
| `Net_CargoKey` | the Cargos row |
| `Net_Weight` | real kg (row `WeightRange`, else physics mass) |
| `Net_SenderAbsoluteLocation`, `Net_DestinationLocation` | straight line |
| `Net_Damage` | damage so far |
| `Net_Payment`, `Net_SingleCargoPayment` | `MTShadowedInt64 {BaseValue, ShadowedValue}` |

The job struct `MTNetDelivery` has no pay field, only the road metrics
(`PathDistance`, `PathGradeWeightedDistance`). So the DLL owns `Net_Payment`
on the cargo rather than the distance on the job.

## Why vanilla needs it

Vanilla per-km pay barely follows weight: across 72 cargos it fits
`435 x tonnes^0.18`. A 1 kg pizza earns 120/km and a 16.5 t container 500/km,
so the same truck earns 6x more with 24 pallets than with one container.
Oversize loads sit 3-4x above the curve, and `Log_Oak_24ft` is 5x (3000 where
its siblings have 300 -- likely a typo).

## The formula (proposal)

Goal: prices stay close to vanilla. Vanilla's own per-km rate stays the anchor;
the formula only nudges it toward what weight, size and fragility say it
should be, inside a narrow band. Paying straight-line km (shorter than road)
then lands most jobs slightly BELOW vanilla, which is intended.

```
chargeable_t = max(weight_t, volume_m3 * 0.25)        # freight "dimensional weight", 250 kg/m3
fair_km      = 435 * chargeable_t ^ 0.6               # 435 = vanilla's own curve at 1 t
fair_km     *= (1 + Fragile) * (oversize ? 1.5 : 1)   # Fragile from the row; oversize = CargoFlags & 64
per_km       = clamp(sqrt(vanilla_km * fair_km), 0.85 * vanilla_km, 1.3 * vanilla_km)
pay          = BasePayment + per_km * straight_km
```

The band (0.85x .. 1.3x of vanilla's rate) and the exponent are the tuning
knobs; they get set from the probe log, once the real road/straight-line
ratio is known.

| cargo | vanilla /km | new /km (before the shorter distance) |
|---|---|---|
| Pizza 1 kg | 120 | ~102 (band floor) |
| Pallet 170 kg | 200 | ~175 |
| PowerBox 5 kg, 3.1 m3 | 160 | ~208 (volume counts) |
| Container 20ft 16.5 t | 500 | ~650 (band cap) |
| Log 30ft 30 t (oversize) | 2600 | ~3380 (band cap) |

## Measured (0.7.20+T1, 28 Oct 2026)

- Layout detection works: UStruct super+0x40, ChildProperties+0x50, FField name+0x20,
  next+0x18, Offset_Internal+0x44. The class's fields link ~2 s after the class exists.
- `MTShadowedInt64`: BaseValue + ShadowedValue = a per-session constant (521312 in one run).
  Write ShadowedValue = (old base + old shadow) - new base.
- `Net_Payment` is per piece and IS the payout, multipliers included. 2x write test: orange
  pallets 2 x 992 = 1984 paid, fuel 5 x 1052 = 5260 paid. The game never rewrote a value.
- Straight line / road km: 0.64 (orange pallet), 0.63 (fuel).
- `Net_Weight` is 0 for cargo without a row `WeightRange` (pallets); weight for those has to
  come from the cargo's physics mass or a table.

## Stages

1. **Probe (shipped now, read-only).** Finds the object table and name pool by
   shape, MTCargo's fields by name, and logs every live cargo to
   `Binaries\Win64\capitalist_economy.log`. Answers: does the layout detection
   hold, what is the `ShadowedValue` rule, is `Net_Payment` per piece or total,
   and how straight-line km compares with the km the job board shows.
2. **Write.** Apply the formula to each new cargo's `Net_Payment` /
   `Net_SingleCargoPayment`. Then test whether delivery pays the written value
   or recomputes it.
3. **Server.** Same DLL next to the dedicated server exe; two-client test.
