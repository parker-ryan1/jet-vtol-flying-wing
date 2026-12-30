# Jet VTOL flying wing: build and wiring notes

A tail-sitter: it stands on four legs, takes off nose-up on one turbojet, tips over to fly on its wing, then lands on its tail.

**This is a design, not a proven aircraft.** The checks below are geometry and first-order maths. Nothing has been built, run hot or flown.

| | |
|---|---|
| Span / length | 2.27 m / about 1.16 m including legs |
| Engine | JetCat P250-PRO-S-V2 kerosene turbojet, 250 N, 121.9 mm dia x 323 mm, 2.16 kg. What to buy is in [PARTS.md](PARTS.md). |
| Weight | about 15.6 kg empty, 19.7 kg with full tanks |
| Fuel | two 2.5 L tanks beside the balance point |
| Thrust / weight | 1.29 full, 1.41 with 3 L, 1.55 landing with 1 L |
| Cruise (estimate) | about 14 min full, about 6 min with 3 L |
| Balance point | 397-401 mm forward of the tail face |

## Folders

- `print/`: STL files, laid flat, for a 256 mm printer. Print one of each.
- `metal/`: STEP files for the shop-made parts.
- `cad/`: **`jet_vtol_v3.sc` is the current design.** `jet_vtol.sc` is the version before the cooling redesign: do not build it, its body would overheat. Also the full STEP assembly; older versions are in a subfolder.
- `stl/`: every part in its flying position, used by the checks. `REF_` files are stand-ins for bought parts.
- `checks/`: the scripts behind the numbers here.

## Materials

| Part | Make it from |
|---|---|
| Printed cores | foaming PLA or PETG, 2 walls, 3 % infill. **They are only a core.** |
| Skin over the cores | 163 g/m2 glass cloth and epoxy; add carbon along the spar and around the engine bay. Use high-temperature epoxy near the bay. Keep the top hatch glass only, because carbon blocks GPS. |
| Tailpipe, gimbal nozzle, gimbal ring | 310 or 321 stainless |
| Gimbal carrier and its four legs | 310, 316 or 321 stainless, 1.2 mm wall, legs 10 x 2 mm, welded. No titanium needed. |
| Heat liner / blankets | 0.3 mm stainless / 6 mm ceramic fibre around the liner and the gimbal, 10 mm around the tailpipe, 3-4 mm lining the two nozzle-ear pockets. **Every blanket needs a bright stainless foil outer face**: the heat figures depend on it. |
| Front intake | stainless. Its 1.5 kg is what balances the plane, so do not swap it for aluminium. |
| Engine mount, spar frame, longerons, tanks, header tank, valve bracket | aluminium; tanks welded and pressure-tested |
| Legs (x4) | foam-core carbon plate, 8 mm |
| Spar | carbon tube, 25 mm outside, 22 mm inside, one per wing, cut to about 710 mm |

## Wiring to the onboard computer

| Device | Where | Connects to |
|---|---|---|
| Flight computer (Pixhawk 6C Mini) | top nose bay | battery B through a regulator |
| GPS + compass | under the top hatch | serial + I2C |
| Airspeed sensors (2, MS5525DSO) | top nose bay, one tube to each side's pitot | I2C, on two separate buses (both have the same address) |
| Side rangefinders (2, TFmini-S size) | left and right edges of the nose, looking straight out sideways | I2C, give each its own address; 5 V |
| Engine-bay temperature sensors (2) | left and right of the engine, behind the heat blanket | converter board in the top nose bay, through the main wire tunnels |
| Laser rangefinder (height for landing) | right of the nozzle, looks at the ground when standing | serial, through the right wire tunnel |
| Engine (its controller, pump, valves and igniter are inside it) | one cable from the front of the engine, through the bay under the nose | battery A for power; serial or CAN to the computer for throttle, speed, temperature and fuel used; **its safety-shutdown input to the safety receiver**. Follow JetCat's wiring chart. |
| Fuel flow sensor (optional, BIO-TECH FCH-m-POM-LC with a 3 mm nozzle) | valve bay, right half, held by the printed clamp | pulse input with a pull-up; about 6800 pulses per litre, calibrate it |
| Fuel shutoff valve servo | lower nose bay, on the valve bracket | **the safety radio receiver, not the computer** |
| Gimbal servos (2) | upper tail bays, 2 mm push-rods to the nozzle ears | 2 servo outputs |
| Elevon servos (2) | pockets under the wings | 2 servo outputs |
| Roll-fan motors (2, reversible) | outer wings | 2 outputs through reversible speed controllers |

Batteries: two 3S 3300 mAh packs beside the intake duct, 136 x 42 x 23 mm each. A runs only the engine (it draws up to 16 A while starting). B runs the computer, servos and all fans. The two cooling fans use about 2 A together.

## Cooling: do not skip this

Plain foaming PLA softens at about 60 C. Without forced air the printed body around the engine reaches roughly 120-210 C even with all the insulation, and it would have reached 320-470 C in the earlier version.

- **Air path:** two 40 x 40 x 28 mm fans in the top skin blow into a 5-6 mm gap between the blanket and the body. The air leaves around the nozzle. Eight 8 mm holes let some through the liner to cool the engine case, and a thin disk keeps it out of the engine's intake.
- **Both fans must run before the engine starts and for at least 10 minutes after it stops.** Heat left in the metal still ruins the body if they stop with the engine. Wire them to battery B through their own switch or timer, not only through the computer.
- **Lost fans:** one is enough to land on. If both stop, land and shut down at once, then blow air through by hand.
- Do not fly above 35 C air temperature, in rain, or with the fan openings or tail gap blocked. Put finger guards over the fans.
- Seal the 1 mm gap at the front of the blanket with ceramic rope. Air leaking forward there gets sucked into the engine.

## Fuel system

Tanks (left + right) -> a 50 um filter in each line -> tee -> header tank -> **shutoff valve** -> flow sensor (optional) -> engine.

- **Pickups:** each tank's tube runs to the tail end and lowest corner, so it stays in fuel both when flying level and when hovering nose-up. The earlier front outlets would have lost the fuel in a hover.
- **Vents:** screw a 6 mm vent tube into each tank from above (M6). It ends flush with the skin and also locks the tank in place. Never block the vents. Keep the filler caps sealed.
- **Shutoff valve:** Festo QH-QS-6 ball valve turned by a KST X12-508 servo through two 8 mm levers and a link. Measure the turning force of your valve; the servo should have at least twice that. Soak-test the valve in kerosene first, because its seal material is not confirmed, and check it does not suck air.
- **Filters:** they sit in 18.5 mm pockets at the nose joint, one per side. Fit them before joining the nose. They are out of reach afterwards, so filter fuel when filling too.
- **Header tank:** the outlet tube ends near the tail end, so trapped air stays above it in a hover.
- **If power fails:** a servo valve stays where it is. The engine's shutdown input is the second cut-off: JetCat says it stops the pump and closes the valves. Test both. Power the valve servo and safety receiver separately from the computer, and set the receiver to close the valve when the radio signal is lost.
- **Hoses:** 6 mm outside / 4 mm inside everywhere. Keep left and right the same length so the tanks drain evenly.
- **Fuel left:** the flow sensor counts fuel used, so reset it at each fill-up. It does not measure level. Calibrate it with kerosene against a measuring jug.

## Assembly order

1. Glue the middle (05-08) and nose (09-10) print groups and each wing. **Keep the tail as a left half (01+03) and a right half (02+04).** Skin them, then open the holes.
2. Fit the spar frame to the back of the middle section and bolt the longerons to it.
3. Wrap the tailpipe, then fit the blanket and liner. Foil faces outward.
4. Assemble tailpipe, nozzle, ring and carrier on the bench. The tailpipe hangs from four welded spokes. Bolt the four carrier legs to the back of the spar frame with M4 screws, then close the two tail halves around it and join them with a glass strip along the seam. You have to cut that strip to service the gimbal.
5. On the bench, slide the split mount ring onto the engine, clear of JetCat's own clamp position, and pinch it with two M3 bolts. Slide both in from the front. Fit one M5 screw from above and one from below through the 10 mm access holes. They must be short enough to stop before the engine case. Close the three liner slots in front of the mount with the blanket strips and fit the thin front disk. Fit both fuel filters, then join the nose with four M5 rods.
6. Feed each tank hose from the nose out through the side slot, push it onto the tank, then slide the tank in while pulling the hose forward. Screw in the vent tubes, then fit the wings.
7. Under the nose, screw in the valve bracket and the flow sensor clamp, connect the hoses and wires, then fit both covers.
8. Fit the cooling fans from outside, then weigh the plane and find the balance point: 397-415 mm from the tail face, both empty and fuelled. Do not fly outside that.

## Check results

- Overlaps: 130 neighbouring part pairs, none overlapping. The left wing, fan and legs are mirror copies and were not checked separately. The checker was tested against deliberate clashes.
- Gimbal: clear to +/-10 degrees on both axes together; first contact at about 12. Set servo stops at 10.
- Wing spar at 4 g: about 283 MPa, against roughly 600 MPa for a good carbon tube.
- Tanks slide in from the sides, and the engine with its mount slides in from the front, without hitting anything.
- 33 hose, wire, vent and side-sensor paths traced at full thickness, all clear.
- Fuel that cannot be reached: about 32 ml per tank level, 78 ml hovering.
- Suction the engine pump must overcome: about 10 kPa at full power, 12 kPa with a 3 mm flow sensor, 1 kPa in cruise (estimate). **JetCat only publishes 0-50 kPa of inlet pressure, with no figure for suction, so ask them before building.**
- After the valve closes, about 7 ml is left in the line: around half a second at full power, 3 seconds at idle.
- Heat (`checks/check_heat.py`): the printed body peaks at 37-42 C in flight or a 5 minute tied-down run on a 20 C day, 48 C on one fan and 57 C on a 35 C day. This is a simple layer-by-layer estimate and could be off by tens of degrees.
- Hover (`checks/sim_hover.py`): 100 random planes per case, each with wrong weights, a crooked thrust line, gusts and engine lag. All stayed up in winds up to 5 m/s, on take-off and landing at 3 m/s, with an engine 60 % slower than stated, with weak roll fans, and with thrust cut to 215 N. At 5 m/s it can drift about 4 m. At 8 m/s 3 % failed and it drifted up to 30 m, so **3 m/s is the sensible limit for first hovers.**

## Not solved or not verified

- **Hover control software.** `checks/sim_hover.py` shows one set of control rules that works in simulation. It is not flight code. It uses assumed wind forces, uses small-angle motion, and leaves out ground effect, hot-gas intake near the ground, vibration and the tip-over into forward flight.
- **Vertical running.** JetCat's data sheet allows starting in any position. Still ask them about long running nose-up.
- **Heat.** Estimated, not measured. The gimbal servo pockets have walls under 1 mm next to the cooling gap: build them up with epoxy and glass and watch the servo temperature.
- **Tailpipe match.** The engine shape comes from JetCat's drawing (59 mm outlet into the 70 mm pipe). Measure yours before cutting metal.
- **Assumed numbers.** Skin and infill weight, lift-to-drag of 8, fan thrust, and bought-part weights.
- **Seals, suction limit and some stock levels** are not confirmed. See PARTS.md.
- **Balance margin** is 5.4-6.1 % and the target is 5-12 %, so it is near the tail-heavy end. Weigh the finished plane and add nose weight if needed: about 0.1 kg at the very front moves it by 0.5 %.
- **Side rangefinders** see one narrow line each, up to 12 m at best and less in bright sun. They are not all-round obstacle avoidance.
- Bay temperature sensors only warn you; the shutoff does not act on them.
- The sliced pieces have flat glue faces with no alignment pins.
- Thin edges (under 1 mm) remain at the gimbal recess and around the roll-fan seats. Fill them with epoxy when skinning.

## Test order

1. Leak-test the tanks. With the plane level and then nose-up, pump fuel through at 820 ml/min and look for bubbles. Close the valve 20 times and check it stops the flow, including with the radio switched off. Then run the engine on a stand, away from the plane.
2. Run it in the airframe, tied down, fans on, for 30 seconds, then 1, 2 and 5 minutes. Put temperature stickers on the printed body at the gimbal, the servo pockets and beside the tailpipe. Stop if any passes 50 C, and keep watching for 10 minutes after shutdown.
3. Tune hover control on a small electric model of the same shape.
4. Tethered hover with little fuel, over a steel or concrete pad. The exhaust can reach 800 C, so keep everyone well clear and have CO2 extinguishers ready.
5. Free flight only after all of that, with an experienced turbine pilot, and once you have checked the rules for turbine model aircraft where you live.

## 3D Builds versions

- `3d-builds/flying-wing/`: the first version.
- `3d-builds/landing-post-and-refueller/`: a later concept with a landing post and refueller. **Not ready to build, fuel or fly.** The nose fixing, nozzle heat sensor, grounding pins, launch thrust sensor and tank drain still need redesign, and no flight software exists. In flight, a pressed stop, a lost safety radio or a failed engine shuts the engine off and the plane falls.

Have someone qualified check any version before you build, fuel or fly it.

## Licence

No licence has been chosen yet. You can view this, but copying or reusing it needs the owner's permission.
