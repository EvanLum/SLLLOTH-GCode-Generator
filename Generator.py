import importlib
import importlib.util
import json
import os
from pathlib import Path

from support import gcode_functions


class Generator:

    def __init__(self, mode="file", config=None, output_file="program.gcode"):
        self.mode = mode
        self.config_path = self._resolve_path(config) if config is not None else None
        self.commands = []
        self.config = {}
        self.output_file = output_file
        self._serial = None
        self._initialized = False

        self._load_config()
        self._apply_config()

        if self.mode == "file":
            self.output_file = self.config.get("output_file", self.output_file)
            self._ensure_output_file()
        elif self.mode == "serial":
            self.serial_port = self.config.get("serial_port")
            self.baudrate = self.config.get("baudrate", 115200)
            if not self.serial_port:
                raise ValueError("Serial mode requires 'serial_port' in config")
            self._open_serial()
        else:
            raise ValueError("Unknown mode: {}".format(self.mode))

    def _resolve_path(self, path):
        if path is None:
            return None

        candidate = Path(path)
        if candidate.is_absolute():
            return candidate

        for base_dir in (Path(__file__).resolve().parent, Path.cwd()):
            resolved = (base_dir / candidate).resolve()
            if resolved.exists():
                return resolved

        return (Path(__file__).resolve().parent / candidate).resolve()

    def _load_config(self):
        if self.config_path is None:
            self.config = {}
            return

        try:
            with open(self.config_path, "r", encoding="utf-8-sig") as cfg:
                self.config = json.load(cfg)
        except FileNotFoundError:
            self.config = {}

    def _apply_config(self):
        gcode_functions.apply_config(self.config, self.config_path)

        missing_required = []
        pipette_size_ul = self.config.get("pipette_size_ul")
        if pipette_size_ul is None:
            missing_required.append("pipette_size_ul")

        pipette_button_press_mm = self.config.get("pipette_button_press_mm")
        if pipette_button_press_mm is None:
            missing_required.append("pipette_button_press_mm")

        if missing_required:
            raise ValueError(f"Missing required config values: {', '.join(missing_required)}")

    def _save_config(self):
        if self.config_path is None:
            return

        config_dir = Path(self.config_path).parent
        if config_dir:
            config_dir.mkdir(parents=True, exist_ok=True)
        with open(self.config_path, "w", encoding="utf-8") as cfg:
            json.dump(self.config, cfg, indent=2)

    def _ensure_output_file(self):
        output_path = Path(self.output_file)
        if output_path.parent:
            output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.touch(exist_ok=True)

    def _open_serial(self):
        try:
            import serial
        except ImportError as exc:
            raise ImportError("pyserial is required for serial mode") from exc
        self._serial = serial.Serial(self.serial_port, self.baudrate, timeout=1)

    def close(self):
        if self._serial is not None and self._serial.is_open:
            self._serial.close()

    def __enter__(self):
        if self.mode == "file":
            self._reset_output_file()
        self.initialize()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.finalize()
        self.close()

    def initialize(self):
        if self._initialized:
            return
        self._initialized = True
        gcode = gcode_functions.initialize_program()
        self.commands.append(gcode)
        if self.mode == "file":
            self._append_block(gcode)
        else:
            self._send_to_serial(gcode)

    def finalize(self):
        if not self._initialized:
            return
        gcode = gcode_functions.finalize_program()
        self.commands.append(gcode)
        if self.mode == "file":
            self._append_block(gcode)
        else:
            self._send_to_serial(gcode)

    def add_command(self, func, *args, **kwargs):
        self.initialize()
        gcode = func(*args, **kwargs)
        if not isinstance(gcode, str):
            raise ValueError("G-code generating function must return a string")
        self.commands.append(gcode)
        if self.mode == "file":
            self._append_block(gcode)
        else:
            self._send_to_serial(gcode)

    def load_module(self, module_path):
        if os.path.exists(module_path):
            spec = importlib.util.spec_from_file_location("gcode_module", module_path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            return module
        return importlib.import_module(module_path)

    def add_from_module(self, module_path, function_names=None):
        module = self.load_module(module_path)
        if function_names is None:
            function_names = [name for name in dir(module) if callable(getattr(module, name)) and not name.startswith("_")]
        for name in function_names:
            func = getattr(module, name)
            self.add_command(func)

    def get_safe_plane_z(self) -> float:
        """Return the global safe plane Z height configured for horizontal travel."""
        return gcode_functions.get_safe_plane_z()

    def set_safe_plane_z(self, z: float, persist: bool = False) -> None:
        """Set the global safe plane Z height for horizontal travel."""
        gcode_functions.set_safe_plane_z(z)
        self.config["safe_plane_z_mm"] = float(z)
        if persist:
            self._save_config()

    def get_fast_feedrate(self) -> float:
        """Return the configured global fast feedrate."""
        return gcode_functions.get_fast_feedrate()

    def set_fast_feedrate(self, feedrate: float, persist: bool = False) -> None:
        """Set the global fast feedrate."""
        gcode_functions.set_fast_feedrate(feedrate)
        self.config["fast_feedrate_mm_per_s"] = float(feedrate)
        if persist:
            self._save_config()

    def get_slow_feedrate(self) -> float:
        """Return the configured global slow feedrate."""
        return gcode_functions.get_slow_feedrate()

    def set_slow_feedrate(self, feedrate: float, persist: bool = False) -> None:
        """Set the global slow feedrate."""
        gcode_functions.set_slow_feedrate(feedrate)
        self.config["slow_feedrate_mm_per_s"] = float(feedrate)
        if persist:
            self._save_config()

    def get_pipette_actuator_feedrate(self) -> float:
        """Return the configured global pipette actuator feedrate."""
        return gcode_functions.get_pipette_actuator_feedrate()

    def set_pipette_actuator_feedrate(self, feedrate: float, persist: bool = False) -> None:
        """Set the global pipette actuator feedrate."""
        gcode_functions.set_pipette_actuator_feedrate(feedrate)
        self.config["pipette_actuator_feedrate_mm_per_s"] = float(feedrate)
        if persist:
            self._save_config()

    def get_tip_ejector_feedrate(self) -> float:
        """Return the configured A-axis tip ejector feedrate."""
        return gcode_functions.get_tip_ejector_feedrate()

    def set_tip_ejector_feedrate(self, feedrate: float, persist: bool = False) -> None:
        """Set the configured A-axis tip ejector feedrate."""
        gcode_functions.set_tip_ejector_feedrate(feedrate)
        self.config["tip_ejector_feedrate_mm_per_s"] = float(feedrate)
        if persist:
            self._save_config()

    def get_tip_ejector_travel_mm(self) -> float:
        """Return the configured default A-axis tip ejection travel distance."""
        return gcode_functions.get_tip_ejector_travel_mm()

    def set_tip_ejector_travel_mm(self, distance_mm: float, persist: bool = False) -> None:
        """Set the configured default A-axis tip ejection travel distance."""
        gcode_functions.set_tip_ejector_travel_mm(distance_mm)
        self.config["tip_ejector_travel_mm"] = float(distance_mm)
        if persist:
            self._save_config()

    def get_pipette_size_ul(self) -> float:
        """Return the configured pipette capacity in microliters."""
        return gcode_functions.get_pipette_size_ul()

    def set_pipette_size_ul(self, size_ul: float, persist: bool = False) -> None:
        """Set the configured pipette capacity in microliters."""
        gcode_functions.set_pipette_size_ul(size_ul)
        self.config["pipette_size_ul"] = float(size_ul)
        if persist:
            self._save_config()

    def get_pipette_button_press_mm(self) -> float:
        """Return the configured full pipette button press distance in millimeters."""
        return gcode_functions.get_pipette_button_press_mm()

    def set_pipette_button_press_mm(self, button_press_mm: float, persist: bool = False) -> None:
        """Set the configured full pipette button press distance in millimeters."""
        gcode_functions.set_pipette_button_press_mm(button_press_mm)
        self.config["pipette_button_press_mm"] = float(button_press_mm)
        if persist:
            self._save_config()

    def _reset_output_file(self):
        with open(self.output_file, "w", encoding="utf-8", newline="\n") as out:
            out.write("")

    def _append_to_file(self, gcode):
        with open(self.output_file, "a", encoding="utf-8", newline="\n") as out:
            out.write(gcode.rstrip() + "\n")

    def _append_block(self, gcode):
        self._append_to_file(gcode)
        with open(self.output_file, "a", encoding="utf-8", newline="\n") as out:
            out.write("\n")

    def _send_to_serial(self, gcode):
        if self._serial is None or not self._serial.is_open:
            raise RuntimeError("Serial port is not open")
        self._serial.write((gcode.rstrip() + "\n").encode("utf-8"))
