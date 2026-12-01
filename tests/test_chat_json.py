# Direct unit tests for MLXClient.chat_json response-level retry.

from __future__ import annotations

import logging
from unittest.mock import AsyncMock

import pytest

from fusion_k12_teacher.ai_client import MLXClient, _chat_json_retries


def _client() -> MLXClient:
    return MLXClient(model="test-model", base_url="http://localhost:0/v1")


class TestChatJsonRetriesEnv:
    def test_default(self, monkeypatch):
        monkeypatch.delenv("FUSION_K12_CHAT_JSON_RETRIES", raising=False)
        assert _chat_json_retries() == 2

    def test_invalid_falls_back_to_default(self, monkeypatch, caplog):
        monkeypatch.setenv("FUSION_K12_CHAT_JSON_RETRIES", "abc")
        with caplog.at_level(logging.WARNING):
            assert _chat_json_retries() == 2
        assert any("invalid FUSION_K12_CHAT_JSON_RETRIES" in r.message for r in caplog.records)

    def test_negative_clamped_to_zero(self, monkeypatch):
        monkeypatch.setenv("FUSION_K12_CHAT_JSON_RETRIES", "-5")
        assert _chat_json_retries() == 0


class TestChatJson:
    async def test_success_first_try(self):
        c = _client()
        c.chat = AsyncMock(return_value='```json\n{"a": 1}\n```')
        data = await c.chat_json([{"role": "user", "content": "x"}])
        assert data == {"a": 1}
        assert c.chat.await_count == 1

    async def test_retry_then_success(self, caplog):
        c = _client()
        c.chat = AsyncMock(side_effect=["garbage {", '{"ok": true}'])
        with caplog.at_level(logging.WARNING):
            data = await c.chat_json([{"role": "user", "content": "x"}], attempts=2)
        assert data == {"ok": True}
        assert c.chat.await_count == 2
        assert any("attempt 1/3" in r.message for r in caplog.records)

    async def test_exhaustion_raises_value_error(self, caplog):
        c = _client()
        c.chat = AsyncMock(return_value="not json at all")
        with caplog.at_level(logging.WARNING):
            with pytest.raises(ValueError, match="exhausted 3 attempts"):
                await c.chat_json([{"role": "user", "content": "x"}], attempts=2)
        assert c.chat.await_count == 3
        assert any("attempt 3/3" in r.message for r in caplog.records)

    async def test_zero_attempts_single_call(self):
        c = _client()
        c.chat = AsyncMock(return_value='{"a": 1}')
        data = await c.chat_json([{"role": "user", "content": "x"}], attempts=0)
        assert data == {"a": 1}
        assert c.chat.await_count == 1

    async def test_env_configures_budget(self, monkeypatch):
        monkeypatch.setenv("FUSION_K12_CHAT_JSON_RETRIES", "0")
        c = _client()
        c.chat = AsyncMock(return_value="bad")
        with pytest.raises(ValueError, match="exhausted 1 attempts"):
            await c.chat_json([{"role": "user", "content": "x"}])
        assert c.chat.await_count == 1

    async def test_kwargs_forwarded_to_chat(self):
        c = _client()
        c.chat = AsyncMock(return_value='{"a": 1}')
        await c.chat_json(
            [{"role": "user", "content": "x"}],
            temperature=0.2,
            max_tokens=128,
            model="m2",
            grammar="g",
            adapters="ad",
        )
        kwargs = c.chat.await_args.kwargs
        assert kwargs["temperature"] == 0.2
        assert kwargs["max_tokens"] == 128
        assert kwargs["model"] == "m2"
        assert kwargs["grammar"] == "g"
        assert kwargs["adapters"] == "ad"
