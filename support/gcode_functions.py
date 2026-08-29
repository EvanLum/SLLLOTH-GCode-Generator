"""Basic G-code command helpers for liquid-handling motion and pipette control."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

SAFE_PLANE_Z = 100.0
FAST_FEEDRATE = 100.0
SLOW_FEEDRATE = 25.0
PIPETTE_ACTUATOR_FEEDRATE = 1.5
DEFAULT_MIX_CYCLES = 3
PIPETTE_SIZE_UL: Optional[float] = None
PIPETTE_BUTTON_PRESS_MM: Optional[float] = None
PIPETTE_SECOND_STAGE_EXTRA_MM = 2.0
POSITION_X = 0.0
POSITION_Y = 0.0
POSITION_Z = 0.0
POSITION_EJECTOR = 0.0
TIP_EJECTOR_FEEDRATE = 25.0
TIP_EJECTOR_TRAVEL_MM = 5.0
TIP_EJECT_X_MM = 0.0
TIP_EJECT_Y_MM = 0.0
TIP_PICKED_UP = False


def _resolve_config_path(config_path: str | Path | None = None) -> Path | None:
    if config_path is None:
        return None

    resolved_path = Path(config_path)
    if not resolved_path.is_absolute():
        resolved_path = (Path.cwd() / resolved_path).resolve()
    return resolved_path


def _load_config_data(config_path: str | Path | None = None) -> dict:
    resolved_path = _resolve_config_path(config_path)
    if resolved_path is None or not resolved_path.exists():
        return {}

    with open(resolved_path, "r", encoding="utf-8-sig") as cfg:
        return json.load(cfg)


def apply_config(config: dict | None = None, config_path: str | Path | None = None) -> None:
    config_data = config if config is not None else _load_config_data(config_path)
    if not config_data:
        return

    safe_plane_z_mm = config_data.get("safe_plane_z_mm")
    if safe_plane_z_mm is not None:
        set_safe_plane_z(float(safe_plane_z_mm))

    fast_feedrate_mm_per_s = config_data.get("fast_feedrate_mm_per_s")
    if fast_feedrate_mm_per_s is not None:
        set_fast_feedrate(float(fast_feedrate_mm_per_s))

    slow_feedrate_mm_per_s = config_data.get("slow_feedrate_mm_per_s")
    if slow_feedrate_mm_per_s is not None:
        set_slow_feedrate(float(slow_feedrate_mm_per_s))

    pipette_actuator_feedrate_mm_per_s = config_data.get("pipette_actuator_feedrate_mm_per_s")
    if pipette_actuator_feedrate_mm_per_s is not None:
        set_pipette_actuator_feedrate(float(pipette_actuator_feedrate_mm_per_s))

    pipette_size_ul = config_data.get("pipette_size_ul")
    if pipette_size_ul is not None:
        set_pipette_size_ul(float(pipette_size_ul))

    pipette_button_press_mm = config_data.get("pipette_button_press_mm")
    if pipette_button_press_mm is not None:
        set_pipette_button_press_mm(float(pipette_button_press_mm))

    pipette_second_stage_extra_mm = config_data.get("pipette_second_stage_extra_mm")
    if pipette_second_stage_extra_mm is not None:
        set_pipette_second_stage_extra_mm(float(pipette_second_stage_extra_mm))

    tip_ejector_feedrate_mm_per_s = config_data.get("tip_ejector_feedrate_mm_per_s")
    if tip_ejector_feedrate_mm_per_s is not None:
        set_tip_ejector_feedrate(float(tip_ejector_feedrate_mm_per_s))

    tip_ejector_travel_mm = config_data.get("tip_ejector_travel_mm")
    if tip_ejector_travel_mm is not None:
        set_tip_ejector_travel_mm(float(tip_ejector_travel_mm))

    tip_eject_position_mm = config_data.get("tip_eject_position_mm")
    if tip_eject_position_mm is not None:
        if not isinstance(tip_eject_position_mm, dict):
            raise ValueError("tip_eject_position_mm must be an object with x and y values")
        if "x" not in tip_eject_position_mm or "y" not in tip_eject_position_mm:
            raise ValueError("tip_eject_position_mm must include both x and y values")
        set_tip_eject_position_mm(
            float(tip_eject_position_mm["x"]),
            float(tip_eject_position_mm["y"]),
        )

def _to_mm_per_min(feedrate: Optional[float]) -> Optional[float]:
    if feedrate is None:
        return None
    return float(feedrate) * 60.0


def _format_feedrate(feedrate: Optional[float]) -> str:
    converted = _to_mm_per_min(feedrate)
    return f" F{converted:.2f}" if converted is not None else ""


def set_safe_plane_z(z: float) -> None:
    """Configure the global safe horizontal travel height."""
    if z < 0:
        raise ValueError("Safe plane Z height must be non-negative")
    global SAFE_PLANE_Z
    SAFE_PLANE_Z = float(z)


def get_safe_plane_z() -> float:
    """Return the configured safe horizontal travel height."""
    return SAFE_PLANE_Z


def set_fast_feedrate(feedrate: float) -> None:
    """Set the global fast feedrate."""
    if feedrate <= 0:
        raise ValueError("Fast feedrate must be positive")
    global FAST_FEEDRATE
    FAST_FEEDRATE = float(feedrate)


def get_fast_feedrate() -> float:
    """Return the configured global fast feedrate."""
    return FAST_FEEDRATE


def set_slow_feedrate(feedrate: float) -> None:
    """Set the global slow feedrate."""
    if feedrate <= 0:
        raise ValueError("Slow feedrate must be positive")
    global SLOW_FEEDRATE
    SLOW_FEEDRATE = float(feedrate)


def get_slow_feedrate() -> float:
    """Return the configured global slow feedrate."""
    return SLOW_FEEDRATE


def set_pipette_actuator_feedrate(feedrate: float) -> None:
    """Set the global feedrate for pipette button actuator movement."""
    if feedrate <= 0:
        raise ValueError("Pipette actuator feedrate must be positive")
    global PIPETTE_ACTUATOR_FEEDRATE
    PIPETTE_ACTUATOR_FEEDRATE = float(feedrate)


def get_pipette_actuator_feedrate() -> float:
    """Return the configured global feedrate for pipette button actuator movement."""
    return PIPETTE_ACTUATOR_FEEDRATE


def set_pipette_size_ul(size_ul: float) -> None:
    """Configure the global pipette capacity in microliters."""
    if size_ul <= 0:
        raise ValueError("Pipette size must be positive")
    global PIPETTE_SIZE_UL
    PIPETTE_SIZE_UL = float(size_ul)


def get_pipette_size_ul() -> float:
    """Return the configured global pipette capacity in microliters."""
    if PIPETTE_SIZE_UL is None:
        raise ValueError("pipette_size_ul must be configured from config")
    return PIPETTE_SIZE_UL


def set_pipette_button_press_mm(button_press_mm: float) -> None:
    """Configure the global full button press travel distance in millimeters."""
    if button_press_mm <= 0:
        raise ValueError("Pipette button press distance must be positive")
    global PIPETTE_BUTTON_PRESS_MM
    PIPETTE_BUTTON_PRESS_MM = float(button_press_mm)


def get_pipette_button_press_mm() -> float:
    """Return the configured global full button press travel distance in millimeters."""
    if PIPETTE_BUTTON_PRESS_MM is None:
        raise ValueError("pipette_button_press_mm must be configured from config")
    return PIPETTE_BUTTON_PRESS_MM


def set_pipette_second_stage_extra_mm(extra_mm: float) -> None:
    """Configure the extra dispense travel into the second stage in millimeters."""
    if extra_mm < 0:
        raise ValueError("Pipette second stage extra distance must be non-negative")
    global PIPETTE_SECOND_STAGE_EXTRA_MM
    PIPETTE_SECOND_STAGE_EXTRA_MM = float(extra_mm)


def get_pipette_second_stage_extra_mm() -> float:
    """Return the configured extra dispense travel into the second stage."""
    return PIPETTE_SECOND_STAGE_EXTRA_MM


def set_tip_ejector_feedrate(feedrate: float) -> None:
    """Set the global feedrate for the A-axis tip ejector motor."""
    if feedrate <= 0:
        raise ValueError("Tip ejector feedrate must be positive")
    global TIP_EJECTOR_FEEDRATE
    TIP_EJECTOR_FEEDRATE = float(feedrate)


def get_tip_ejector_feedrate() -> float:
    """Return the configured feedrate for the A-axis tip ejector motor."""
    return TIP_EJECTOR_FEEDRATE


def set_tip_ejector_travel_mm(distance_mm: float) -> None:
    """Set the default A-axis travel distance for tip ejection."""
    if distance_mm < 0:
        raise ValueError("Tip ejector travel distance must be non-negative")
    global TIP_EJECTOR_TRAVEL_MM
    TIP_EJECTOR_TRAVEL_MM = float(distance_mm)


def get_tip_ejector_travel_mm() -> float:
    """Return the default A-axis travel distance for tip ejection."""
    return TIP_EJECTOR_TRAVEL_MM


def set_tip_eject_position_mm(x: float, y: float) -> None:
    """Set the absolute XY location where tips are ejected."""
    global TIP_EJECT_X_MM, TIP_EJECT_Y_MM
    TIP_EJECT_X_MM = float(x)
    TIP_EJECT_Y_MM = float(y)


def get_tip_eject_position_mm() -> tuple[float, float]:
    """Return the absolute XY location where tips are ejected."""
    return TIP_EJECT_X_MM, TIP_EJECT_Y_MM


def set_tip_picked_up(is_picked_up: bool) -> None:
    """Set global runtime state indicating whether a tip is currently installed."""
    global TIP_PICKED_UP
    TIP_PICKED_UP = bool(is_picked_up)


def is_tip_picked_up() -> bool:
    """Return whether a tip is currently installed according to runtime state."""
    return TIP_PICKED_UP


def extruder_mm_for_volume(volume_ul: float | None = None, dispense: bool = False) -> float:
    """Convert a liquid volume in microliters to extruder travel in millimeters."""
    if PIPETTE_SIZE_UL is None:
        raise ValueError("pipette_size_ul must be configured from config")
    if PIPETTE_BUTTON_PRESS_MM is None:
        raise ValueError("pipette_button_press_mm must be configured from config")

    if volume_ul is None:
        volume_ul = PIPETTE_SIZE_UL
    if volume_ul < 0:
        raise ValueError("Volume must be non-negative")
    if volume_ul > PIPETTE_SIZE_UL:
        raise ValueError(
            f"Requested volume {volume_ul} uL exceeds configured pipette size {PIPETTE_SIZE_UL} uL"
        )
    return float(volume_ul) * PIPETTE_BUTTON_PRESS_MM / PIPETTE_SIZE_UL


def set_default_mix_cycles(cycles: int) -> None:
    """Configure the global default number of mix cycles."""
    if cycles < 1:
        raise ValueError("Default mix cycles must be at least 1")
    global DEFAULT_MIX_CYCLES
    DEFAULT_MIX_CYCLES = int(cycles)


def get_default_mix_cycles() -> int:
    """Return the configured global default number of mix cycles."""
    return DEFAULT_MIX_CYCLES


def home_all() -> str:
    """Home the motion axes while leaving the non-homing A axis untouched."""
    return "G28 X Y Z"


def set_absolute_positioning() -> str:
    """Set absolute positioning mode."""
    return "G90"


def set_relative_extrusion() -> str:
    """Set relative extrusion mode for E-axis commands."""
    return "M83"


def set_a_current_position_as_home(home_a: float = 0.0) -> str:
    """Set the current A axis location as a software home using G92."""
    global POSITION_EJECTOR
    POSITION_EJECTOR = float(home_a)
    return f"G92 A{home_a:.3f}"


def set_u_current_position_as_home(home_u: float = 0.0) -> str:
    """Backward-compatible alias for set_a_current_position_as_home."""
    return set_a_current_position_as_home(home_a=home_u)


def set_e_feedrate(feedrate: float) -> str:
    """Emit a default feedrate setting for subsequent E-axis movement."""
    return f"G1 E0.000 F{_to_mm_per_min(feedrate):.2f}"


def initialize_program(safe_z: Optional[float] = None, feedrate: Optional[float] = None) -> str:
    """Emit a one-time startup sequence for a new G-code program."""
    set_tip_picked_up(True)
    resolved_safe_z = get_safe_plane_z() if safe_z is None else safe_z
    resolved_feedrate = get_fast_feedrate() if feedrate is None else feedrate
    commands = [
        #"G91",
        #f"G1 Z{resolved_safe_z:.3f}",
        #"G90",
        home_all(),
        set_absolute_positioning(),
        set_a_current_position_as_home(),
        set_relative_extrusion(),
        set_e_feedrate(get_pipette_actuator_feedrate()),
        move_to(z=resolved_safe_z, feedrate=resolved_feedrate),
    ]
    return "\n".join(commands)


def finalize_program(safe_z: Optional[float] = None, feedrate: Optional[float] = None) -> str:
    """Emit a one-time cleanup sequence at the end of a program."""
    resolved_safe_z = get_safe_plane_z() if safe_z is None else safe_z
    resolved_feedrate = get_fast_feedrate() if feedrate is None else feedrate
    return move_to(z=resolved_safe_z, feedrate=resolved_feedrate)


def set_relative_positioning() -> str:
    """Set relative positioning mode."""
    return "G91"


def move_to(x: Optional[float] = None, y: Optional[float] = None, z: Optional[float] = None, feedrate: Optional[float] = None) -> str:
    """Move to an absolute XYZ position and update the tracked global position."""
    if x is None and y is None and z is None:
        raise ValueError("At least one axis value must be specified")

    global POSITION_X, POSITION_Y, POSITION_Z

    if x is not None:
        POSITION_X = float(x)
    if y is not None:
        POSITION_Y = float(y)
    if z is not None:
        POSITION_Z = float(z)

    coords = []
    if x is not None:
        coords.append(f"X{x:.3f}")
    if y is not None:
        coords.append(f"Y{y:.3f}")
    if z is not None:
        coords.append(f"Z{z:.3f}")
    return f"G1 {' '.join(coords)}" + _format_feedrate(feedrate)


def move_relative(delta_x: float = 0.0, delta_y: float = 0.0, delta_z: float = 0.0, feedrate: Optional[float] = None) -> str:
    """Move by a relative distance using the tracked current position and emit an absolute G-code command."""
    current_x, current_y, current_z = get_position()
    target_x = current_x + delta_x
    target_y = current_y + delta_y
    target_z = current_z + delta_z
    return move_to(x=target_x, y=target_y, z=target_z, feedrate=feedrate)


def set_feedrate(feedrate: float) -> str:
    """Set the machine feedrate for subsequent moves."""
    return f"F{feedrate:.2f}"


def reset_position(x: float = 0.0, y: float = 0.0, z: float = 0.0) -> None:
    """Reset the tracked global XYZ position."""
    global POSITION_X, POSITION_Y, POSITION_Z
    POSITION_X = float(x)
    POSITION_Y = float(y)
    POSITION_Z = float(z)


def get_position() -> tuple[float, float, float]:
    """Return the tracked global XYZ position."""
    return (POSITION_X, POSITION_Y, POSITION_Z)


def get_tip_ejector_position() -> float:
    """Return the tracked A-axis position for the tip ejector motor."""
    return POSITION_EJECTOR


def _resolve_tip_ejector_feedrate(speed: Optional[float]) -> float:
    return get_tip_ejector_feedrate() if speed is None else speed


def move_tip_ejector_to(a: float, speed: Optional[float] = None) -> str:
    """Move the A-axis tip ejector to an absolute position in millimeters."""
    global POSITION_EJECTOR
    POSITION_EJECTOR = float(a)
    feedrate = _resolve_tip_ejector_feedrate(speed)
    return f"G1 A{a:.3f}" + _format_feedrate(feedrate)


def move_tip_ejector_relative(delta_a: float, speed: Optional[float] = None) -> str:
    """Move the A-axis tip ejector by a relative distance in millimeters."""
    return move_tip_ejector_to(get_tip_ejector_position() + float(delta_a), speed)


def _resolve_pipette_actuator_feedrate(speed: Optional[float]) -> Optional[float]:
    return get_pipette_actuator_feedrate() if speed is None else speed


def press_vol(volume: float | None = None, speed: Optional[float] = None) -> str:
    """Press the pipette button down using the extruder axis.

    Volume is specified in microliters, or omitted to use the full pipette capacity.
    The extruder travel is converted using the configured button press travel distance
    and pipette capacity. Positive E is treated as press / dispense motion.
    """
    extruder_mm = extruder_mm_for_volume(volume, dispense=True)
    return _emit_actuator_command(extruder_mm, speed)


def unpress_vol(volume: float | None = None, speed: Optional[float] = None) -> str:
    """Unpress the pipette button by moving the extruder back upward.

    Negative E is treated as unpress / aspirate motion.
    """
    extruder_mm = extruder_mm_for_volume(volume)
    return _emit_actuator_command(-extruder_mm, speed)


def press_len(length_mm: float, speed: Optional[float] = None) -> str:
    """Press the pipette button down by an explicit extruder length in millimeters."""
    return _emit_actuator_command(float(length_mm), speed)


def unpress_len(length_mm: float, speed: Optional[float] = None) -> str:
    """Unpress the pipette button by an explicit extruder length in millimeters."""
    return _emit_actuator_command(-float(length_mm), speed)


def _emit_actuator_command(distance_mm: float, speed: Optional[float] = None) -> str:
    """Emit a G1 extruder command for the requested actuator travel distance."""
    command = f"G1 E{abs(distance_mm):.3f}"
    if distance_mm < 0:
        command = f"G1 E-{abs(distance_mm):.3f}"
    actuator_feedrate = _resolve_pipette_actuator_feedrate(speed)
    if actuator_feedrate is not None:
        command += f" F{_to_mm_per_min(actuator_feedrate):.2f}"
    return command


def dwell(duration: str | float | int) -> str:
    """Pause execution for the specified time.

    Accepts a numeric duration in seconds or a string with units.
    Supported values include:
      - seconds: "3", "3s", "3sec", "3secs", "3seconds"
      - minutes: "4m", "4min", "4mins", "4minutes"
      - hours: "4h", "4hr", "4hrs", "4hours"
      - days: "2d", "2day", "2days"
    """
    if isinstance(duration, (int, float)):
        seconds = float(duration)
    elif isinstance(duration, str):
        value = duration.strip().lower()
        if not value:
            raise ValueError("dwell duration string cannot be empty")

        import re

        match = re.fullmatch(r"([0-9]+(?:\.[0-9]+)?)\s*([a-z]+)", value)
        if not match:
            raise ValueError(
                "Invalid dwell duration. Use e.g. '3s', '4m', '2h', or '1d'."
            )

        amount = float(match.group(1))
        unit = match.group(2)
        if unit in {"s", "sec", "secs", "second", "seconds"}:
            seconds = amount
        elif unit in {"m", "min", "mins", "minute", "minutes"}:
            seconds = amount * 60.0
        elif unit in {"h", "hr", "hrs", "hour", "hours"}:
            seconds = amount * 3600.0
        elif unit in {"d", "day", "days"}:
            seconds = amount * 86400.0
        else:
            raise ValueError(
                f"Unknown time unit '{unit}' for dwell duration"
            )
    else:
        raise TypeError("dwell duration must be a number or a string with units")

    if seconds < 0:
        raise ValueError("dwell duration must be non-negative")

    return f"G4 P{seconds:.3f}"


def set_bed_temperature(temperature: float) -> str:
    """Set the heated bed temperature."""
    return f"M140 S{temperature:.1f}"

