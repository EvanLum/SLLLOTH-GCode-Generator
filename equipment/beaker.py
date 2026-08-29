"""Generic beaker container definition built on the standard plate template."""

from __future__ import annotations

import math
from pathlib import Path

from equipment import StandardPlate
from support import gcode_functions, gcode_sequences

CONFIG_FILENAME = "beaker.json"


class Beaker(StandardPlate):
    """A generic beaker container with a central pipette working position."""

    def __init__(
        self,
        config: dict,
        origin: tuple[float, float, float] = (0.0, 0.0, 0.0),
        default_reverse_row_input: bool = False,
    ):
        super().__init__(config, origin, default_reverse_row_input=default_reverse_row_input)
        self.swirl_radius_mm = float(config.get("swirl_radius_mm", 0.0))

    @classmethod
    def default_config_path(cls) -> Path:
        return Path(__file__).with_name(CONFIG_FILENAME)

    @classmethod
    def from_default_config(
        cls,
        origin: tuple[float, float, float] = (0.0, 0.0, 0.0),
        default_reverse_row_input: bool = False,
    ) -> "Beaker":
        config_path = cls.default_config_path()
        return cls.from_config(
            config_path,
            origin,
            default_reverse_row_input=default_reverse_row_input,
        )

    def swirl(
        self,
        row_col: tuple[int, int],
        swirls: int,
        speed: float | None = None,
        feedrate: float | None = None,
        settle: str | float | int | None = None,
        safe_z: float | None = None,
    ) -> str:
        """Move the pipette in a circular swirl pattern around the target well position."""
        if swirls < 1:
            raise ValueError("swirls must be at least 1")
        if self.swirl_radius_mm <= 0:
            raise ValueError("swirl_radius_mm must be positive")

        row, col = row_col
        x, y, z = self.get_well_position(row, col)
        commands = []
        commands.extend(
            gcode_sequences._approach_equipment(
                x,
                y,
                z,
                safe_z,
                feedrate,
                slow_zone_top_z=self.get_slow_zone_top_z(),
            )
        )

        sample_count = max(12, swirls * 12)
        for turn in range(swirls):
            for index in range(sample_count):
                angle = (2.0 * math.pi * index / sample_count) + (turn * 2.0 * math.pi / swirls)
                target_x = x + self.swirl_radius_mm * math.cos(angle)
                target_y = y + self.swirl_radius_mm * math.sin(angle)
                commands.append(gcode_functions.move_to(x=target_x, y=target_y, feedrate=feedrate))
            if settle is not None:
                commands.append(gcode_functions.dwell(settle))

        commands.extend(gcode_sequences._retract_to_safe_plane(safe_z, feedrate))
        return "\n".join(commands)


if __name__ == "__main__":
    beaker = Beaker.from_default_config()
    print(beaker.summary())
