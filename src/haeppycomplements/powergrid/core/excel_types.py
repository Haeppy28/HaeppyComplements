"""Public Excel options. Importing PowerGrid does not require openpyxl."""
from dataclasses import dataclass
import re


@dataclass(frozen=True)
class ExcelExportConfig:
    scope: str = "current"
    include_multilevel_headers: bool = True
    include_conditional_formatting: bool = True
    include_groups: bool = True
    include_subtotals: bool = True
    include_summary: bool = True
    freeze_headers: bool = True
    freeze_columns: bool = True
    use_theme: bool = True
    sheet_name: str = "Export"
    open_file: bool = True
    block_size: int = 1000
    value_mode: str = "typed"

    def __post_init__(self):
        if self.value_mode not in ("typed", "display", "raw"):
            raise ValueError("Invalid Excel value_mode")
        if self.scope not in ("current", "loaded", "filtered"):
            raise ValueError("Invalid Excel scope")
        if (not self.sheet_name.strip() or len(self.sheet_name) > 31
                or re.search(r"[\\/:*?\[\]\x00-\x1f]", self.sheet_name)
                or self.sheet_name.startswith("'") or self.sheet_name.endswith("'")):
            raise ValueError("Invalid Excel sheet name")
        if type(self.block_size) is not int or self.block_size < 1:
            raise ValueError("Invalid Excel block size")
        for name, value in vars(self).items():
            if name not in ("scope", "sheet_name", "block_size", "value_mode") and type(value) is not bool:
                raise TypeError(name)


# Positional calls made before PG-08 keep their original flat worksheet.
LEGACY = ExcelExportConfig(include_groups=False, include_multilevel_headers=False,
                           include_summary=False, include_conditional_formatting=False,
                           freeze_columns=False)
