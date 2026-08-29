import unittest

from support import gcode_functions


class FeedrateConversionTests(unittest.TestCase):
    def test_motion_feedrate_is_emitted_in_mm_per_min(self):
        gcode_functions.set_fast_feedrate(100.0)
        self.assertEqual(gcode_functions.move_to(z=10.0, feedrate=100.0), "G1 Z10.000 F6000.00")
        self.assertFalse(hasattr(gcode_functions, "move_vertical"))

    def test_pipette_actuator_feedrate_is_emitted_in_mm_per_min(self):
        gcode_functions.set_pipette_actuator_feedrate(1.5)
        gcode_functions.set_pipette_size_ul(1000.0)
        gcode_functions.set_pipette_button_press_mm(16.0)
        self.assertEqual(gcode_functions.press_vol(100.0), "G1 E1.600 F90.00")


if __name__ == "__main__":
    unittest.main()
