import unittest
from pathlib import Path

from equipment import Beaker, StandardTipBox, VirtualMasterTipBox
from support import gcode_functions, gcode_sequences


class MotionApiTests(unittest.TestCase):
    def _build_tip_box(self) -> StandardTipBox:
        gcode_functions.set_safe_plane_z(80.0)
        config_path = Path(__file__).resolve().parents[1] / "equipment" / "generic_tip_box_config.json"
        return StandardTipBox.from_config(config_path)

    def _build_tip_box_at_origin(self, origin: tuple[float, float, float]) -> StandardTipBox:
        gcode_functions.set_safe_plane_z(80.0)
        config_path = Path(__file__).resolve().parents[1] / "equipment" / "generic_tip_box_config.json"
        return StandardTipBox.from_config(config_path, origin=origin)

    def test_move_to_supports_axis_specific_motion(self):
        self.assertEqual(gcode_functions.move_to(x=10.0, feedrate=100.0), "G1 X10.000 F6000.00")
        self.assertEqual(gcode_functions.move_to(z=5.0, feedrate=100.0), "G1 Z5.000 F6000.00")
        self.assertEqual(gcode_functions.move_to(x=1.0, y=2.0, z=3.0), "G1 X1.000 Y2.000 Z3.000")

    def test_move_to_updates_global_position_state(self):
        gcode_functions.reset_position()
        self.assertEqual(gcode_functions.get_position(), (0.0, 0.0, 0.0))

        gcode_functions.move_to(x=10.0, y=20.0, z=30.0)
        self.assertEqual(gcode_functions.get_position(), (10.0, 20.0, 30.0))

        gcode_functions.move_to(z=5.0)
        self.assertEqual(gcode_functions.get_position(), (10.0, 20.0, 5.0))

    def test_sequence_helpers_skip_redundant_motion(self):
        gcode_functions.reset_position()
        gcode_functions.set_safe_plane_z(70.0)
        gcode_functions.set_fast_feedrate(100.0)
        gcode_functions.set_slow_feedrate(25.0)
        self.assertEqual(gcode_sequences._travel_to_safe_plane(None, None), ["G1 Z70.000 F6000.00"])

        gcode_functions.move_to(z=20.0)
        self.assertEqual(gcode_sequences._travel_to_safe_plane(None, None), ["G1 Z70.000 F6000.00"])

        gcode_functions.move_to(x=1.0, y=2.0)
        self.assertEqual(gcode_sequences._travel_horizontal_to(1.0, 2.0, None), [])

        gcode_functions.reset_position()
        self.assertEqual(gcode_functions.move_relative(delta_z=5.0), "G1 X0.000 Y0.000 Z5.000")
        self.assertEqual(gcode_functions.get_position(), (0.0, 0.0, 5.0))

    def test_press_uses_dispense_semantics(self):
        self.assertEqual(gcode_functions.press_vol(1000.0, speed=1.5), "G1 E16.000 F90.00")

    def test_plate_instantiation_requires_safe_z_above_container_height(self):
        original_safe_z = gcode_functions.get_safe_plane_z()
        try:
            gcode_functions.set_safe_plane_z(10.0)
            with self.assertRaisesRegex(ValueError, "Safe plane Z"):
                Beaker(
                    {
                        "name": "Test Beaker",
                        "description": "Test beaker",
                        "build_plate_dimensions_mm": {"x": 100.0, "y": 100.0},
                        "grid_dimensions": {"rows": 1, "columns": 1},
                        "spacing_mm": {"x": 10.0, "y": 10.0},
                        "offset_mm": {"x": 5.0, "y": 5.0},
                        "container_height_mm": 10.0,
                        "pipette_working_height_mm": 4.0,
                        "well_diameter_mm": 10.0,
                        "well_depth_mm": 20.0,
                        "top_clearance_mm": 2.0,
                    }
                )
        finally:
            gcode_functions.set_safe_plane_z(original_safe_z)

    def test_initialize_program_emits_absolute_positioning_and_e_feedrate(self):
        gcode_functions.set_tip_picked_up(False)
        init = gcode_functions.initialize_program(safe_z=20.0, feedrate=100.0)
        self.assertIn("G28", init)
        self.assertIn("G90", init)
        self.assertIn("G92 A0.000", init)
        self.assertIn("M83", init)
        self.assertIn("G1 Z20.000", init)
        self.assertIn("G1 E0.000 F300.00", init)
        self.assertTrue(gcode_functions.is_tip_picked_up())

    def test_tip_ejector_motion_tracks_a_axis_position(self):
        gcode_functions.set_a_current_position_as_home()
        self.assertEqual(gcode_functions.move_tip_ejector_to(5.0, speed=20.0), "G1 A5.000 F1200.00")
        self.assertEqual(gcode_functions.get_tip_ejector_position(), 5.0)
        self.assertEqual(gcode_functions.move_tip_ejector_relative(2.5, speed=10.0), "G1 A7.500 F600.00")
        self.assertEqual(gcode_functions.get_tip_ejector_position(), 7.5)

    def test_pick_up_new_tip_gcode(self):
        tip_box = self._build_tip_box()
        gcode_functions.set_tip_picked_up(False)
        gcode_functions.reset_position()
        gcode_functions.set_fast_feedrate(100.0)
        gcode_functions.set_slow_feedrate(25.0)

        x, y, z = tip_box.get_tip_position(0, 0)
        commands = tip_box.pick_up_new_tip(safe_z=80.0)
        self.assertEqual(
            commands.splitlines(),
            [
                "G1 Z80.000 F6000.00",
                f"G1 X{x:.3f} Y{y:.3f} F6000.00",
                f"G1 Z{(z + tip_box.tip_insertion_clearance_mm + tip_box.tip_clearance_mm):.3f} F6000.00",
                f"G1 Z{z:.3f} F1500.00",
                "G1 Z80.000 F6000.00",
            ],
        )
        self.assertEqual(tip_box.get_current_tip(), (0, 0))
        self.assertTrue(tip_box.is_tip_used(0, 0))
        self.assertTrue(gcode_functions.is_tip_picked_up())
        self.assertTrue(tip_box.has_tip_installed())

    def test_auto_swap_tip_ejects_then_picks_next_unused_tip(self):
        tip_box = self._build_tip_box()
        gcode_functions.set_tip_picked_up(False)
        tip_box.pick_up_tip(0, 0)

        gcode_functions.reset_position()
        gcode_functions.set_a_current_position_as_home()
        gcode_functions.set_fast_feedrate(100.0)
        gcode_functions.set_slow_feedrate(25.0)
        gcode_functions.set_tip_eject_position_mm(11.0, 22.0)
        gcode_functions.set_tip_ejector_travel_mm(4.0)
        gcode_functions.set_tip_ejector_feedrate(10.0)

        pickup_x, pickup_y, pickup_z = tip_box.get_tip_position(0, 1)
        commands = tip_box.auto_swap_tip(
            fast_feedrate=100.0,
            slow_feedrate=25.0,
            travel_feedrate=100.0,
            safe_z=80.0,
        )
        self.assertEqual(
            commands.splitlines(),
            [
                "G1 Z80.000 F6000.00",
                "G1 X11.000 Y22.000 F6000.00",
                "G1 A-4.000 F600.00",
                "G1 A0.000 F600.00",
                f"G1 X{pickup_x:.3f} Y{pickup_y:.3f} F6000.00",
                f"G1 Z{(pickup_z + tip_box.tip_insertion_clearance_mm + tip_box.tip_clearance_mm):.3f} F6000.00",
                f"G1 Z{pickup_z:.3f} F1500.00",
                "G1 Z80.000 F6000.00",
            ],
        )
        self.assertEqual(tip_box.get_current_tip(), (0, 1))
        self.assertTrue(tip_box.is_tip_used(0, 0))
        self.assertTrue(tip_box.is_tip_used(0, 1))
        self.assertTrue(gcode_functions.is_tip_picked_up())

    def test_eject_tip_sequence_uses_safe_z_and_configured_eject_position(self):
        gcode_functions.reset_position(z=2.0)
        gcode_functions.set_tip_picked_up(True)
        gcode_functions.set_safe_plane_z(20.0)
        gcode_functions.set_fast_feedrate(100.0)
        gcode_functions.set_tip_eject_position_mm(11.0, 22.0)
        gcode_functions.set_tip_ejector_travel_mm(4.0)
        gcode_functions.set_tip_ejector_feedrate(10.0)
        gcode_functions.set_a_current_position_as_home()

        commands = gcode_sequences.eject_tip()
        self.assertEqual(
            commands.splitlines(),
            [
                "G1 Z20.000 F6000.00",
                "G1 X11.000 Y22.000 F6000.00",
                "G1 A-4.000 F600.00",
                "G1 A0.000 F600.00",
            ],
        )
        self.assertFalse(gcode_functions.is_tip_picked_up())

    def test_tip_box_has_tip_installed_reflects_global_tip_state(self):
        tip_box = self._build_tip_box()
        gcode_functions.set_tip_picked_up(False)
        self.assertFalse(tip_box.has_tip_installed())
        gcode_functions.set_tip_picked_up(True)
        self.assertTrue(tip_box.has_tip_installed())

    def test_tip_box_reverse_row_input_maps_to_opposite_row(self):
        tip_box = self._build_tip_box()
        last_row = tip_box.get_row_count() - 1

        flipped_x, flipped_y = tip_box.get_tip_center_xy(0, 0, reverse_row_input=True)
        normal_x, normal_y = tip_box.get_tip_center_xy(last_row, 0)
        self.assertEqual((flipped_x, flipped_y), (normal_x, normal_y))

        tip_box.mark_tip_used(0, 0, reverse_row_input=True)
        self.assertTrue(tip_box.is_tip_used(last_row, 0))
        tip_box.mark_tip_unused(0, 0, reverse_row_input=True)
        self.assertFalse(tip_box.is_tip_used(last_row, 0))

    def test_tip_box_default_reverse_row_input_applies_when_flag_omitted(self):
        config_path = Path(__file__).resolve().parents[1] / "equipment" / "generic_tip_box_config.json"
        tip_box = StandardTipBox.from_config(config_path, default_reverse_row_input=True)
        last_row = tip_box.get_row_count() - 1

        default_x, default_y = tip_box.get_tip_center_xy(0, 0)
        flipped_x, flipped_y = tip_box.get_tip_center_xy(last_row, 0, reverse_row_input=False)
        self.assertEqual((default_x, default_y), (flipped_x, flipped_y))

    def test_virtual_master_tip_box_picks_first_available_across_boxes(self):
        tip_box_a = self._build_tip_box_at_origin((0.0, 0.0, 0.0))
        tip_box_b = self._build_tip_box_at_origin((100.0, 0.0, 0.0))
        master = VirtualMasterTipBox([tip_box_a, tip_box_b])

        for row in range(tip_box_a.get_row_count()):
            for col in range(tip_box_a.get_col_count()):
                tip_box_a.mark_tip_used(row, col)

        gcode_functions.set_tip_picked_up(False)
        gcode_functions.reset_position()
        gcode_functions.set_fast_feedrate(100.0)
        gcode_functions.set_slow_feedrate(25.0)

        x, y, z = tip_box_b.get_tip_position(0, 0)
        commands = master.pick_up_new_tip(safe_z=80.0)
        self.assertEqual(
            commands.splitlines(),
            [
                "G1 Z80.000 F6000.00",
                f"G1 X{x:.3f} Y{y:.3f} F6000.00",
                f"G1 Z{(z + tip_box_b.tip_insertion_clearance_mm + tip_box_b.tip_clearance_mm):.3f} F6000.00",
                f"G1 Z{z:.3f} F1500.00",
                "G1 Z80.000 F6000.00",
            ],
        )
        self.assertEqual(master.get_current_tip(), (1, 0, 0))

    def test_virtual_master_tip_box_auto_swap_ejects_then_picks_next_across_boxes(self):
        tip_box_a = self._build_tip_box_at_origin((0.0, 0.0, 0.0))
        tip_box_b = self._build_tip_box_at_origin((100.0, 0.0, 0.0))
        master = VirtualMasterTipBox([tip_box_a, tip_box_b])

        tip_box_a.pick_up_tip(0, 0)
        for row in range(tip_box_a.get_row_count()):
            for col in range(tip_box_a.get_col_count()):
                if (row, col) != (0, 0):
                    tip_box_a.mark_tip_used(row, col)

        gcode_functions.reset_position()
        gcode_functions.set_a_current_position_as_home()
        gcode_functions.set_fast_feedrate(100.0)
        gcode_functions.set_slow_feedrate(25.0)
        gcode_functions.set_tip_eject_position_mm(11.0, 22.0)
        gcode_functions.set_tip_ejector_travel_mm(4.0)
        gcode_functions.set_tip_ejector_feedrate(10.0)

        pickup_x, pickup_y, pickup_z = tip_box_b.get_tip_position(0, 0)
        commands = master.auto_swap_tip(
            fast_feedrate=100.0,
            slow_feedrate=25.0,
            travel_feedrate=100.0,
            safe_z=80.0,
        )
        self.assertEqual(
            commands.splitlines(),
            [
                "G1 Z80.000 F6000.00",
                "G1 X11.000 Y22.000 F6000.00",
                "G1 A-4.000 F600.00",
                "G1 A0.000 F600.00",
                f"G1 X{pickup_x:.3f} Y{pickup_y:.3f} F6000.00",
                f"G1 Z{(pickup_z + tip_box_b.tip_insertion_clearance_mm + tip_box_b.tip_clearance_mm):.3f} F6000.00",
                f"G1 Z{pickup_z:.3f} F1500.00",
                "G1 Z80.000 F6000.00",
            ],
        )
        self.assertEqual(master.get_current_tip(), (1, 0, 0))
        self.assertIsNone(tip_box_a.get_current_tip())
        self.assertTrue(gcode_functions.is_tip_picked_up())

    def test_beaker_swirl_uses_configured_radius(self):
        beaker = Beaker(
            {
                "name": "Test Beaker",
                "description": "Test beaker",
                "build_plate_dimensions_mm": {"x": 100.0, "y": 100.0},
                "grid_dimensions": {"rows": 1, "columns": 1},
                "spacing_mm": {"x": 10.0, "y": 10.0},
                "offset_mm": {"x": 5.0, "y": 5.0},
                "container_height_mm": 10.0,
                "pipette_working_height_mm": 4.0,
                "well_diameter_mm": 10.0,
                "well_depth_mm": 20.0,
                "top_clearance_mm": 2.0,
                "swirl_radius_mm": 20.0,
            }
        )
        commands = beaker.swirl((0, 0), swirls=2, speed=1.5, feedrate=100.0, safe_z=20.0)
        x, y = beaker.get_well_center_xy(0, 0)
        self.assertIn(f"G1 X{(x + beaker.swirl_radius_mm):.3f} Y{y:.3f} F6000.00", commands)

    def test_plate_reverse_row_input_maps_to_opposite_row(self):
        beaker = Beaker(
            {
                "name": "Test Beaker",
                "description": "Test beaker",
                "container_dimensions_mm": {"x": 100.0, "y": 100.0, "z": 10.0},
                "grid_dimensions": {"rows": 8, "columns": 12},
                "spacing_mm": {"x": 10.0, "y": 10.0},
                "offset_mm": {"x": 5.0, "y": 5.0},
                "pipette_working_height_mm": 4.0,
                "well_diameter_mm": 10.0,
                "well_depth_mm": 20.0,
                "top_clearance_mm": 2.0,
                "swirl_radius_mm": 20.0,
            }
        )
        last_row = beaker.get_row_count() - 1
        flipped_x, flipped_y = beaker.get_well_center_xy(0, 0, reverse_row_input=True)
        normal_x, normal_y = beaker.get_well_center_xy(last_row, 0)
        self.assertEqual((flipped_x, flipped_y), (normal_x, normal_y))

    def test_plate_default_reverse_row_input_applies_when_flag_omitted(self):
        beaker = Beaker(
            {
                "name": "Test Beaker",
                "description": "Test beaker",
                "container_dimensions_mm": {"x": 100.0, "y": 100.0, "z": 10.0},
                "grid_dimensions": {"rows": 8, "columns": 12},
                "spacing_mm": {"x": 10.0, "y": 10.0},
                "offset_mm": {"x": 5.0, "y": 5.0},
                "pipette_working_height_mm": 4.0,
                "well_diameter_mm": 10.0,
                "well_depth_mm": 20.0,
                "top_clearance_mm": 2.0,
                "swirl_radius_mm": 20.0,
            },
            default_reverse_row_input=True,
        )
        last_row = beaker.get_row_count() - 1
        default_x, default_y = beaker.get_well_center_xy(0, 0)
        non_reversed_x, non_reversed_y = beaker.get_well_center_xy(last_row, 0, reverse_row_input=False)
        self.assertEqual((default_x, default_y), (non_reversed_x, non_reversed_y))

    def test_approach_uses_fast_for_upward_and_slow_for_downward(self):
        gcode_functions.reset_position()
        gcode_functions.set_fast_feedrate(100.0)
        gcode_functions.set_slow_feedrate(25.0)
        commands = gcode_sequences._approach_equipment(1.0, 2.0, 3.0, 20.0, None, slow_zone_top_z=10.0)
        self.assertEqual(
            commands,
            [
                "G1 Z20.000 F6000.00",
                "G1 X1.000 Y2.000 F6000.00",
                "G1 Z10.000 F6000.00",
                "G1 Z3.000 F1500.00",
            ],
        )

    def test_dispense_sequence_releases_before_retracting(self):
        gcode_functions.reset_position()
        gcode_functions.set_tip_picked_up(True)
        gcode_functions.set_fast_feedrate(100.0)
        gcode_functions.set_slow_feedrate(25.0)
        commands = gcode_sequences.dispense_at_position(
            1.0,
            2.0,
            3.0,
            volume=100.0,
            speed=1.5,
            safe_z=20.0,
            press_extra=False,
        )
        self.assertEqual(
            commands.splitlines(),
            [
                "G1 Z20.000 F6000.00",
                "G1 X1.000 Y2.000 F6000.00",
                "G1 Z3.000 F1500.00",
                "G1 E1.600 F90.00",
                "G1 Z20.000 F6000.00",
                "G1 E-1.600 F90.00",
            ],
        )

    def test_dispense_sequence_adds_extra_press_when_enabled(self):
        gcode_functions.reset_position()
        gcode_functions.set_tip_picked_up(True)
        gcode_functions.set_fast_feedrate(100.0)
        gcode_functions.set_slow_feedrate(25.0)
        commands = gcode_sequences.dispense_at_position(
            1.0,
            2.0,
            3.0,
            volume=100.0,
            speed=1.5,
            safe_z=20.0,
        )
        self.assertEqual(
            commands.splitlines(),
            [
                "G1 Z20.000 F6000.00",
                "G1 X1.000 Y2.000 F6000.00",
                "G1 Z3.000 F1500.00",
                "G1 E1.600 F90.00",
                "G1 E2.000 F90.00",
                "G1 Z20.000 F6000.00",
                "G1 E-1.600 F90.00",
                "G1 E-2.000 F90.00",
            ],
        )

    def test_aspirate_sequence_uses_unpress_at_target(self):
        gcode_functions.reset_position()
        gcode_functions.set_tip_picked_up(True)
        gcode_functions.set_fast_feedrate(100.0)
        gcode_functions.set_slow_feedrate(25.0)
        commands = gcode_sequences.aspirate_at_position(
            1.0,
            2.0,
            3.0,
            volume=100.0,
            speed=1.5,
            safe_z=20.0,
        )
        self.assertEqual(
            commands.splitlines(),
            [
                "G1 Z20.000 F6000.00",
                "G1 X1.000 Y2.000 F6000.00",
                "G1 E1.600 F90.00",
                "G1 Z3.000 F1500.00",
                "G1 E-1.600 F90.00",
                "G1 Z20.000 F6000.00",
            ],
        )

    def test_dispense_requires_tip_presence(self):
        gcode_functions.reset_position()
        gcode_functions.set_tip_picked_up(False)
        with self.assertRaisesRegex(RuntimeError, "tip installed"):
            gcode_sequences.dispense_at_position(
                1.0,
                2.0,
                3.0,
                volume=100.0,
                speed=1.5,
                safe_z=20.0,
            )

    def test_aspirate_requires_tip_presence(self):
        gcode_functions.reset_position()
        gcode_functions.set_tip_picked_up(False)
        with self.assertRaisesRegex(RuntimeError, "tip installed"):
            gcode_sequences.aspirate_at_position(
                1.0,
                2.0,
                3.0,
                volume=100.0,
                speed=1.5,
                safe_z=20.0,
            )


if __name__ == "__main__":
    unittest.main()
