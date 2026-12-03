"""Content checking behind one interface: basic rules, or Azure AI Content Safety.

Both return allow, block or review. "Review" keeps content private until an administrator
decides. Checks never raise: if a provider fails, the answer is "review".
"""

import asyncio
import base64
import logging
import re
import time
import unicodedata
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import TYPE_CHECKING, Any, Protocol

import httpx

if TYPE_CHECKING:
    from app.core.config import Settings

logger = logging.getLogger(__name__)

BLOCKLIST_PATH = Path(__file__).with_name("blocklist.txt")
MAX_LINKS = 2
_LINK = re.compile(r"https?://|www\.", re.IGNORECASE)
# Common character swaps used to dodge word lists.
_LOOKALIKES = str.maketrans({"@": "a", "$": "s", "0": "o", "1": "i", "3": "e", "!": "i"})
# Chinese has no spaces between words, so its entries match anywhere in the text.
_CJK = re.compile(r"[㐀-鿿]")


class Decision(StrEnum):
    ALLOW = "allow"
    REVIEW = "review"
    BLOCK = "block"


@dataclass(frozen=True)
class Verdict:
    decision: Decision
    # A short category such as "blocklist" or "Hate". Never contains the content itself.
    reason: str = ""
    provider: str = "rules"

    @property
    def allowed(self) -> bool:
        return self.decision == Decision.ALLOW


class ContentModerator(Protocol):
    async def check_text(self, text: str) -> Verdict: ...

    async def check_image(self, data: bytes) -> Verdict: ...

    async def close(self) -> None: ...


def _normalise(text: str) -> str:
    return unicodedata.normalize("NFKC", text).casefold()


def load_blocklist(path: Path = BLOCKLIST_PATH) -> re.Pattern[str]:
    lines = path.read_text(encoding="utf-8").splitlines()
    words = [_normalise(line.strip()) for line in lines if line.strip() and line[0] != "#"]
    parts = []
    for word in words:
        if _CJK.search(word):
            parts.append(re.escape(word))
            continue
        # Each letter may repeat ("shiiit"). Combining marks count as part of a word, so
        # that Hindi words are not cut in the middle.
        letters = "".join(
            f"{re.escape(char)}+" if char.isalpha() else re.escape(char) for char in word
        )
        parts.append(rf"(?<![\wऀ-ॿ]){letters}(?:s|es)?(?![\wऀ-ॿ])")
    return re.compile("|".join(parts))


class RulesModerator:
    """A word list and a link limit. It cannot judge meaning or pictures."""

    def __init__(self, *, approve_images: bool, blocklist: re.Pattern[str] | None = None) -> None:
        self._blocklist = blocklist or load_blocklist()
        # Approving unchecked pictures is only acceptable for private local use.
        self._approve_images = approve_images

    def matches_blocklist(self, text: str) -> bool:
        normalised = _normalise(text)
        return bool(
            self._blocklist.search(normalised)
            or self._blocklist.search(normalised.translate(_LOOKALIKES))
        )

    async def check_text(self, text: str) -> Verdict:
        if self.matches_blocklist(text):
            return Verdict(Decision.BLOCK, "blocklist")
        if len(_LINK.findall(text)) > MAX_LINKS:
            return Verdict(Decision.REVIEW, "many links")
        return Verdict(Decision.ALLOW)

    async def check_image(self, data: bytes) -> Verdict:
        if self._approve_images:
            return Verdict(Decision.ALLOW)
        return Verdict(Decision.REVIEW, "no automatic picture check")

    async def close(self) -> None:
        return None


def build_moderator(settings: "Settings") -> ContentModerator:
    """Choose the provider from the settings."""
    key = settings.azure_content_safety_key
    if settings.moderation_provider == "azure" and settings.azure_content_safety_endpoint and key:
        return AzureContentSafetyModerator(
            endpoint=settings.azure_content_safety_endpoint,
            key=key.get_secret_value(),
            block_at=settings.moderation_block_severity,
            text_timeout=settings.moderation_text_timeout_seconds,
            image_timeout=settings.moderation_image_timeout_seconds,
        )
    return RulesModerator(approve_images=settings.moderation_rules_approve_images)


class AzureContentSafetyModerator:
    """The AI check. The word list runs first, because AI categories can miss plain insults.

    Severity per category (0, 2, 4 or 6): `block_at` or higher blocks, anything above zero
    below that goes to a person. Thresholds need testing in each language.
    """

    API_VERSION = "2024-09-01"
    MAX_TEXT_LENGTH = 10_000
    FAILURE_PAUSE_SECONDS = 30.0
    FAILURES_BEFORE_PAUSE = 3

    def __init__(
        self,
        *,
        endpoint: str,
        key: str,
        block_at: int,
        text_timeout: float,
        image_timeout: float,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._client = client or httpx.AsyncClient(
            base_url=endpoint.rstrip("/"), headers={"Ocp-Apim-Subscription-Key": key}
        )
        self._rules = RulesModerator(approve_images=False)
        self._block_at = block_at
        self._text_timeout = text_timeout
        self._image_timeout = image_timeout
        self._failures = 0
        self._paused_until = 0.0

    async def check_text(self, text: str) -> Verdict:
        local = await self._rules.check_text(text)
        if local.decision == Decision.BLOCK:
            return local
        chunks = [
            text[start : start + self.MAX_TEXT_LENGTH]
            for start in range(0, len(text), self.MAX_TEXT_LENGTH)
        ]
        verdicts = [
            await self._analyse("text", {"text": chunk}, self._text_timeout) for chunk in chunks
        ]
        # The strictest answer wins.
        order = [Decision.ALLOW, Decision.REVIEW, Decision.BLOCK]
        # On a tie the AI answer comes first, so the record names the AI as the checker.
        worst = max([*verdicts, local], key=lambda verdict: order.index(verdict.decision))
        return worst

    async def check_image(self, data: bytes) -> Verdict:
        content = await asyncio.to_thread(lambda: base64.b64encode(data).decode())
        return await self._analyse("image", {"image": {"content": content}}, self._image_timeout)

    async def _analyse(self, kind: str, body: dict[str, Any], seconds: float) -> Verdict:
        unavailable = Verdict(Decision.REVIEW, "checker unavailable", "azure")
        # After repeated failures, stop calling for a while so requests do not queue up.
        if time.monotonic() < self._paused_until:
            return unavailable
        try:
            response = await self._client.post(
                f"/contentsafety/{kind}:analyze",
                params={"api-version": self.API_VERSION},
                json=body | {"outputType": "FourSeverityLevels"},
                timeout=seconds,
            )
            response.raise_for_status()
            results = response.json()["categoriesAnalysis"]
            severity, category = max(
                ((int(item["severity"]), str(item["category"])) for item in results),
                default=(0, ""),
            )
        except (httpx.HTTPError, KeyError, TypeError, ValueError) as error:
            # Only the error type is logged; the request holds user content.
            logger.warning("Content Safety %s check failed: %s", kind, type(error).__name__)
            self._failures += 1
            if self._failures >= self.FAILURES_BEFORE_PAUSE:
                self._paused_until = time.monotonic() + self.FAILURE_PAUSE_SECONDS
            return unavailable
        self._failures = 0
        if severity >= self._block_at:
            return Verdict(Decision.BLOCK, category, "azure")
        if severity > 0:
            return Verdict(Decision.REVIEW, category, "azure")
        return Verdict(Decision.ALLOW, "", "azure")

    async def close(self) -> None:
        await self._client.aclose()
