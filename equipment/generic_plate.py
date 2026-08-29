"""Generic parent class for plate-like containers used in liquid handling.

This class is intended as a reusable reference / base class for specific plate,
well, or rack definitions. It provides common layout fields and helper methods
for converting grid positions into absolute build-plate coordinates.
"""

from __future__ import annotations

import json
from abc import ABC
from pathlib import Path
from typing import Any, Dict, Sequence, Tuple

from support import gcode_functions, gcode_sequences


class GenericPlate(ABC):
    """Abstract base class representing a generic grid of wells or tubes."""

    def __init__(
        self,
        config: Dict[str, Any],
        origin: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        default_reverse_row_input: bool = False,
    ):
        if type(self) is GenericPlate:
            raise TypeError("GenericPlate is abstract and should not be instantiated directly")

        self.origin_x, self.origin_y, self.origin_z = origin
        self.default_reverse_row_input = bool(default_reverse_row_input)
        self.name = config.get("name", "Generic Plate")
        self.description = config.get("description", "Generic grid container")

        container_dimensions = config.get("container_dimensions_mm", config.get("build_plate_dimensions_mm"))
        if container_dimensions is None:
            raise KeyError("Missing required dimensions: container_dimensions_mm")

        self.container_width_mm = float(container_dimensions["x"])
        self.container_depth_mm = float(container_dimensions["y"])

        container_height_value = config.get("container_height_mm", container_dimensions.get("z"))
        if container_height_value is None:
            raise KeyError("Missing required height: container_height_mm or container_dimensions_mm.z")
        self.container_height_mm = float(container_height_value)

        # Backward-compatible aliases used in existing summaries/callers.
        self.plate_width_mm = self.container_width_mm
        self.plate_height_mm = self.container_depth_mm

        grid_dimensions = config["grid_dimensions"]
        self.grid_rows = int(grid_dimensions["rows"])
        self.grid_columns = int(grid_dimensions["columns"])

        spacing = config["spacing_mm"]
        self.spacing_x_mm = float(spacing["x"])
        self.spacing_y_mm = float(spacing["y"])

        offset = config.get("offset_mm", {})
        self.offset_x_mm = float(offset.get("x", 0.0))
        self.offset_y_mm = float(offset.get("y", 0.0))

        self.container_top_z_mm = self.origin_z + self.container_height_mm
        self.pipette_working_height_mm = float(config["pipette_working_height_mm"])
        self.pipette_working_z_mm = self.origin_z + self.pipette_working_height_mm

        self.well_diameter_mm = float(config.get("well_diameter_mm", 0.0))
        self.well_depth_mm = float(config.get("well_depth_mm", 0.0))
        self.top_clearance_mm = float(config.get("top_clearance_mm", 2.0))

        self._validate_safe_plane_height()
        self.config = config

    def _validate_safe_plane_height(self, safe_z: float | None = None) -> None:
        """Ensure safe-plane Z clears instantiated origin, container height, and top clearance."""
        effective_safe_z = gcode_functions.get_safe_plane_z() if safe_z is None else safe_z
        required_height = self.origin_z + self.container_height_mm + self.top_clearance_mm
        if effective_safe_z <= required_height:
            raise ValueError(
                f"Safe plane Z ({effective_safe_z:.3f} mm) must be greater than {self.name} "
                f"height ({required_height:.3f} mm based on origin_z + container_height_mm + top_clearance_mm)."
            )

    def get_slow_zone_top_z(self) -> float:
        """Return the Z boundary where descent transitions from fast to slow."""
        return self.container_top_z_mm + self.top_clearance_mm

    @classmethod
    def load_config(cls, config_path: str | Path) -> Dict[str, Any]:
        path = Path(config_path)
        with path.open("r", encoding="utf-8") as handle:
            return json.load(handle)

    def _validate_indices(self, row: int, col: int) -> None:
        if not (0 <= row < self.grid_rows):
            raise IndexError(f"Row {row} is outside the plate grid range 0..{self.grid_rows - 1}")
        if not (0 <= col < self.grid_columns):
            raise IndexError(f"Column {col} is outside the plate grid range 0..{self.grid_columns - 1}")

    def _resolve_row_index(self, row: int, reverse_row_input: bool | None = None) -> int:
        reverse_row = self.default_reverse_row_input if reverse_row_input is None else reverse_row_input
        return self.grid_rows - 1 - row if reverse_row else row

    def get_row_count(self) -> int:
        """Return the number of rows in this plate grid."""
        return self.grid_rows

    def get_col_count(self) -> int:
        """Return the number of columns in this plate grid."""
        return self.grid_columns

    def get_column_count(self) -> int:
        """Backward-compatible alias for get_col_count()."""
        return self.get_col_count()

    def get_well_center_xy(self, row: int, col: int, reverse_row_input: bool | None = None) -> Tuple[float, float]:
        """Return the absolute XY position of the requested well center."""
        resolved_row = self._resolve_row_index(row, reverse_row_input)
        self._validate_indices(resolved_row, col)
        x = self.origin_x + self.offset_x_mm + col * self.spacing_x_mm
        y = self.origin_y + self.offset_y_mm + resolved_row * self.spacing_y_mm
        return x, y

    def get_well_position(self, row: int, col: int, reverse_row_input: bool | None = None) -> Tuple[float, float, float]:
        """Return the absolute XYZ position for the working height of a well."""
        x, y = self.get_well_center_xy(row, col, reverse_row_input=reverse_row_input)
        return x, y, self.pipette_working_z_mm

    def get_well_top_position(self, row: int, col: int, reverse_row_input: bool | None = None) -> Tuple[float, float, float]:
        """Return the absolute XYZ position at the top of the container."""
        x, y = self.get_well_center_xy(row, col, reverse_row_input=reverse_row_input)
        return x, y, self.container_top_z_mm

    def get_well_label(self, row: int, col: int, reverse_row_input: bool | None = None) -> str:
        """Return a human-friendly well label like A1, B2, etc."""
        resolved_row = self._resolve_row_index(row, reverse_row_input)
        self._validate_indices(resolved_row, col)
        row_label = chr(ord("A") + resolved_row)
        return f"{row_label}{col + 1}"

    def move_to_well(
        self,
        row: int,
        col: int,
        feedrate: float | None = None,
        reverse_row_input: bool | None = None,
    ) -> str:
        """Return a safe G-code move command to the well's working position."""
        x, y, z = self.get_well_position(row, col, reverse_row_input=reverse_row_input)
        return "\n".join(
            gcode_sequences._approach_equipment(
                x,
                y,
                z,
                None,
                feedrate,
                slow_zone_top_z=self.get_slow_zone_top_z(),
            )
        )

    def aspirate_well(
        self,
        row_col: Sequence[int],
        volume: float | None = None,
        speed: float | None = None,
        feedrate: float | None = None,
        settle: str | float | int | None = None,
        safe_z: float | None = None,
        reverse_row_input: bool | None = None,
    ) -> str:
        """Return commands to move to a well and aspirate a fixed volume in microliters."""
        row, col = row_col
        x, y, z = self.get_well_position(row, col, reverse_row_input=reverse_row_input)
        return gcode_sequences.aspirate_at_position(
            x,
            y,
            z,
            volume,
            speed,
            feedrate,
            settle,
            safe_z,
            slow_zone_top_z=self.get_slow_zone_top_z(),
        )

    def dispense_well(
        self,
        row_col: Sequence[int],
        volume: float | None = None,
        speed: float | None = None,
        feedrate: float | None = None,
        settle: str | float | int | None = None,
        safe_z: float | None = None,
        press_extra: bool = True,
        reverse_row_input: bool | None = None,
    ) -> str:
        """Return commands to move to a well and dispense a fixed volume in microliters."""
        row, col = row_col
        x, y, z = self.get_well_position(row, col, reverse_row_input=reverse_row_input)
        return gcode_sequences.dispense_at_position(
            x,
            y,
            z,
            volume,
            speed,
            feedrate,
            settle,
            safe_z,
            press_extra=press_extra,
            slow_zone_top_z=self.get_slow_zone_top_z(),
        )

    def mix_well(
        self,
        row_col: Sequence[int],
        volume: float | None = None,
        cycles: int | None = None,
        speed: float | None = None,
        feedrate: float | None = None,
        settle: str | float | int | None = None,
        safe_z: float | None = None,
        reverse_row_input: bool | None = None,
    ) -> str:
        """Return commands to move to a well and mix in place using microliters."""
        row, col = row_col
        x, y, z = self.get_well_position(row, col, reverse_row_input=reverse_row_input)
        return gcode_sequences.mix_at_position(
            x,
            y,
            z,
            volume,
            cycles,
            speed,
            feedrate,
            settle,
            safe_z,
            slow_zone_top_z=self.get_slow_zone_top_z(),
        )

    def mix_row(
        self,
        row: int,
        volume: float,
        cycles: int | None = None,
        speed: float | None = None,
        feedrate: float | None = None,
        settle: str | float | int | None = None,
        safe_z: float | None = None,
        reverse_row_input: bool | None = None,
    ) -> str:
        """Return commands to mix every well in a row."""
        commands = []
        for col in range(self.grid_columns):
            commands.append(
                self.mix_well(
                    (row, col),
                    volume,
                    cycles,
                    speed,
                    feedrate,
                    settle,
                    safe_z,
                    reverse_row_input=reverse_row_input,
                )
            )
        return "\n".join(commands)

    def mix_all(
        self,
        volume: float,
        cycles: int | None = None,
        speed: float | None = None,
        feedrate: float | None = None,
        settle: str | float | int | None = None,
        safe_z: float | None = None,
    ) -> str:
        """Return commands to mix every well in the plate."""
        commands = []
        for row in range(self.grid_rows):
            for col in range(self.grid_columns):
                commands.append(
                    self.mix_well((row, col), volume, cycles, speed, feedrate, settle, safe_z)
                )
        return "\n".join(commands)

    def summary(self) -> str:
        return (
            f"{self.name}: {self.grid_rows}x{self.grid_columns} grid, "
            f"plate {self.plate_width_mm}x{self.plate_height_mm} mm, "
            f"foundation at ({self.origin_x}, {self.origin_y}, {self.origin_z})"
        )


class StandardPlate(GenericPlate):
    """Concrete standard plate implementation for common grid containers."""

    @classmethod
    def from_config(
        cls,
        config_path: str | Path,
        origin: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        default_reverse_row_input: bool = False,
    ) -> "StandardPlate":
        """Load a plate definition from a JSON configuration file."""
        config = cls.load_config(config_path)
        return cls(config, origin, default_reverse_row_input=default_reverse_row_input)


if __name__ == "__main__":
    plate = StandardPlate.from_config(Path(__file__).with_name("generic_plate_config.json"))
    print(plate.summary())


# Example for users to extend further:
#
# class MyCustomPlate(StandardPlate):
#     def __init__(self, config: Dict[str, Any], origin: Tuple[float, float, float] = (0.0, 0.0, 0.0)):
#         super().__init__(config, origin)
#         # Add custom behavior, offsets, or special well layouts here.
