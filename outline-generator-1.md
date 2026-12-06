# Repository outline: vosslab/brick-track-planner

## Assignment identity: generator-1

### Frame the movement: editing a crowded plan with confidence

Tell the November 27 update as a usability-and-scope story: the planner is making its flat LEGO track plans easier to build, adjust, inspect, and share. The most consequential technical thread is predictable editing when pieces overlap or sit close together. Rather than a list of new controls, trace how selection, movement, snapping feedback, and undo now give a designer clearer ways to resolve ambiguity without losing the plan. <!-- evidence: ev-f87b943d345455fc, ev-15da43ce948b1e60 -->

### Make overlapping-track edits legible

Explain the editor behavior through concrete interactions: a click selects the top piece, **Next track here** cycles overlapping candidates, and dragging in the gap between crossover routes pans instead of grabbing track. Arrow keys move selected pieces one stud at a time even in rotated views, and each move can be undone. Grid-step selection and rail-snap/placement-competition feedback make the choice of destination more explicit. The technical story is about clarifying intent at the point where selection and placement would otherwise compete. <!-- evidence: ev-3782c0429da258c8, ev-03472e4798080d42, ev-28e278972258dc45 -->

### Connect editor improvements to plans people can use

Use Joel's 10-to-0 offset mainline as the grounded example: the layout was corrected to pair R120 curves outside with R104 curves inside each turn, and rerailer straights were added before, between, and after both S-bends. Preserve the limitation rather than presenting the geometry as proven: fractional straight lengths remain unconfirmed, and Joel reported that some larger trains struggled. A related sharing improvement lets members choose baseplate colors and patterns, saves the appearance with the layout, and carries it into PNG, WebP, and PDF exports. The catalog additions—LEGO's 8×12 rerailing ramp, two TrixBrix buffer stops, and two LEGO S16 pieces—broaden the physical parts that plans can represent. <!-- evidence: ev-0b84aab66db4619e, ev-f87b943d345455fc, ev-a791d258a38f0e60, ev-3d6b39cce88372a8 -->

### Explain the deliberate move toward flat layouts

Put the feature work in context: this update removes track-height data and height-based placement rules, making flat arrangements the supported model. BlueBrick imports now report when elevation is ignored rather than silently suggesting that imported height is preserved. This is a product boundary, not merely an implementation cleanup; distinguish the improved flat-plan workflow from any future need to model ramps or elevated track. <!-- evidence: ev-e5f6fe9953c14acd, ev-f87b943d345455fc -->

### Close on the unresolved proof

End with the remaining question raised by the example itself: how should the planner communicate and validate physical fit when an example contains unconfirmed fractional lengths and reports of larger trains struggling? The evidence supports describing the revised geometry and caveat, not claiming real-world validation. A later writer can ask what measurements, train-clearance checks, or member testing would turn these arrangements from plausible drawings into dependable build guidance. <!-- evidence: ev-0b84aab66db4619e -->
