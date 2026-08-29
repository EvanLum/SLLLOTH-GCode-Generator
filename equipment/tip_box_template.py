"""Template for creating a new tip box equipment definition."""

from __future__ import annotations

from pathlib import Path

from equipment import StandardTipBox

# Change this filename if you rename the JSON config for your new tip box.
CONFIG_FILENAME = "tip_box_template_config.json"


class TipBoxTemplate(StandardTipBox):
    """A starter template for a new tip box equipment class."""

    @classmethod
    def default_config_path(cls) -> Path:
        # Keep this line unless your config file lives in another folder.
        return Path(__file__).with_name(CONFIG_FILENAME)

    @classmethod
    def from_default_config(
        cls,
        origin: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> "TipBoxTemplate":
        config_path = cls.default_config_path()
        return cls.from_config(config_path, origin)


if __name__ == "__main__":
    tip_box = TipBoxTemplate.from_default_config()
    print(tip_box.summary())
