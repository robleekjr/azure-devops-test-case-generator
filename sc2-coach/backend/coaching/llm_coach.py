from __future__ import annotations

import json
import logging
from typing import Optional

from openai import OpenAI

from backend.config import settings
from backend.coaching.scorer import findings_to_coaching_report
from backend.models.schemas import CoachingReport, ReplayAnalysis

logger = logging.getLogger(__name__)

COACHING_PROMPT = """You are an expert StarCraft II coach. Analyze the replay data below and provide coaching advice.

RULES:
- Only cite facts present in the JSON data. Do not invent events, timings, or units.
- Reference specific timestamps when available.
- Focus on the top 3-5 actionable improvements.
- Be concise and encouraging.

Return JSON with this structure:
{{
  "summary": "2-3 sentence overview",
  "priorities": [
    {{
      "rank": 1,
      "title": "short title",
      "description": "actionable advice",
      "category": "economy|macro|supply|build|mechanics|micro",
      "time": null or seconds,
      "evidence": {{}}
    }}
  ],
  "drills": ["practice drill 1", "practice drill 2"],
  "timestamped_notes": ["note with time reference"]
}}

Replay data:
{replay_json}
"""


class LLMCoach:
    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        self.api_key = api_key or settings.openai_api_key
        self.model = model or settings.openai_model
        self.client = OpenAI(api_key=self.api_key) if self.api_key else None

    def generate_coaching(self, analysis: ReplayAnalysis) -> CoachingReport:
        rules_report = findings_to_coaching_report(analysis.rule_findings)

        if not self.client:
            return rules_report

        try:
            compact = analysis.model_dump(
                exclude={"coaching"},
                mode="json",
            )
            prompt = COACHING_PROMPT.format(replay_json=json.dumps(compact, indent=2, default=str))

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a StarCraft II coach. Respond only with valid JSON.",
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.3,
                max_tokens=1500,
            )

            content = response.choices[0].message.content or ""
            parsed = _extract_json(content)
            if parsed:
                report = CoachingReport.model_validate(parsed)
                report.llm_enabled = True
                if not report.priorities and rules_report.priorities:
                    report.priorities = rules_report.priorities
                if not report.drills:
                    report.drills = rules_report.drills
                return report

        except Exception as exc:
            logger.warning("LLM coaching failed: %s", exc)

        return rules_report


def _extract_json(content: str) -> Optional[dict]:
    start = content.find("{")
    end = content.rfind("}") + 1
    if start == -1 or end <= start:
        return None
    try:
        return json.loads(content[start:end])
    except json.JSONDecodeError:
        return None
