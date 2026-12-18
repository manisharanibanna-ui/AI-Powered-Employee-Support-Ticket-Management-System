"""Optional OpenAI-compatible chat-completions client and fallback wrapper."""

import json
import logging
import math
import os
import socket
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from .safety import contains_prompt_injection, contains_sensitive_content


LOGGER = logging.getLogger(__name__)
DEFAULT_BASE_URL = "https://api.openai.com/v1"
DEFAULT_TIMEOUT_SECONDS = 20
MAX_TIMEOUT_SECONDS = 90
MAX_RESPONSE_BYTES = 1024 * 1024


class LLMError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


class LLMNotConfigured(LLMError):
    def __init__(self):
        super().__init__("not_configured", "The LLM provider is not configured.")


class OpenAICompatibleChatClient:
    def __init__(
        self,
        api_key="",
        base_url=DEFAULT_BASE_URL,
        model="",
        timeout_seconds=DEFAULT_TIMEOUT_SECONDS,
    ):
        self.api_key = api_key.strip() if isinstance(api_key, str) else ""
        self.base_url = (
            base_url.strip().rstrip("/")
            if isinstance(base_url, str) and base_url.strip()
            else DEFAULT_BASE_URL
        )
        self.model = model.strip() if isinstance(model, str) else ""
        self.timeout_seconds = DEFAULT_TIMEOUT_SECONDS
        self.configuration_error = None

        try:
            timeout = float(timeout_seconds)
        except (TypeError, ValueError):
            timeout = DEFAULT_TIMEOUT_SECONDS
            self.configuration_error = "invalid_timeout"
        if not math.isfinite(timeout) or timeout <= 0 or timeout > MAX_TIMEOUT_SECONDS:
            self.configuration_error = "invalid_timeout"
        else:
            self.timeout_seconds = timeout

        if not self._valid_base_url(self.base_url):
            self.configuration_error = "invalid_base_url"
        try:
            self.api_key.encode("ascii")
        except UnicodeEncodeError:
            self.configuration_error = "invalid_credentials"
        if (
            "\r" in self.api_key
            or "\n" in self.api_key
            or len(self.api_key) > 4096
            or len(self.model) > 200
        ):
            self.configuration_error = "invalid_credentials"

    @classmethod
    def from_environment(cls):
        return cls(
            api_key=os.environ.get("LLM_API_KEY", ""),
            base_url=os.environ.get("LLM_BASE_URL", DEFAULT_BASE_URL),
            model=os.environ.get("LLM_MODEL", ""),
            timeout_seconds=os.environ.get(
                "LLM_TIMEOUT_SECONDS",
                str(DEFAULT_TIMEOUT_SECONDS),
            ),
        )

    @property
    def configured(self):
        return bool(
            self.api_key
            and self.model
            and self.configuration_error is None
        )

    @staticmethod
    def _valid_base_url(base_url):
        try:
            parsed = urlsplit(base_url)
            host = (parsed.hostname or "").lower()
            _ = parsed.port
        except ValueError:
            return False
        if parsed.username or parsed.password or parsed.query or parsed.fragment:
            return False
        if parsed.scheme == "https":
            return bool(host)
        return parsed.scheme == "http" and host in {
            "localhost",
            "127.0.0.1",
            "::1",
        }

    def complete(self, system_prompt, user_prompt, max_tokens=300):
        if not self.configured:
            raise LLMNotConfigured()
        if not isinstance(system_prompt, str) or not isinstance(user_prompt, str):
            raise LLMError("invalid_request", "LLM prompts must be text.")
        if not isinstance(max_tokens, int) or isinstance(max_tokens, bool):
            raise LLMError("invalid_request", "The response token limit is invalid.")

        request_payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.2,
            "max_tokens": max(1, min(max_tokens, 800)),
        }
        if urlsplit(self.base_url).hostname == "generativelanguage.googleapis.com":
            request_payload["reasoning_effort"] = "low"
            request_payload["max_tokens"] = 800
        body = json.dumps(request_payload).encode("utf-8")
        try:
            request = Request(
                f"{self.base_url}/chat/completions",
                data=body,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                method="POST",
            )
        except (TypeError, ValueError):
            raise LLMError(
                "invalid_configuration",
                "The LLM provider configuration is invalid.",
            ) from None

        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:
                response_body = response.read(MAX_RESPONSE_BYTES + 1)
        except HTTPError as error:
            error.close()
            raise LLMError(
                "provider_http_error",
                f"The LLM provider returned HTTP {error.code}.",
            ) from None
        except (TimeoutError, socket.timeout):
            raise LLMError("provider_timeout", "The LLM provider timed out.") from None
        except URLError as error:
            if isinstance(error.reason, (TimeoutError, socket.timeout)):
                raise LLMError(
                    "provider_timeout",
                    "The LLM provider timed out.",
                ) from None
            raise LLMError(
                "provider_unavailable",
                "The LLM provider could not be reached.",
            ) from None
        except OSError:
            raise LLMError(
                "provider_unavailable",
                "The LLM provider could not be reached.",
            ) from None
        except ValueError:
            raise LLMError(
                "invalid_configuration",
                "The LLM provider configuration is invalid.",
            ) from None

        if len(response_body) > MAX_RESPONSE_BYTES:
            raise LLMError("invalid_response", "The LLM provider response was too large.")
        try:
            result = json.loads(response_body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise LLMError(
                "invalid_response",
                "The LLM provider returned an unsupported response.",
            ) from None
        if not isinstance(result, dict):
            raise LLMError(
                "invalid_response",
                "The LLM provider returned an unsupported response.",
            )
        choices = result.get("choices")
        if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
            raise LLMError(
                "invalid_response",
                "The LLM provider returned an unsupported response.",
            )
        choice = choices[0]
        message = choice.get("message")
        if not isinstance(message, dict):
            raise LLMError(
                "invalid_response",
                "The LLM provider returned an unsupported response.",
            )
        content = message.get("content")
        if not isinstance(content, str) or not content.strip():
            if choice.get("finish_reason") == "length":
                raise LLMError(
                    "invalid_response",
                    "The LLM provider reached its output token limit before returning text.",
                )
            raise LLMError(
                "invalid_response",
                "The LLM provider returned an empty response.",
            )
        return content.strip()


class LLMGenerationService:
    def __init__(self, client):
        self.client = client

    @property
    def configured(self):
        return self.client.configured

    @property
    def configuration_reason(self):
        configuration_error = getattr(self.client, "configuration_error", None)
        if configuration_error:
            return configuration_error
        if not self.client.configured:
            return "not_configured"
        return None

    def generate(self, task, system_prompt, user_prompt, max_tokens=300):
        if contains_prompt_injection(user_prompt) or contains_sensitive_content(user_prompt):
            return {
                "text": None,
                "generation_mode": "fallback",
                "fallback_reason": "unsafe_context",
            }
        if not self.client.configured:
            reason = self.configuration_reason or "not_configured"
            return {
                "text": None,
                "generation_mode": "fallback",
                "fallback_reason": reason,
            }
        try:
            text = self.client.complete(
                system_prompt,
                user_prompt,
                max_tokens=max_tokens,
            )
        except LLMError as error:
            LOGGER.warning(
                "LLM request failed for task %s (%s); deterministic fallback used.",
                task,
                error.code,
            )
            return {
                "text": None,
                "generation_mode": "fallback",
                "fallback_reason": error.code,
            }
        return {
            "text": text,
            "generation_mode": "live_llm",
            "fallback_reason": None,
        }
