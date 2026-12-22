"""Public paging contract. Pages start at 1, offsets at 0."""
from dataclasses import dataclass, field
from math import isfinite
from typing import Any, Mapping, Optional, Sequence, Tuple


@dataclass(frozen=True)
class PageCacheConfig:
    enabled: bool = False
    max_pages: int = 5
    ttl_seconds: Optional[float] = None
    invalidate_on_filter: bool = True
    invalidate_on_sort: bool = True
    invalidate_on_page_size: bool = True

    def __post_init__(self):
        flags = (self.enabled, self.invalidate_on_filter, self.invalidate_on_sort, self.invalidate_on_page_size)
        if any(type(flag) is not bool for flag in flags):
            raise ValueError("Expected boolean cache flags")
        if type(self.max_pages) is not int or self.max_pages <= 0:
            raise ValueError("max_pages must be positive")
        if self.ttl_seconds is not None and (not isfinite(self.ttl_seconds) or self.ttl_seconds <= 0):
            raise ValueError("ttl_seconds must be positive")


@dataclass(frozen=True)
class PagingConfig:
    mode: str = "none"
    source: str = "local"
    page_size: int = 50
    page_sizes: Tuple[int, ...] = (10, 25, 50, 100)
    show_navigation: bool = True
    show_page_size: bool = True
    show_record_count: bool = True
    show_page_input: bool = True
    show_loading: bool = True
    show_errors: bool = True
    summary_scope: str = "current"
    load_threshold: int = 80
    auto_load: bool = False
    cache: Optional[PageCacheConfig] = None
    context: str = ""

    def __post_init__(self):
        flags = (self.show_navigation, self.show_page_size, self.show_record_count,
                 self.show_page_input, self.show_loading, self.show_errors, self.auto_load)
        if any(type(flag) is not bool for flag in flags):
            raise ValueError("Expected boolean paging flags")
        if self.mode not in ("none", "paged", "infinite", "load_more"):
            raise ValueError("Invalid paging mode")
        if self.source not in ("local", "external") or self.summary_scope not in ("current", "filtered"):
            raise ValueError("Invalid source or summary scope")
        sizes = tuple(self.page_sizes)
        if not sizes or any(type(i) is not int or i <= 0 for i in sizes + (self.page_size,)):
            raise ValueError("Page sizes must be positive integers")
        object.__setattr__(self, "page_sizes", tuple(dict.fromkeys(sizes)))
        if type(self.load_threshold) is not int or self.load_threshold < 0:
            raise ValueError("Invalid load_threshold")
        if self.cache is not None and not isinstance(self.cache, PageCacheConfig):
            raise ValueError("Expected PageCacheConfig")
        if not isinstance(self.context, str):
            raise ValueError("context must be a string")


@dataclass(frozen=True)
class PageFilter:
    column: str
    operator: str
    text: str = ""
    values: Optional[Tuple[str, ...]] = None
    checkbox: Optional[bool] = None


@dataclass(frozen=True)
class PageSort:
    column: str
    order: str


@dataclass(frozen=True)
class PageRequest:
    request_id: int
    page: int
    page_size: int
    offset: int
    limit: int
    filters: Tuple[PageFilter, ...]
    sort: Optional[PageSort]
    grouping: Tuple[str, ...]
    summaries: Mapping[str, str]
    reason: str
    context: str = ""
    group_operations: Tuple[Mapping[str, Any], ...] = ()
    filter_column: Optional[str] = None


@dataclass(frozen=True)
class PageResult:
    request_id: int
    rows: Sequence[Any]
    total_rows: Optional[int] = None
    has_more: Optional[bool] = None
    summaries: Mapping[str, Any] = field(default_factory=dict)
    group_summaries: Mapping[tuple, Mapping[str, Any]] = field(default_factory=dict)


@dataclass(frozen=True)
class PageError:
    request_id: int
    message: str
    detail: Any = None


@dataclass(frozen=True)
class PageInfo:
    page: int
    page_size: int
    total_rows: Optional[int]
    total_pages: Optional[int]
    loaded_rows: int
    has_more: bool
    loading: bool
    mode: str
    error: Optional[PageError] = None
