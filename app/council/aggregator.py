import json
import logging
import asyncio
from typing import Dict, Any, List
import httpx
from pydantic import ValidationError

from app.council.member import CouncilMember, CouncilDecision
from app.config.settings import settings
from app.providers.llm_provider import llm_provider

logger = logging.getLogger(__name__)


class UnifiedCouncilMember(CouncilMember):
    """
    A council member that dynamically routes to the active LLM provider
    (OmniRoute or OpenRouter) based on ACTIVE_LLM_PROVIDER in settings.
    Uses only verified $0 free models — never paid models.
    """
    def __init__(self, name: str, model_id: str, role_prompt: str, weight: float = 1.0):
        super().__init__(name, weight)
        self.model_id = model_id
        self.role_prompt = role_prompt

    @property
    def api_url(self) -> str:
        return llm_provider.base_url

    def _get_headers(self) -> Dict[str, str]:
        return llm_provider.get_headers(f"Council-{self.name}")

    async def analyze(self, context: Dict[str, Any]) -> CouncilDecision:
        if not settings.COUNCIL_ENABLED:
            logger.warning(f"Council disabled. {self.name} returning HOLD_CASH.")
            return CouncilDecision(
                asset=context.get("symbol", "UNKNOWN"), action="HOLD_CASH",
                confidence=1.0, expected_return=0.0, estimated_risk=0.0,
                reasoning="Council disabled", risks=["System inactive"], invalidating_conditions=[]
            )

        prompt = f"""
        {self.role_prompt}
        
        Context:
        {json.dumps(context, indent=2, default=str)}
        
        You must return ONLY a JSON object matching this schema, with no markdown formatting or extra text:
        {{
            "asset": "string",
            "action": "BUY" | "SELL" | "HOLD_CASH",
            "confidence": float (0.0 to 1.0),
            "expected_return": float,
            "estimated_risk": float,
            "reasoning": "string",
            "risks": ["string"],
            "invalidating_conditions": ["string"]
        }}
        """

        payload = {
            "model": self.model_id,
            "messages": [{"role": "user", "content": prompt}],
            "response_format": {"type": "json_object"}
        }

        async with httpx.AsyncClient() as client:
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    headers = self._get_headers()
                    response = await client.post(self.api_url, headers=headers, json=payload, timeout=30.0)

                    if response.status_code in [429, 402]:
                        llm_provider.rotate_key()
                        sleep_time = 2 ** attempt
                        logger.warning(f"[{self.name}] Rate limit ({response.status_code}). Key rotated. Retrying in {sleep_time}s")
                        await asyncio.sleep(sleep_time)
                        continue

                    if response.status_code != 200:
                        retry_after = response.headers.get("Retry-After")
                        sleep_time = int(retry_after) if retry_after and retry_after.isdigit() else (2 ** attempt)
                        logger.warning(f"[{self.name}] Provider error ({response.status_code}). Retrying in {sleep_time}s (Attempt {attempt+1}/{max_retries})")
                        await asyncio.sleep(sleep_time)
                        continue

                    response.raise_for_status()
                    data = response.json()
                    content = data["choices"][0]["message"]["content"]
                    parsed = json.loads(content)
                    return CouncilDecision(**parsed)
                except httpx.HTTPStatusError as e:
                    if e.response.status_code == 429 and attempt < max_retries - 1:
                        await asyncio.sleep(2 ** attempt)
                        continue
                    logger.error(f"{self.name} failed to analyze (HTTP {e.response.status_code}): {e}")
                    break
                except (httpx.RequestError, KeyError, json.JSONDecodeError, ValidationError) as e:
                    logger.error(f"{self.name} failed to analyze: {e}")
                    break

            return CouncilDecision(
                asset=context.get("symbol", "UNKNOWN"), action="HOLD_CASH",
                confidence=0.0, expected_return=0.0, estimated_risk=1.0,
                reasoning=f"Model failure after {max_retries} attempts.", risks=["Model offline"], invalidating_conditions=[]
            )


# Backward-compatible alias used across main.py
OmniRouteCouncilMember = UnifiedCouncilMember
OpenRouterCouncilMember = UnifiedCouncilMember


class CouncilAggregator:
    def __init__(self, members: List[CouncilMember]):
        self.members = members

    async def run_council(self, context: Dict[str, Any]) -> CouncilDecision:
        if not self.members:
            return CouncilDecision(asset=context.get("symbol", "UNKNOWN"), action="HOLD_CASH", confidence=1.0, expected_return=0.0, estimated_risk=0.0, reasoning="No active members", risks=[], invalidating_conditions=[])

        tasks = [member.analyze(context) for member in self.members]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        decisions = []
        for member, result in zip(self.members, results):
            if isinstance(result, Exception):
                logger.error(f"Council member {member.name} raised an unhandled exception: {result}")
                continue
            decisions.append((member.weight, result))

        return self._aggregate(decisions, context.get("symbol", "UNKNOWN"))

    def _aggregate(self, decisions: List[tuple], asset: str) -> CouncilDecision:
        buy_score = sell_score = hold_score = 0.0
        total_weight = sum(w for w, _ in decisions)

        if total_weight == 0:
            return CouncilDecision(asset=asset, action="HOLD_CASH", confidence=1.0, expected_return=0.0, estimated_risk=0.0, reasoning="No active members", risks=[], invalidating_conditions=[])

        for weight, d in decisions:
            if d.action == "BUY": buy_score += weight * d.confidence
            elif d.action == "SELL": sell_score += weight * d.confidence
            else: hold_score += weight * d.confidence

        best_action = "HOLD_CASH"
        max_score = hold_score

        if buy_score > max_score:
            best_action = "BUY"
            max_score = buy_score
        if sell_score > max_score:
            best_action = "SELL"
            max_score = sell_score

        confidence = max_score / total_weight if total_weight > 0 else 0.0

        return CouncilDecision(
            asset=asset,
            action=best_action,
            confidence=confidence,
            expected_return=0.0,
            estimated_risk=0.0,
            reasoning="Aggregated council vote",
            risks=[],
            invalidating_conditions=[]
        )
