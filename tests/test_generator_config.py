import importlib
import json
import os
import tempfile
import unittest
from pathlib import Path

from Generator import Generator
from support import gcode_functions


class GeneratorConfigTests(unittest.TestCase):
    def test_generator_uses_config_relative_to_generator_module_directory(self):
        generator_module = importlib.import_module("Generator")
        project_root = Path(generator_module.__file__).resolve().parent
        temp_config_path = project_root / "test_config.json"
        temp_config_path.write_text(
            json.dumps(
                {
                    "safe_plane_z_mm": 70.0,
                    "fast_feedrate_mm_per_s": 250.0,
                    "slow_feedrate_mm_per_s": 25.0,
                    "pipette_actuator_feedrate_mm_per_s": 5.0,
                    "tip_ejector_feedrate_mm_per_s": 22.0,
                    "tip_ejector_travel_mm": 4.5,
                    "tip_eject_position_mm": {"x": 150.0, "y": 25.0},
                    "pipette_size_ul": 1000.0,
                    "pipette_button_press_mm": 16.0,
                }
            ),
            encoding="utf-8",
        )

        old_cwd = Path.cwd()
        with tempfile.TemporaryDirectory() as tmp_dir:
            os.chdir(tmp_dir)
            try:
                Generator(config="test_config.json")
                self.assertEqual(gcode_functions.get_safe_plane_z(), 70.0)
                self.assertEqual(gcode_functions.get_fast_feedrate(), 250.0)
                self.assertEqual(gcode_functions.get_slow_feedrate(), 25.0)
                self.assertEqual(gcode_functions.get_pipette_actuator_feedrate(), 5.0)
                self.assertEqual(gcode_functions.get_tip_ejector_feedrate(), 22.0)
                self.assertEqual(gcode_functions.get_tip_ejector_travel_mm(), 4.5)
                self.assertEqual(gcode_functions.get_tip_eject_position_mm(), (150.0, 25.0))
            finally:
                os.chdir(old_cwd)

        temp_config_path.unlink(missing_ok=True)

    def test_missing_pipette_config_values_are_required(self):
        generator_module = importlib.import_module("Generator")
        project_root = Path(generator_module.__file__).resolve().parent
        temp_config_path = project_root / "test_config.json"
        temp_config_path.write_text(
            json.dumps(
                {
                    "safe_plane_z_mm": 70.0,
                    "fast_feedrate_mm_per_s": 250.0,
                    "slow_feedrate_mm_per_s": 25.0,
                    "pipette_actuator_feedrate_mm_per_s": 5.0,
                }
            ),
            encoding="utf-8",
        )

        old_cwd = Path.cwd()
        with tempfile.TemporaryDirectory() as tmp_dir:
            os.chdir(tmp_dir)
            try:
                with self.assertRaisesRegex(ValueError, "pipette_size_ul|pipette_button_press_mm"):
                    Generator(config="test_config.json")
            finally:
                os.chdir(old_cwd)

        temp_config_path.unlink(missing_ok=True)

    def test_apply_config_uses_explicit_config_path(self):
        generator_module = importlib.import_module("Generator")
        project_root = Path(generator_module.__file__).resolve().parent
        temp_config_path = project_root / "per_program_config.json"
        temp_config_path.write_text(
            json.dumps(
                {
                    "safe_plane_z_mm": 77.0,
                    "fast_feedrate_mm_per_s": 300.0,
                    "slow_feedrate_mm_per_s": 30.0,
                    "pipette_actuator_feedrate_mm_per_s": 6.0,
                    "tip_ejector_feedrate_mm_per_s": 18.0,
                    "tip_ejector_travel_mm": 3.0,
                    "tip_eject_position_mm": {"x": 88.0, "y": 42.0},
                    "pipette_size_ul": 2000.0,
                    "pipette_button_press_mm": 20.0,
                }
            ),
            encoding="utf-8",
        )

        try:
            gcode_functions.apply_config(config_path=temp_config_path)
            self.assertEqual(gcode_functions.get_safe_plane_z(), 77.0)
            self.assertEqual(gcode_functions.get_fast_feedrate(), 300.0)
            self.assertEqual(gcode_functions.get_slow_feedrate(), 30.0)
            self.assertEqual(gcode_functions.get_pipette_actuator_feedrate(), 6.0)
            self.assertEqual(gcode_functions.get_tip_ejector_feedrate(), 18.0)
            self.assertEqual(gcode_functions.get_tip_ejector_travel_mm(), 3.0)
            self.assertEqual(gcode_functions.get_tip_eject_position_mm(), (88.0, 42.0))
            self.assertEqual(gcode_functions.get_pipette_size_ul(), 2000.0)
            self.assertEqual(gcode_functions.get_pipette_button_press_mm(), 20.0)
        finally:
            temp_config_path.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
