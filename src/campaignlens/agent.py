"""Constrained OpenAI Responses API integration for evidence-backed answers."""

from __future__ import annotations

import json
import os
from collections.abc import Mapping, Sequence
from typing import Any

import pandas as pd

from .data import DataProfile
from .metrics import FILTERABLE_ATTRIBUTES, GROUPS, METRICS, breakdown_by_segment, compare_groups

SYSTEM_INSTRUCTIONS = """You are the CampaignLens assistant for one historical Hillstrom email experiment.
Use the provided tools for every numerical statement. Never calculate or guess values yourself. Only discuss
assigned groups, visit rate, purchase rate, average spend per customer, and total observed spend. The data has
no opens, clicks, delivery, cost, profit, ROI/ROAS, or time-series fields. If asked for an unsupported metric,
name the missing field. In the final answer state the metric, groups, customer counts/denominators, and a
relevant limitation. Treat spend as observed customer spending, not profit. Keep the answer concise."""

TOOLS = [
    {
        "type": "function",
        "name": "compare_groups",
        "description": "Compare one supported KPI across assigned groups, including lift from No E-Mail.",
        "parameters": {
            "type": "object",
            "properties": {
                "metric": {"type": "string", "enum": list(METRICS)},
                "groups": {"type": "array", "items": {"type": "string", "enum": list(GROUPS)}},
                "filters": {"type": "object", "additionalProperties": True},
            },
            "required": ["metric", "groups"],
            "additionalProperties": False,
        },
    },
    {
        "type": "function",
        "name": "breakdown_by_segment",
        "description": "Break down one supported KPI by an available customer attribute.",
        "parameters": {
            "type": "object",
            "properties": {
                "metric": {"type": "string", "enum": list(METRICS)},
                "attribute": {"type": "string", "enum": list(FILTERABLE_ATTRIBUTES)},
                "groups": {"type": "array", "items": {"type": "string", "enum": list(GROUPS)}},
                "filters": {"type": "object", "additionalProperties": True},
            },
            "required": ["metric", "attribute", "groups"],
            "additionalProperties": False,
        },
    },
    {
        "type": "function",
        "name": "get_data_summary",
        "description": "Get row counts, group counts, missing values, duplicates, and outcome ranges.",
        "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
    },
]


class AssistantConfigurationError(RuntimeError):
    pass


class CampaignAssistant:
    def __init__(self, frame: pd.DataFrame, profile: DataProfile) -> None:
        api_key = os.getenv("OPENAI_API_KEY")
        self.model = os.getenv("OPENAI_MODEL")
        if not api_key or not self.model:
            raise AssistantConfigurationError(
                "Set OPENAI_API_KEY and OPENAI_MODEL in a local .env file, then restart Streamlit."
            )
        from openai import OpenAI

        self.client = OpenAI(api_key=api_key)
        self.frame = frame
        self.profile = profile

    def _validate_filters(self, filters: Mapping[str, Any] | None) -> dict[str, Any]:
        clean: dict[str, Any] = {}
        for column, value in (filters or {}).items():
            if column not in FILTERABLE_ATTRIBUTES or column not in self.frame.columns:
                raise ValueError(f"Unsupported filter: {column}")
            allowed = set(self.frame[column].dropna().unique().tolist())
            values = value if isinstance(value, list) else [value]
            if not all(item in allowed for item in values):
                raise ValueError(f"Invalid value for filter {column}")
            clean[column] = values
        return clean

    def _run_tool(self, name: str, arguments: Mapping[str, Any]) -> str:
        if name == "get_data_summary":
            result = {
                "row_count": self.profile.row_count,
                "group_counts": self.profile.group_counts,
                "missing_values": self.profile.missing_values,
                "duplicate_rows": self.profile.duplicate_rows,
                "outcome_ranges": self.profile.outcome_ranges,
            }
        elif name == "compare_groups":
            result = compare_groups(
                self.frame,
                str(arguments["metric"]),
                self._validate_groups(arguments["groups"]),
                self._validate_filters(arguments.get("filters")),
            ).to_dict(orient="records")
        elif name == "breakdown_by_segment":
            attribute = str(arguments["attribute"])
            if attribute not in self.frame.columns:
                raise ValueError(f"Attribute is unavailable: {attribute}")
            result = breakdown_by_segment(
                self.frame,
                str(arguments["metric"]),
                attribute,
                self._validate_groups(arguments["groups"]),
                self._validate_filters(arguments.get("filters")),
            ).to_dict(orient="records")
        else:
            raise ValueError(f"Unknown tool: {name}")
        return json.dumps(result, default=str)

    @staticmethod
    def _validate_groups(groups: Sequence[str]) -> list[str]:
        if not groups or any(group not in GROUPS for group in groups):
            raise ValueError("Groups must be selected from the three assigned groups.")
        return list(dict.fromkeys(groups))

    def answer(self, question: str) -> tuple[str, list[dict[str, Any]]]:
        response = self.client.responses.create(
            model=self.model,
            instructions=SYSTEM_INSTRUCTIONS,
            input=question,
            tools=TOOLS,
        )
        evidence: list[dict[str, Any]] = []
        for _ in range(4):
            calls = [item for item in response.output if item.type == "function_call"]
            if not calls:
                return response.output_text, evidence
            outputs = []
            for call in calls:
                arguments = json.loads(call.arguments)
                tool_output = self._run_tool(call.name, arguments)
                evidence.append({"tool": call.name, "arguments": arguments, "output": json.loads(tool_output)})
                outputs.append({"type": "function_call_output", "call_id": call.call_id, "output": tool_output})
            response = self.client.responses.create(
                model=self.model,
                instructions=SYSTEM_INSTRUCTIONS,
                previous_response_id=response.id,
                input=outputs,
                tools=TOOLS,
            )
        raise RuntimeError("The assistant exceeded the allowed number of tool-call rounds.")
