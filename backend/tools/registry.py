"""Tool registry: map tool name to LangChain BaseTool instance."""

from typing import Any

_REGISTRY: dict[str, Any] = {}
_LOADED = False


def _register_all() -> None:
    global _LOADED
    if _LOADED:
        return
    from tools.web_search import WebSearchTool
    from tools.code_interpreter import CodeInterpreterTool
    from tools.file_reader import FileReaderTool
    from tools.http_request import HttpRequestTool
    from tools.sql_executor import SqlExecutorTool
    from tools.email_calendar import EmailCalendarTool
    register("web_search", WebSearchTool())
    register("code_interpreter", CodeInterpreterTool())
    register("file_reader", FileReaderTool())
    register("http_request", HttpRequestTool())
    register("sql_executor", SqlExecutorTool())
    register("email_calendar", EmailCalendarTool())
    _LOADED = True


def register(name: str, tool: Any) -> None:
    _REGISTRY[name] = tool


def get(name: str) -> Any | None:
    _register_all()
    return _REGISTRY.get(name)


def get_many(names: list[str]) -> list[Any]:
    _register_all()
    return [_REGISTRY[n] for n in names if n in _REGISTRY]
