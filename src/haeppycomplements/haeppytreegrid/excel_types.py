"""Excel options without an import-time dependency on openpyxl."""
from dataclasses import dataclass
from ..powergrid import ExcelExportConfig


@dataclass(frozen=True)
class TreeExcelExportConfig:
    scope: str = "tree"
    value_mode: str = "typed"
    include_multilevel_headers: bool = True
    include_conditional_formatting: bool = True
    include_progress_bars: bool = True
    include_summary: bool = True
    include_formulas: bool = False
    include_path: bool = False
    path_headers: tuple = ()
    preserve_expansion: bool = True
    freeze_headers: bool = True
    freeze_columns: bool = True
    use_theme: bool = True
    sheet_name: str = "Export"
    open_file: bool = True
    block_size: int = 1000

    data_source: str = "loaded"

    def __post_init__(self):
        if self.data_source not in ("loaded","provider"):
            raise ValueError("Origen de datos inválido")
        if self.scope not in ("tree", "visible", "leaves"):
            raise ValueError("Alcance de Excel inválido")
        ExcelExportConfig(value_mode=self.value_mode, sheet_name=self.sheet_name, block_size=self.block_size)
        if not isinstance(self.path_headers, (list,tuple)) or not all(
                isinstance(v,str) and v.strip() for v in self.path_headers):
            raise ValueError("Se requiere una secuencia de títulos de ruta")
        object.__setattr__(self, "path_headers", tuple(self.path_headers))
        for name, field in self.__dataclass_fields__.items():
            if isinstance(field.default, bool) and type(getattr(self,name)) is not bool:
                raise TypeError(name)
