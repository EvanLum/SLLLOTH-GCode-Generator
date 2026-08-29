import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_DIR = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from equipment import Beaker
from Generator import Generator

path = "transfer_10ml.gcode"


def _resolve_output_path(output_file: str | Path) -> Path:
    candidate = Path(output_file)
    if candidate.is_absolute() or candidate.parent != Path("."):
        return candidate
    return SCRIPT_DIR / candidate


def main() -> None:
    beaker_config = PROJECT_ROOT / "equipment" / "beaker100.json"

    # Create the source beaker at the origin of the machine.
    source_beaker = Beaker.from_config(beaker_config, origin=(0.0, 0.0, 0.0))
    # Create the destination beaker shifted by 120 mm on X so it is separate.
    destination_beaker = Beaker.from_config(beaker_config, origin=(120.0, 0.0, 0.0))

    # Use 100 uL for the small incremental transfers.
    source_volume_ul = 100.0
    # Use 1000 uL for the larger full-pipette transfers.
    full_pipette_volume_ul = 1000.0

    # The beaker methods work with well indices; use the central well (0,0).
    well = (0, 0)

    # Write the generated G-code to this file.
    output_file = _resolve_output_path(path)

    # Create the generator, which reads the settings from config.json.
    with Generator(config=str(PROJECT_ROOT / "config.json"), output_file=str(output_file)) as generator:
        # Perform 50 aspirate/dispense moves of 0.1 mL each using the Beaker API.
        for _ in range(50):
            generator.add_command(source_beaker.aspirate_well, well, source_volume_ul)
            generator.add_command(destination_beaker.dispense_well, well, source_volume_ul)

        # Perform 5 aspirate/dispense moves of 1.0 mL each using the Beaker API.
        for _ in range(5):
            generator.add_command(source_beaker.aspirate_well, well, full_pipette_volume_ul)
            generator.add_command(destination_beaker.dispense_well,well, full_pipette_volume_ul)

    # Print the output file path so the user knows where the G-code was saved.
    print(f"G-code written to {output_file.resolve()}")


if __name__ == "__main__":
    # Run the main function when this script is executed directly.
    main()
