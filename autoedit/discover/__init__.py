"""Pluggable, read-only device and tool discovery.

Standard protocols run first. Brand adapters are optional plugins and never
required for the core pipeline.
"""

from __future__ import annotations

from .run import discover, format_report

__all__ = ["discover", "format_report"]
