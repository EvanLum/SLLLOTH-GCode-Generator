"""Virtual tip-box aggregator for unified multi-rack tip management."""

from __future__ import annotations

from typing import List, Optional, Sequence, Tuple

from equipment.generic_tip_box import GenericTipBox
from support import gcode_functions, gcode_sequences


class VirtualMasterTipBox:
    """Aggregate multiple tip boxes and expose a single tip-management interface."""

    def __init__(self, tip_boxes: Sequence[GenericTipBox]):
        self.tip_boxes: list[GenericTipBox] = list(tip_boxes)
        if not self.tip_boxes:
            raise ValueError("VirtualMasterTipBox requires at least one tip box")

    def get_tip_box_count(self) -> int:
        """Return number of tip boxes managed by this virtual master."""
        return len(self.tip_boxes)

    def has_tip_installed(self) -> bool:
        """Return global runtime state indicating whether a tip is currently installed."""
        return gcode_functions.is_tip_picked_up()

    def get_current_tip(self) -> Optional[tuple[int, int, int]]:
        """Return (tip_box_index, row, col) of current tip, or None if no tip is installed."""
        for box_index, tip_box in enumerate(self.tip_boxes):
            current_tip = tip_box.get_current_tip()
            if current_tip is not None:
                row, col = current_tip
                return box_index, row, col
        return None

    def get_available_tips(self) -> List[tuple[int, int, int]]:
        """Return row-major available tips across all boxes as (tip_box_index, row, col)."""
        available: list[tuple[int, int, int]] = []
        for box_index, tip_box in enumerate(self.tip_boxes):
            for row, col in tip_box.get_available_tips():
                available.append((box_index, row, col))
        return available

    def get_next_available_tip(self) -> tuple[int, int, int]:
        """Return the next available tip across all managed boxes."""
        for box_index, tip_box in enumerate(self.tip_boxes):
            try:
                row, col = tip_box.get_next_available_tip()
                return box_index, row, col
            except IndexError:
                continue
        raise IndexError("No tips remaining in any tip box")

    def pick_up_tip(
        self,
        tip_box_index: int,
        row: int,
        col: int,
        fast_feedrate: float | None = None,
        slow_feedrate: float | None = None,
        safe_z: float | None = None,
    ) -> str:
        """Pick up a specific tip by box index and tip coordinates, returning pickup G-code."""
        tip_box = self.tip_boxes[tip_box_index]
        _, _, x, y, z = tip_box.pick_up_tip(row, col)
        return gcode_sequences.pick_up_tip_at_position(
            x,
            y,
            z,
            tip_box.tip_insertion_clearance_mm + tip_box.tip_clearance_mm,
            fast_feedrate,
            slow_feedrate,
            safe_z,
        )

    def pick_up_new_tip(
        self,
        fast_feedrate: float | None = None,
        slow_feedrate: float | None = None,
        safe_z: float | None = None,
    ) -> str:
        """Pick up the next available tip across all boxes and return pickup G-code."""
        box_index, row, col = self.get_next_available_tip()
        return self.pick_up_tip(
            box_index,
            row,
            col,
            fast_feedrate=fast_feedrate,
            slow_feedrate=slow_feedrate,
            safe_z=safe_z,
        )

    def auto_swap_tip(
        self,
        fast_feedrate: float | None = None,
        slow_feedrate: float | None = None,
        travel_feedrate: float | None = None,
        safe_z: float | None = None,
    ) -> str:
        """Eject current tip if present, then pick up next available tip across all boxes."""
        commands: list[str] = []
        if self.has_tip_installed():
            commands.append(gcode_sequences.eject_tip(feedrate=travel_feedrate, safe_z=safe_z))
            for tip_box in self.tip_boxes:
                if tip_box.get_current_tip() is not None:
                    tip_box._current_tip = None
            gcode_functions.set_tip_picked_up(False)

        commands.append(
            self.pick_up_new_tip(
                fast_feedrate=fast_feedrate,
                slow_feedrate=slow_feedrate,
                safe_z=safe_z,
            )
        )
        return "\n".join(commands)
