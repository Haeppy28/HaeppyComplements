"""Public types for per-branch paging. Offsets are zero-based."""
from dataclasses import dataclass, field
from enum import Enum
from math import isfinite
from typing import Optional


def _positive(value):
    return type(value) is int and value > 0


class TreeLoadState(str, Enum):
    UNLOADED = "unloaded"
    LOADING = "loading"
    PARTIAL = "partial"
    LOADED = "loaded"
    ERROR = "error"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class TreeCacheConfig:
    enabled: bool = False
    max_blocks: int = 20
    ttl_seconds: Optional[float] = 300
    invalidate_on_filter: bool = True
    invalidate_on_sort: bool = True
    invalidate_on_search: bool = True

    def __post_init__(self):
        if not _positive(self.max_blocks) or (self.ttl_seconds is not None and
                (not isfinite(self.ttl_seconds) or self.ttl_seconds < 0)):
            raise ValueError("Configuración de caché inválida")


@dataclass(frozen=True)
class TreeMemoryConfig:
    max_loaded_nodes: Optional[int] = None
    max_memory_mb: Optional[float] = None
    release_collapsed_first: bool = True
    protect_selected: bool = True
    protect_expanded: bool = True
    protect_changes: bool = True

    def __post_init__(self):
        if self.max_loaded_nodes is not None and not _positive(self.max_loaded_nodes):
            raise ValueError("max_loaded_nodes")
        if self.max_memory_mb is not None and (not isfinite(self.max_memory_mb) or self.max_memory_mb<=0):
            raise ValueError("max_memory_mb")


@dataclass(frozen=True)
class TreeLazyConfig:
    enabled: bool = False
    block_size: int = 100
    load_on_expand: bool = True
    auto_load: bool = False
    prefetch_threshold: int = 10
    max_concurrent_requests: int = 4
    cancel_on_collapse: bool = True
    release_on_collapse: bool = False
    remote_search: bool = False
    remote_filters: bool = False
    remote_sort: bool = False
    protect_changes: bool = True
    request_timeout: float = 30
    cache: TreeCacheConfig = field(default_factory=TreeCacheConfig)
    memory: TreeMemoryConfig = field(default_factory=TreeMemoryConfig)

    def __post_init__(self):
        if not _positive(self.block_size) or not _positive(self.max_concurrent_requests):
            raise ValueError("Tamaño o concurrencia inválidos")
        if type(self.prefetch_threshold) is not int or self.prefetch_threshold < 0:
            raise ValueError("prefetch_threshold")
        if not isfinite(self.request_timeout) or self.request_timeout <= 0:
            raise ValueError("request_timeout")
        if not isinstance(self.cache, TreeCacheConfig) or not isinstance(self.memory, TreeMemoryConfig):
            raise TypeError("cache / memory")
        for cfg in (self,self.cache,self.memory):
            for name, spec in cfg.__dataclass_fields__.items():
                if isinstance(spec.default,bool) and type(getattr(cfg,name)) is not bool:
                    raise TypeError(name)


@dataclass(frozen=True)
class TreeLoadRequest:
    request_id: str
    parent_id: Optional[str]
    offset: int
    limit: int
    search: str = ""
    filters: dict = field(default_factory=dict)
    sort: Optional[tuple] = None
    generation: int = 0
    purpose: str = "load"


@dataclass
class TreeLoadResult:
    nodes: list
    total: Optional[int] = None
    has_more: Optional[bool] = None
    aggregates: dict = field(default_factory=dict)
    metadata: dict = field(default_factory=dict)


@dataclass(frozen=True)
class TreeBranchInfo:
    parent_id: Optional[str]
    state: TreeLoadState
    loaded: int
    total: Optional[int]
    has_more: bool
    error: str = ""
