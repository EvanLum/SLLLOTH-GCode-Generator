"""Template for creating a new plate-like equipment definition."""

from __future__ import annotations

from pathlib import Path

from equipment import StandardPlate

# Change this filename if you rename the JSON config for your new plate.
CONFIG_FILENAME = "plate_template_config.json"


class PlateTemplate(StandardPlate):
    """A starter template for a new plate-like equipment class."""

    @classmethod
    def default_config_path(cls) -> Path:
        # Keep this line unless your config file lives in another folder.
        return Path(__file__).with_name(CONFIG_FILENAME)

    @classmethod
    def from_default_config(
        cls,
        origin: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> "PlateTemplate":
        config_path = cls.default_config_path()
        return cls.from_config(config_path, origin)


if __name__ == "__main__":
    plate = PlateTemplate.from_default_config()
    print(plate.summary())
