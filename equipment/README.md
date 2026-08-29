# Equipment Package

This folder contains reusable equipment definitions for the G-code generator.

## Package exports

The `equipment/__init__.py` file exports the main public classes:

- `GenericPlate`
- `StandardPlate`
- `GenericTipBox`
- `StandardTipBox`
- `VirtualMasterTipBox`
- `Beaker`

This means callers can import equipment types with:

```python
from equipment import Beaker
from equipment import StandardPlate
from equipment import StandardTipBox
from equipment import VirtualMasterTipBox
```

## Config conventions

Both plate-like and tip-box-like configs use shared geometry naming:

- `container_dimensions_mm`: outer container size in millimeters (`x`, `y`, `z`)
- `grid_dimensions`: grid rows/columns
- `spacing_mm`: center-to-center spacing
- `offset_mm`: XY offset from origin to grid index `(0, 0)`
- `top_clearance_mm`: vertical clearance used for safe motion decisions

Backward compatibility is currently supported:

- plates may still load `build_plate_dimensions_mm`
- tip boxes may still load `box_dimensions_mm`

## Safe-plane validation

When equipment is instantiated, safe Z must be above:

- `origin_z + container_height_mm + top_clearance_mm`

For containers with explicit `container_dimensions_mm.z`, that value is used as `container_height_mm`.

## Tip pickup behavior

`GenericTipBox.pick_up_new_tip(...)` produces a two-stage Z insertion:

1. Move to safe Z.
2. Move to tip XY.
3. Move down at fast feedrate to `tip_pickup_height_mm + tip_insertion_clearance_mm + top_clearance_mm`.
4. Move down at slow feedrate to `tip_pickup_height_mm`.
5. Retract to safe Z.

## Virtual master tip boxes

`VirtualMasterTipBox` lets you treat many physical tip boxes as one logical source.

It supports unified:

- `get_available_tips()`
- `get_next_available_tip()`
- `pick_up_new_tip()`
- `auto_swap_tip()`

`pick_up_new_tip()` and `auto_swap_tip()` search boxes in list order and use the first available tip.

## Creating a new equipment file

### Use the templates

This folder includes starter templates that are not exported from the package:

- `plate_template.py`
- `plate_template_config.json`
- `tip_box_template.py`
- `tip_box_template_config.json`

Copy one of these templates, rename it for your new equipment, and update the config file name inside the new Python module.

### How to use a template

1. Copy `plate_template.py` and `plate_template_config.json` for a new plate-like item,
   or copy `tip_box_template.py` and `tip_box_template_config.json` for a new tip box.
2. Rename the files to match your equipment, for example:
   - `my_beaker.py`
   - `my_beaker.json`
3. Inside the Python file, update:
   - the class name
   - `CONFIG_FILENAME` to your new JSON filename
   - any default config values as needed
4. Optionally add a `__main__` section at the bottom for a quick self-test.

## Global pipette calibration

The root `config.json` may define global settings for all aspirate/dispense behavior:

- `safe_plane_z_mm`: safe-plane height in millimeters.
- `fast_feedrate_mm_per_s`: fast travel feedrate in millimeters per second.
- `slow_feedrate_mm_per_s`: slow travel feedrate in millimeters per second.
- `pipette_size_ul`: pipette capacity in microliters.
- `pipette_button_press_mm`: full pipette button press distance in millimeters.
- `pipette_second_stage_extra_mm`: extra dispense travel in millimeters when the full pipette volume is dispensed.
- `tip_ejector_feedrate_mm_per_s`: A-axis feedrate used for tip ejection.
- `tip_ejector_travel_mm`: A-axis travel distance used during tip ejection.
- `tip_eject_position_mm`: XY ejection location (`x`, `y`).

All pipette commands now treat `volume` as microliters and convert that volume into extruder travel.

### Exporting from the package

Once your equipment is ready to be part of the public API, add it to `equipment/__init__.py`:

```python
from .my_beaker import MyBeaker

__all__ = [
    "GenericPlate",
    "StandardPlate",
    "GenericTipBox",
    "StandardTipBox",
   "VirtualMasterTipBox",
    "Beaker",
    "MyBeaker",
]
```

### Example

If you add `FancyPlate` in `equipment/fancy_plate.py` and `equipment/fancy_plate.json`:

- import it with `from equipment import FancyPlate`
- export it by adding `from .fancy_plate import FancyPlate` to `equipment/__init__.py`
- include `FancyPlate` in `__all__`
