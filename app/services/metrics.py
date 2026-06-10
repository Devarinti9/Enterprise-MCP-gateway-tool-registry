from __future__ import annotations

from collections import Counter
from threading import Lock


class Metrics:
    def __init__(self) -> None:
        self._lock = Lock()
        self._counters: Counter[tuple[str, str]] = Counter()

    def record_tool_call(self, tool_name: str, outcome: str) -> None:
        with self._lock:
            self._counters[(tool_name, outcome)] += 1

    def render_prometheus(self) -> str:
        lines = [
            "# HELP mcp_gateway_tool_calls_total Total tool execution attempts.",
            "# TYPE mcp_gateway_tool_calls_total counter",
        ]
        with self._lock:
            for (tool_name, outcome), value in sorted(self._counters.items()):
                lines.append(f'mcp_gateway_tool_calls_total{{tool_name="{tool_name}",outcome="{outcome}"}} {value}')
        return "\n".join(lines) + "\n"


metrics = Metrics()
