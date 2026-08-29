"""Template for creating new G-code programs.

Copy this file and rename it for your protocol, then replace the placeholder
workflow with your own aspirate/dispense logic.
"""

from pathlib import Path

from equipment import Beaker, StandardPlate, StandardTipBox
from Generator import Generator

#IMPORTANT: Update the output file name to avoid overwriting existing G-code files.
path = "96-well_test.gcode"


def build_program(output_file: str | Path = path) -> Path:
    """Build a G-code program for a specific workflow."""

    # IMPORTANT: Update the output file name to avoid overwriting existing G-code files.
    output_path = Path(output_file)

    # IMPORTANT: Update the config file name if you have a different configuration.
    config = "config.json"

    # Create the equipment objects you will use in the protocol.
    # Adjust the origin values to place objects where you want them in XY.
    # Example config file paths (uncomment and adjust as needed):
    beaker_config = Path(__file__).with_name("equipment") / "beaker100.json"
    tip_box_config = Path(__file__).with_name("equipment") / "generic_tip_box_config.json"
    plate_config = Path(__file__).with_name("equipment") / "96_well_plate.json"

    # Example instantiations (commented out; uncomment and adjust as needed):

    plate = StandardPlate.from_config(plate_config, origin=(120.0, 20.0, 0.0))
    beaker = Beaker.from_config(beaker_config, origin=(0.0, 0.0, 0.0))
    # tip_box = StandardTipBox.from_config(tip_box_config, origin=(0.0, 0.0, 0.0))
    # plate = StandardPlate.from_config(plate_config, origin=(0.0, 0.0, 0.0))

    # Define user variables for the workflow.
    # Example placeholders (commented out; replace with your own values):
    # well = (0, 0)
    # volume_ul = 100.0

    # Uncomment and assign actual objects/values below before building the protocol.

    # Create the generator, which loads settings from config.json.
    with Generator(config=config, output_file=str(output_path)) as generator:
              #   
        
        for row in range(0, plate.get_row_count()):
            for col in range(0, plate.get_col_count()):
                generator.add_command(beaker.aspirate_well, (0, 0), 100.0)
                generator.add_command(plate.dispense_well, (row, col), 100.0)

        pass

    return output_path


def main() -> None:
    output_path = build_program(path)
    print(f"G-code written to {output_path.resolve()}")


if __name__ == "__main__":
    main()
