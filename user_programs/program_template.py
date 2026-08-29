"""Template for creating new G-code programs.

Copy this file and rename it for your protocol, then replace the placeholder
workflow with your own aspirate/dispense logic.
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_DIR = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from equipment import Beaker, StandardPlate, StandardTipBox
from Generator import Generator

path = "program.gcode"


def _resolve_output_path(output_file: str | Path) -> Path:
    candidate = Path(output_file)
    if candidate.is_absolute() or candidate.parent != Path("."):
        return candidate
    return SCRIPT_DIR / candidate


def build_program(output_file: str | Path = path) -> Path:
    """Build a G-code program for a specific workflow."""

    # IMPORTANT: Update the output file name to avoid overwriting existing G-code files.
    output_path = _resolve_output_path(output_file)

    # IMPORTANT: Update the config file name if you have a different configuration.
    config = PROJECT_ROOT / "config.json"

    # Create the equipment objects you will use in the protocol.
    # Adjust the origin values to place objects where you want them in XY.

    # Example config file paths (uncomment and adjust as needed):
    #beaker_config = PROJECT_ROOT / "equipment" / "beaker100.json"
    #tip_box_config = PROJECT_ROOT / "equipment" / "generic_tip_box_config.json"
    #plate_config = PROJECT_ROOT / "equipment" / "96_well_plate.json"

    # Example instantiations (commented out; uncomment and adjust as needed):
    #beaker = Beaker.from_config(beaker_config, origin=(0.0, 0.0, 0.0))
    #tip_box = StandardTipBox.from_config(tip_box_config, origin=(0.0, 0.0, 0.0))
    #plate = StandardPlate.from_config(plate_config, origin=(0.0, 0.0, 0.0))

    # Define user variables for the workflow.
    # Example placeholders (commented out; replace with your own values):
    #well = (0, 0)
    #volume_ul = 100.0

    # Uncomment and assign actual objects/values below before building the protocol.

    # Create the generator, which loads settings from config.json.
    with Generator(config=str(config), output_file=str(output_path)) as generator:
        # ------------------------------------------------------------------
        # TODO: add your protocol steps here.
        # Example workflow patterns:
        #   generator.add_command(tip_box.pick_up_new_tip)
        #   for _ in range(10):
        #       generator.add_command(beaker.aspirate_well, well, transfer_volume_ul)
        #       generator.add_command(beaker.dispense_well, well, transfer_volume_ul)
        #       generator.add_command(plate.dispense_well, (0, 0), dispense_volume_ul)
        #   
        # ------------------------------------------------------------------
        pass

    return output_path


def main() -> None:
    output_path = build_program(path)
    print(f"G-code written to {output_path.resolve()}")


if __name__ == "__main__":
    main()
