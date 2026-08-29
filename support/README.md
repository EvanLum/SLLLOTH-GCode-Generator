# Support Package

This folder contains low-level G-code helpers for the generator.

## Package exports

The `support/__init__.py` file exports:

- `gcode_functions`
- `gcode_sequences`

That means callers can use:

```python
from support import gcode_functions
from support import gcode_sequences
```

## What is in this package

- `gcode_functions.py`: low-level G-code builders and motion helpers
- `gcode_sequences.py`: higher-level liquid-handling sequences built from the low-level helpers

## Motion behavior notes

`gcode_sequences` provides two-stage downward approach support using `slow_zone_top_z`:

- descend at fast feedrate down to `slow_zone_top_z`
- descend at slow feedrate from `slow_zone_top_z` to the final working Z

If `slow_zone_top_z` is omitted, descent behavior uses direct motion rules without an intermediate split.

Plate/equipment wrappers can pass `slow_zone_top_z` as `container_top_z_mm + top_clearance_mm` to speed travel while preserving slow final insertion.

## Pipette volume units and calibration

Aspirate and dispense functions now interpret `volume` as microliters (`uL`).
Global calibration values live in `config.json`:

- `safe_plane_z_mm`: safe-plane height in millimeters
- `fast_feedrate_mm_per_s`: fast travel feedrate in millimeters per second
- `slow_feedrate_mm_per_s`: slow travel feedrate in millimeters per second
- `pipette_size_ul`: pipette capacity in microliters
- `pipette_button_press_mm`: full pipette button press distance in millimeters
- `pipette_second_stage_extra_mm`: extra dispense travel in millimeters when the full pipette volume is dispensed
- `tip_ejector_feedrate_mm_per_s`: A-axis feedrate used for tip ejection
- `tip_ejector_travel_mm`: A-axis travel distance used for tip ejection
- `tip_eject_position_mm`: XY position used for tip ejection (`x`, `y`)

These values are used to convert requested liquid volume into `E`-axis travel.

## Adding a new support module

1. Create a new file in `support/`, for example `new_helper.py`.
2. Implement the helper functions or classes in that file.
3. If you want it to be publicly accessible from the package, update `support/__init__.py`:

```python
from . import gcode_functions
from . import gcode_sequences
from . import new_helper

__all__ = ["gcode_functions", "gcode_sequences", "new_helper"]
```

4. Use the package import style from root code and other modules.
