"""Generic abstraction for a pipette tip box with runtime tip usage tracking."""

from __future__ import annotations

import json
from abc import ABC
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from support import gcode_functions, gcode_sequences


class GenericTipBox(ABC):
    """Abstract base class representing a reusable tip rack or tip box."""

    def __init__(
        self,
        config: Dict[str, Any],
        origin: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        default_reverse_row_input: bool = False,
    ):
        if type(self) is GenericTipBox:
            raise TypeError("GenericTipBox is abstract and should not be instantiated directly")

        self.origin_x, self.origin_y, self.origin_z = origin
        self.default_reverse_row_input = bool(default_reverse_row_input)
        self.name = config.get("name", "Generic Tip Box")
        self.description = config.get("description", "Grid of disposable pipette tips")

        container_dimensions = config.get("container_dimensions_mm", config.get("box_dimensions_mm"))
        if container_dimensions is None:
            raise KeyError("Missing required dimensions: container_dimensions_mm")
        self.container_width_mm = float(container_dimensions["x"])
        self.container_depth_mm = float(container_dimensions["y"])
        container_height_value = container_dimensions.get("z")
        if container_height_value is None:
            raise KeyError("Missing required height: container_dimensions_mm.z")
        self.container_height_mm = float(container_height_value)

        # Backward-compatible aliases.
        self.box_width_mm = self.container_width_mm
        self.box_depth_mm = self.container_depth_mm
        self.box_height_mm = self.container_height_mm

        grid_dimensions = config["grid_dimensions"]
        self.grid_rows = int(grid_dimensions["rows"])
        self.grid_columns = int(grid_dimensions["columns"])

        spacing = config["spacing_mm"]
        self.spacing_x_mm = float(spacing["x"])
        self.spacing_y_mm = float(spacing["y"])

        offset = config.get("offset_mm", {})
        self.offset_x_mm = float(offset.get("x", 0.0))
        self.offset_y_mm = float(offset.get("y", 0.0))

        self.tip_pickup_height_mm = float(config.get("tip_pickup_height_mm", 20.0))
        self.tip_pickup_z_mm = self.origin_z + self.tip_pickup_height_mm
        self.tip_clearance_mm = float(config.get("top_clearance_mm", config.get("tip_clearance_mm", 2.0)))
        self.tip_insertion_clearance_mm = float(config.get("tip_insertion_clearance_mm", self.tip_clearance_mm))

        self._validate_safe_plane_height()
        self.config = config

    def _validate_safe_plane_height(self, safe_z: float | None = None) -> None:
        """Ensure safe-plane Z clears instantiated origin, box height, and top clearance."""
        effective_safe_z = gcode_functions.get_safe_plane_z() if safe_z is None else safe_z
        required_height = self.origin_z + self.container_height_mm + self.tip_clearance_mm
        if effective_safe_z <= required_height:
            raise ValueError(
                f"Safe plane Z ({effective_safe_z:.3f} mm) must be greater than {self.name} "
                f"height ({required_height:.3f} mm based on origin_z + container_height_mm + top_clearance_mm)."
            )
        self._used_tips: set[tuple[int, int]] = set()
        # Tracks the currently installed tip coordinate in runtime state only.
        # This tuple is not stored in config because tip installation is a program
        # runtime event, not a fixed property of the tip rack definition.
        self._current_tip: Optional[tuple[int, int]] = None

    @classmethod
    def load_config(cls, config_path: str | Path) -> Dict[str, Any]:
        path = Path(config_path)
        with path.open("r", encoding="utf-8") as handle:
            return json.load(handle)

    def _validate_indices(self, row: int, col: int) -> None:
        if not (0 <= row < self.grid_rows):
            raise IndexError(f"Row {row} is outside the tip box grid range 0..{self.grid_rows - 1}")
        if not (0 <= col < self.grid_columns):
            raise IndexError(f"Column {col} is outside the tip box grid range 0..{self.grid_columns - 1}")

    def _resolve_row_index(self, row: int, reverse_row_input: bool | None = None) -> int:
        reverse_row = self.default_reverse_row_input if reverse_row_input is None else reverse_row_input
        return self.grid_rows - 1 - row if reverse_row else row

    def get_row_count(self) -> int:
        """Return the number of rows in this tip box grid."""
        return self.grid_rows

    def get_col_count(self) -> int:
        """Return the number of columns in this tip box grid."""
        return self.grid_columns

    def get_tip_center_xy(self, row: int, col: int, reverse_row_input: bool | None = None) -> Tuple[float, float]:
        """Return the absolute XY position of the requested tip location."""
        resolved_row = self._resolve_row_index(row, reverse_row_input)
        self._validate_indices(resolved_row, col)
        x = self.origin_x + self.offset_x_mm + col * self.spacing_x_mm
        y = self.origin_y + self.offset_y_mm + resolved_row * self.spacing_y_mm
        return x, y

    def get_tip_position(self, row: int, col: int, reverse_row_input: bool | None = None) -> Tuple[float, float, float]:
        """Return the absolute XYZ position used when picking up a tip."""
        x, y = self.get_tip_center_xy(row, col, reverse_row_input=reverse_row_input)
        return x, y, self.tip_pickup_z_mm

    def get_tip_label(self, row: int, col: int, reverse_row_input: bool | None = None) -> str:
        """Return a human-friendly tip label like A1, B2, etc."""
        resolved_row = self._resolve_row_index(row, reverse_row_input)
        self._validate_indices(resolved_row, col)
        row_label = chr(ord("A") + resolved_row)
        return f"{row_label}{col + 1}"

    def is_tip_used(self, row: int, col: int, reverse_row_input: bool | None = None) -> bool:
        resolved_row = self._resolve_row_index(row, reverse_row_input)
        self._validate_indices(resolved_row, col)
        return (resolved_row, col) in self._used_tips

    def mark_tip_used(self, row: int, col: int, reverse_row_input: bool | None = None) -> None:
        """Mark a tip as used in program state only."""
        resolved_row = self._resolve_row_index(row, reverse_row_input)
        self._validate_indices(resolved_row, col)
        self._used_tips.add((resolved_row, col))

    def mark_tip_unused(self, row: int, col: int, reverse_row_input: bool | None = None) -> None:
        """Mark a tip as unused in program state only."""
        resolved_row = self._resolve_row_index(row, reverse_row_input)
        self._validate_indices(resolved_row, col)
        self._used_tips.discard((resolved_row, col))

    def reset_used_tips(self) -> None:
        """Clear all runtime-used tip tracking."""
        self._used_tips.clear()

    def mark_all_tips_used(self) -> None:
        """Mark every tip position as used in program state only."""
        self._used_tips = {
            (row, col)
            for row in range(self.grid_rows)
            for col in range(self.grid_columns)
        }

    def get_available_tips(self) -> List[tuple[int, int]]:
        """Return a row-major list of unused tip coordinates."""
        return [
            (row, col)
            for row in range(self.grid_rows)
            for col in range(self.grid_columns)
            if (row, col) not in self._used_tips
        ]

    def get_next_available_tip(self) -> tuple[int, int]:
        """Return the next unused tip coordinate in row-major order."""
        available = self.get_available_tips()
        if not available:
            raise IndexError("No tips remaining in the tip box")
        return available[0]

    def use_next_tip(self) -> tuple[int, int]:
        """Reserve the next available tip and return its coordinate."""
        row, col = self.get_next_available_tip()
        self.mark_tip_used(row, col)
        return row, col

    def get_current_tip(self) -> Optional[tuple[int, int]]:
        """Return the currently installed tip coordinate, or None if no tip is installed."""
        return self._current_tip

    def has_tip_installed(self) -> bool:
        """Return global runtime state indicating whether a tip is currently installed."""
        return gcode_functions.is_tip_picked_up()

    def pick_up_tip(
        self,
        row: int,
        col: int,
        reverse_row_input: bool | None = None,
    ) -> tuple[int, int, float, float, float]:
        """Reserve a specific tip coordinate and return its pickup position."""
        if self._current_tip is not None:
            raise RuntimeError("A tip is already installed; call auto_swap_tip() first")
        if self.is_tip_used(row, col, reverse_row_input=reverse_row_input):
            raise ValueError(
                f"Tip {self.get_tip_label(row, col, reverse_row_input=reverse_row_input)} has already been used"
            )

        self.mark_tip_used(row, col, reverse_row_input=reverse_row_input)
        resolved_row = self._resolve_row_index(row, reverse_row_input)
        self._current_tip = (resolved_row, col)
        gcode_functions.set_tip_picked_up(True)
        x, y, z = self.get_tip_position(row, col, reverse_row_input=reverse_row_input)
        return resolved_row, col, x, y, z

    def pick_up_new_tip(
        self,
        fast_feedrate: float | None = None,
        slow_feedrate: float | None = None,
        safe_z: float | None = None,
    ) -> str:
        """Reserve the next unused tip and return pickup G-code."""
        row, col = self.get_next_available_tip()
        _, _, x, y, z = self.pick_up_tip(row, col)
        return gcode_sequences.pick_up_tip_at_position(
            x,
            y,
            z,
            self.tip_insertion_clearance_mm + self.tip_clearance_mm,
            fast_feedrate,
            slow_feedrate,
            safe_z,
        )

    def auto_swap_tip(
        self,
        fast_feedrate: float | None = None,
        slow_feedrate: float | None = None,
        travel_feedrate: float | None = None,
        safe_z: float | None = None,
    ) -> str:
        """Eject current tip (if present) and pick up the next unused tip with G-code."""
        commands: list[str] = []
        if self._current_tip is not None:
            commands.append(gcode_sequences.eject_tip(feedrate=travel_feedrate, safe_z=safe_z))
            self._current_tip = None
            gcode_functions.set_tip_picked_up(False)

        commands.append(
            self.pick_up_new_tip(
                fast_feedrate=fast_feedrate,
                slow_feedrate=slow_feedrate,
                safe_z=safe_z,
            )
        )
        return "\n".join(commands)

    @property
    def used_tip_count(self) -> int:
        return len(self._used_tips)

    @property
    def remaining_tip_count(self) -> int:
        return self.grid_rows * self.grid_columns - self.used_tip_count

    def summary(self) -> str:
        return (
            f"{self.name}: {self.grid_rows}x{self.grid_columns} tip grid, "
            f"origin=({self.origin_x}, {self.origin_y}, {self.origin_z}), "
            f"used={self.used_tip_count}, remaining={self.remaining_tip_count}"
        )


class StandardTipBox(GenericTipBox):
    """Concrete tip box implementation for a generic JSON-configured tip rack."""

    @classmethod
    def from_config(
        cls,
        config_path: str | Path,
        origin: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        default_reverse_row_input: bool = False,
    ) -> "StandardTipBox":
        config = cls.load_config(config_path)
        return cls(config, origin, default_reverse_row_input=default_reverse_row_input)


if __name__ == "__main__":
    tip_box = StandardTipBox.from_config(Path(__file__).with_name("generic_tip_box_config.json"))
    print(tip_box.summary())
