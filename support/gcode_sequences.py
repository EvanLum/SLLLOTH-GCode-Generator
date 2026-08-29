"""Higher-level liquid-handling routines built from low-level G-code helpers."""

from __future__ import annotations

from typing import Optional

from support import gcode_functions


def _resolve_safe_z(safe_z: Optional[float]) -> float:
    return gcode_functions.get_safe_plane_z() if safe_z is None else safe_z


def _resolve_fast_feedrate(feedrate: Optional[float]) -> float:
    return gcode_functions.get_fast_feedrate() if feedrate is None else feedrate


def _resolve_slow_feedrate(feedrate: Optional[float]) -> float:
    return gcode_functions.get_slow_feedrate() if feedrate is None else feedrate


def _require_tip_present(action_name: str) -> None:
    if not gcode_functions.is_tip_picked_up():
        raise RuntimeError(f"Cannot {action_name} without a tip installed")


def _travel_to_safe_plane(safe_z: Optional[float], feedrate: Optional[float]) -> list[str]:
    target_z = _resolve_safe_z(safe_z)
    _, _, current_z = gcode_functions.get_position()
    if current_z == target_z:
        return []

    resolved_feedrate = _resolve_fast_feedrate(feedrate)
    if target_z < current_z:
        resolved_feedrate = _resolve_slow_feedrate(feedrate)
    return [gcode_functions.move_to(z=target_z, feedrate=resolved_feedrate)]


def _travel_horizontal_to(x: float, y: float, feedrate: Optional[float]) -> list[str]:
    resolved_feedrate = _resolve_fast_feedrate(feedrate)
    current_x, current_y, _ = gcode_functions.get_position()
    if current_x == x and current_y == y:
        return []
    return [gcode_functions.move_to(x=x, y=y, feedrate=resolved_feedrate)]


def _approach_equipment(
    x: float,
    y: float,
    z: float,
    safe_z: Optional[float],
    feedrate: Optional[float],
    slow_zone_top_z: Optional[float] = None,
) -> list[str]:
    resolved_fast = _resolve_fast_feedrate(feedrate)
    resolved_slow = _resolve_slow_feedrate(feedrate)
    commands = _travel_to_safe_plane(safe_z, feedrate)
    commands.extend(_travel_horizontal_to(x, y, resolved_fast))
    _, _, current_z = gcode_functions.get_position()
    if current_z != z:
        if z < current_z:
            if slow_zone_top_z is not None and z < slow_zone_top_z < current_z:
                commands.append(gcode_functions.move_to(z=slow_zone_top_z, feedrate=resolved_fast))
            commands.append(gcode_functions.move_to(z=z, feedrate=resolved_slow))
        else:
            commands.append(gcode_functions.move_to(z=z, feedrate=resolved_fast))
    return commands


def _retract_to_safe_plane(safe_z: Optional[float], feedrate: Optional[float]) -> list[str]:
    target_z = _resolve_safe_z(safe_z)
    _, _, current_z = gcode_functions.get_position()
    if current_z == target_z:
        return []

    resolved_feedrate = _resolve_fast_feedrate(feedrate)
    if target_z < current_z:
        resolved_feedrate = _resolve_slow_feedrate(feedrate)
    return [gcode_functions.move_to(z=target_z, feedrate=resolved_feedrate)]


def dispense_at_position(
    x: float,
    y: float,
    z: float,
    volume: float | None = None,
    speed: Optional[float] = None,
    feedrate: Optional[float] = None,
    settle: Optional[str | float | int] = None,
    safe_z: Optional[float] = None,
    press_extra: bool = True,
    slow_zone_top_z: Optional[float] = None,
) -> str:
    """Safely move to a position and dispense a volume in microliters.

    If `volume` is omitted, the full configured pipette capacity is used.
    Horizontal travel happens at a safe height, then the tool moves vertically into the
    target position. The requested liquid volume is converted to extruder travel using the
    configured button press travel distance and pipette capacity.
    """
    _require_tip_present("dispense")
    commands = []
    commands.extend(_approach_equipment(x, y, z, safe_z, feedrate, slow_zone_top_z))
    commands.append(gcode_functions.press_vol(volume, speed))
    if press_extra:
        commands.append(gcode_functions.press_len(gcode_functions.get_pipette_second_stage_extra_mm(), speed))
    if settle is not None:
        commands.append(gcode_functions.dwell(settle))
    commands.extend(_retract_to_safe_plane(safe_z, feedrate))
    commands.append(gcode_functions.unpress_vol(volume, speed))
    if press_extra:
        commands.append(gcode_functions.unpress_len(gcode_functions.get_pipette_second_stage_extra_mm(), speed))
    return "\n".join(commands)


def aspirate_at_position(
    x: float,
    y: float,
    z: float,
    volume: float | None = None,
    speed: Optional[float] = None,
    feedrate: Optional[float] = None,
    settle: Optional[str | float | int] = None,
    safe_z: Optional[float] = None,
    slow_zone_top_z: Optional[float] = None,
) -> str:
    """Safely move to a position and aspirate a volume in microliters.

    If `volume` is omitted, the full configured pipette capacity is used.
    Horizontal travel happens at a safe height, then the tool moves vertically into the
    target position. The requested liquid volume is converted to extruder travel using the
    configured button press travel distance and pipette capacity.
    """
    _require_tip_present("aspirate")
    commands = []
    resolved_fast = _resolve_fast_feedrate(feedrate)
    resolved_slow = _resolve_slow_feedrate(feedrate)
    commands.append(gcode_functions.move_to(z=_resolve_safe_z(safe_z), feedrate=resolved_fast))
    commands.append(gcode_functions.move_to(x=x, y=y, feedrate=resolved_fast))
    commands.append(gcode_functions.press_vol(volume, speed))
    current_z = gcode_functions.get_position()[2]
    if z < current_z:
        if slow_zone_top_z is not None and z < slow_zone_top_z < current_z:
            commands.append(gcode_functions.move_to(z=slow_zone_top_z, feedrate=resolved_fast))
        commands.append(gcode_functions.move_to(z=z, feedrate=resolved_slow))
    else:
        commands.append(gcode_functions.move_to(z=z, feedrate=resolved_fast))
    commands.append(gcode_functions.unpress_vol(volume, speed))
    if settle is not None:
        commands.append(gcode_functions.dwell(settle))
    commands.extend(_retract_to_safe_plane(safe_z, feedrate))
    return "\n".join(commands)


def mix_at_position(
    x: float,
    y: float,
    z: float,
    volume: float | None = None,
    cycles: int | None = None,
    speed: Optional[float] = None,
    feedrate: Optional[float] = None,
    settle: Optional[str | float | int] = None,
    safe_z: Optional[float] = None,
    slow_zone_top_z: Optional[float] = None,
) -> str:
    """Safely mix in place by repeatedly aspirating and dispensing."""
    if cycles is None:
        cycles = gcode_functions.get_default_mix_cycles()
    if cycles < 1:
        raise ValueError("mix_at_position requires at least one cycle")

    commands = []
    commands.extend(_approach_equipment(x, y, z, safe_z, feedrate, slow_zone_top_z))
    for _ in range(cycles):
        commands.append(gcode_functions.press_vol(volume, speed))
        commands.append(gcode_functions.unpress_vol(volume, speed))
        if settle is not None:
            commands.append(gcode_functions.dwell(settle))
        commands.append(gcode_functions.press_vol(volume, speed))
        if settle is not None:
            commands.append(gcode_functions.dwell(settle))

    commands.extend(_retract_to_safe_plane(safe_z, feedrate))
    return "\n".join(commands)


def pick_up_tip_at_position(
    x: float,
    y: float,
    z_tip_entry: float,
    insertion_depth: float,
    fast_feedrate: Optional[float] = None,
    slow_feedrate: Optional[float] = None,
    safe_z: Optional[float] = None,
) -> str:
    """Pick up a tip with a fast approach then slow final insertion."""
    resolved_fast = _resolve_fast_feedrate(fast_feedrate)
    resolved_slow = _resolve_slow_feedrate(slow_feedrate)
    insertion_overlap = abs(insertion_depth)
    fast_approach_z = z_tip_entry + insertion_overlap
    commands = []
    commands.extend(_travel_to_safe_plane(safe_z, resolved_fast))
    commands.extend(_travel_horizontal_to(x, y, resolved_fast))
    commands.append(gcode_functions.move_to(z=fast_approach_z, feedrate=resolved_fast))
    commands.append(gcode_functions.move_to(z=z_tip_entry, feedrate=resolved_slow))
    commands.extend(_retract_to_safe_plane(safe_z, resolved_fast))
    gcode_functions.set_tip_picked_up(True)
    return "\n".join(commands)


def eject_tip(
    feedrate: Optional[float] = None,
    safe_z: Optional[float] = None,
) -> str:
    """Move to the configured eject position and actuate the A-axis tip ejector.

    The sequence raises to safe Z, travels horizontally to the configured
    tip_eject_position_mm, then moves the ejector negative and positive by the
    configured tip_ejector_travel_mm distance at tip_ejector_feedrate_mm_per_s.
    """
    eject_x, eject_y = gcode_functions.get_tip_eject_position_mm()
    eject_distance_mm = gcode_functions.get_tip_ejector_travel_mm()

    commands = []
    commands.extend(_travel_to_safe_plane(safe_z, feedrate))
    commands.extend(_travel_horizontal_to(eject_x, eject_y, feedrate))
    commands.append(gcode_functions.move_tip_ejector_relative(-abs(eject_distance_mm)))
    commands.append(gcode_functions.move_tip_ejector_relative(abs(eject_distance_mm)))
    gcode_functions.set_tip_picked_up(False)
    return "\n".join(commands)


def dispense_sequence(
    positions: list[tuple[float, float, float]],
    volume: float,
    speed: Optional[float] = None,
    feedrate: Optional[float] = None,
    settle: Optional[str | float | int] = None,
    safe_z: Optional[float] = None,
) -> str:
    """Dispense the same volume at a series of XYZ positions."""
    if not positions:
        raise ValueError("dispense_sequence requires at least one position")

    commands = [] + _travel_to_safe_plane(safe_z, feedrate)
    for x, y, z in positions:
        commands.extend(_travel_horizontal_to(x, y, feedrate))
        commands.append(gcode_functions.move_to(z=z, feedrate=feedrate))
        commands.append(gcode_functions.press_vol(volume, speed))
        if settle is not None:
            commands.append(gcode_functions.dwell(settle))
        commands.extend(_retract_to_safe_plane(safe_z, feedrate))
        commands.append(gcode_functions.unpress_vol(volume, speed))

    return "\n".join(commands)
