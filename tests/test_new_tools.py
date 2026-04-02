"""Tests for new autogen_revettr tools: revettr_is_safe, revettr_explain, revettr_health."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from autogen_revettr.tools import (
    revettr_explain,
    revettr_health,
    revettr_is_safe,
    revettr_score,
)


# ---------------------------------------------------------------------------
# revettr_score – expanded params
# ---------------------------------------------------------------------------


class TestScoreExpandedParams:
    @pytest.mark.asyncio
    @patch("autogen_revettr.tools.Revettr")
    async def test_stellar_wallet_passed(self, mock_cls):
        mock_client = MagicMock()
        mock_client.score.return_value = SimpleNamespace(
            score=75, tier="low_risk", confidence=0.9
        )
        mock_cls.return_value = mock_client

        result = await revettr_score(stellar_wallet="GABCD1234")

        mock_client.score.assert_called_once_with(stellar_wallet="GABCD1234")
        assert "75/100" in result

    @pytest.mark.asyncio
    @patch("autogen_revettr.tools.Revettr")
    async def test_email_passed(self, mock_cls):
        mock_client = MagicMock()
        mock_client.score.return_value = SimpleNamespace(
            score=60, tier="medium_risk", confidence=0.8
        )
        mock_cls.return_value = mock_client

        result = await revettr_score(email="test@example.com")

        mock_client.score.assert_called_once_with(email="test@example.com")
        assert "60/100" in result

    @pytest.mark.asyncio
    @patch("autogen_revettr.tools.Revettr")
    async def test_amount_passed(self, mock_cls):
        mock_client = MagicMock()
        mock_client.score.return_value = SimpleNamespace(
            score=45, tier="high_risk", confidence=0.85
        )
        mock_cls.return_value = mock_client

        result = await revettr_score(domain="risky.com", amount=50000.0)

        mock_client.score.assert_called_once_with(
            domain="risky.com", amount_usd=50000.0
        )
        assert "45/100" in result

    @pytest.mark.asyncio
    async def test_no_identifiers_includes_new_fields(self):
        result = await revettr_score()
        assert "stellar wallet" in result or "email" in result

    @pytest.mark.asyncio
    @patch("autogen_revettr.tools.Revettr")
    async def test_all_params_combined(self, mock_cls):
        mock_client = MagicMock()
        mock_client.score.return_value = SimpleNamespace(
            score=88, tier="low_risk", confidence=0.99
        )
        mock_cls.return_value = mock_client

        await revettr_score(
            domain="safe.org",
            ip="1.2.3.4",
            wallet_address="0xabc",
            chain="ethereum",
            company_name="Safe Inc",
            stellar_wallet="GABCD",
            email="info@safe.org",
            amount=1000.0,
        )

        mock_client.score.assert_called_once_with(
            domain="safe.org",
            ip="1.2.3.4",
            wallet_address="0xabc",
            chain="ethereum",
            company_name="Safe Inc",
            stellar_wallet="GABCD",
            email="info@safe.org",
            amount_usd=1000.0,
        )


# ---------------------------------------------------------------------------
# revettr_is_safe
# ---------------------------------------------------------------------------


class TestIsSafe:
    @pytest.mark.asyncio
    @patch("autogen_revettr.tools.Revettr")
    async def test_safe_result(self, mock_cls):
        mock_client = MagicMock()
        mock_client.is_safe_to_transact.return_value = {
            "safe": True,
            "score": 85,
            "blocking_flags": [],
        }
        mock_cls.return_value = mock_client

        result = await revettr_is_safe(wallet_address="0xabc")

        assert "SAFE" in result
        assert "85/100" in result
        assert "Blocking Flags" not in result

    @pytest.mark.asyncio
    @patch("autogen_revettr.tools.Revettr")
    async def test_unsafe_with_blocking_flags(self, mock_cls):
        mock_client = MagicMock()
        mock_client.is_safe_to_transact.return_value = {
            "safe": False,
            "score": 25,
            "blocking_flags": ["sanctioned_entity", "mixer_activity"],
        }
        mock_cls.return_value = mock_client

        result = await revettr_is_safe(wallet_address="0xbad", min_score=60)

        assert "UNSAFE" in result
        assert "25/100" in result
        assert "sanctioned_entity" in result
        assert "mixer_activity" in result

    @pytest.mark.asyncio
    @patch("autogen_revettr.tools.Revettr")
    async def test_unsafe_below_threshold_no_flags(self, mock_cls):
        mock_client = MagicMock()
        mock_client.is_safe_to_transact.return_value = {
            "safe": False,
            "score": 55,
            "blocking_flags": [],
        }
        mock_cls.return_value = mock_client

        result = await revettr_is_safe(wallet_address="0xlow", min_score=60)

        assert "UNSAFE" in result
        assert "below minimum threshold" in result

    @pytest.mark.asyncio
    @patch("autogen_revettr.tools.Revettr")
    async def test_amount_displayed(self, mock_cls):
        mock_client = MagicMock()
        mock_client.is_safe_to_transact.return_value = {
            "safe": True,
            "score": 90,
            "blocking_flags": [],
        }
        mock_cls.return_value = mock_client

        result = await revettr_is_safe(
            wallet_address="0xabc", amount_usd=10000.0
        )

        assert "$10,000.00" in result

    @pytest.mark.asyncio
    @patch("autogen_revettr.tools.Revettr")
    async def test_kwargs_forwarded(self, mock_cls):
        mock_client = MagicMock()
        mock_client.is_safe_to_transact.return_value = {
            "safe": True,
            "score": 80,
            "blocking_flags": [],
        }
        mock_cls.return_value = mock_client

        await revettr_is_safe(
            wallet_address="0xabc",
            chain="stellar",
            amount_usd=500.0,
            min_score=70,
        )

        mock_client.is_safe_to_transact.assert_called_once_with(
            wallet_address="0xabc",
            chain="stellar",
            amount_usd=500.0,
            min_score=70,
        )

    @pytest.mark.asyncio
    @patch("autogen_revettr.tools.Revettr")
    async def test_error_handling(self, mock_cls):
        mock_client = MagicMock()
        mock_client.is_safe_to_transact.side_effect = Exception("timeout")
        mock_cls.return_value = mock_client

        result = await revettr_is_safe(wallet_address="0xabc")

        assert "Error checking transaction safety" in result

    @pytest.mark.asyncio
    @patch("autogen_revettr.tools.Revettr")
    async def test_402_error(self, mock_cls):
        mock_client = MagicMock()
        mock_client.is_safe_to_transact.side_effect = Exception(
            "402 Payment Required"
        )
        mock_cls.return_value = mock_client

        result = await revettr_is_safe(wallet_address="0xabc")

        assert "Payment required" in result
        assert "REVETTR_WALLET_KEY" in result


# ---------------------------------------------------------------------------
# revettr_explain
# ---------------------------------------------------------------------------


class TestExplain:
    @pytest.mark.asyncio
    async def test_no_identifiers_returns_error(self):
        result = await revettr_explain()
        assert "Error" in result
        assert "At least one identifier" in result

    @pytest.mark.asyncio
    @patch("autogen_revettr.tools.Revettr")
    async def test_explain_by_wallet(self, mock_cls):
        mock_client = MagicMock()
        mock_client.explain_risk.return_value = {
            "summary": "Wallet shows normal activity patterns.",
            "risk_factors": ["low_volume", "new_wallet"],
            "recommendation": "Proceed with standard limits.",
            "score": 72,
            "tier": "medium_risk",
        }
        mock_cls.return_value = mock_client

        result = await revettr_explain(wallet_address="0xabc")

        mock_client.explain_risk.assert_called_once_with(
            wallet_address="0xabc", chain="base"
        )
        assert "72/100" in result
        assert "medium_risk" in result
        assert "normal activity patterns" in result
        assert "low_volume" in result
        assert "new_wallet" in result
        assert "Proceed with standard limits" in result

    @pytest.mark.asyncio
    @patch("autogen_revettr.tools.Revettr")
    async def test_explain_by_domain(self, mock_cls):
        mock_client = MagicMock()
        mock_client.explain_risk.return_value = {
            "summary": "Domain is well-established.",
            "risk_factors": [],
            "recommendation": "Safe to transact.",
            "score": 95,
            "tier": "low_risk",
        }
        mock_cls.return_value = mock_client

        result = await revettr_explain(domain="trusted.org")

        mock_client.explain_risk.assert_called_once_with(domain="trusted.org")
        assert "95/100" in result
        assert "Risk Factors:" not in result  # empty list = no section

    @pytest.mark.asyncio
    @patch("autogen_revettr.tools.Revettr")
    async def test_explain_combined(self, mock_cls):
        mock_client = MagicMock()
        mock_client.explain_risk.return_value = {
            "summary": "Mixed signals.",
            "risk_factors": ["vpn_detected"],
            "recommendation": "Verify identity.",
            "score": 50,
            "tier": "high_risk",
        }
        mock_cls.return_value = mock_client

        await revettr_explain(
            wallet_address="0xabc",
            chain="ethereum",
            domain="sketchy.io",
            ip="1.2.3.4",
            company_name="Sketchy LLC",
        )

        mock_client.explain_risk.assert_called_once_with(
            wallet_address="0xabc",
            chain="ethereum",
            domain="sketchy.io",
            ip="1.2.3.4",
            company_name="Sketchy LLC",
        )

    @pytest.mark.asyncio
    @patch("autogen_revettr.tools.Revettr")
    async def test_explain_error(self, mock_cls):
        mock_client = MagicMock()
        mock_client.explain_risk.side_effect = Exception("server error")
        mock_cls.return_value = mock_client

        result = await revettr_explain(domain="fail.com")

        assert "Error explaining risk" in result


# ---------------------------------------------------------------------------
# revettr_health
# ---------------------------------------------------------------------------


class TestHealth:
    @pytest.mark.asyncio
    @patch("autogen_revettr.tools.Revettr")
    async def test_health_dict_response(self, mock_cls):
        mock_client = MagicMock()
        mock_client.health.return_value = {
            "status": "healthy",
            "version": "0.3.1",
            "uptime": "99.9%",
        }
        mock_cls.return_value = mock_client

        result = await revettr_health()

        assert "Revettr API Health" in result
        assert "status: healthy" in result
        assert "version: 0.3.1" in result

    @pytest.mark.asyncio
    @patch("autogen_revettr.tools.Revettr")
    async def test_health_non_dict_response(self, mock_cls):
        mock_client = MagicMock()
        mock_client.health.return_value = "OK"
        mock_cls.return_value = mock_client

        result = await revettr_health()

        assert "OK" in result

    @pytest.mark.asyncio
    @patch("autogen_revettr.tools.Revettr")
    async def test_health_error(self, mock_cls):
        mock_client = MagicMock()
        mock_client.health.side_effect = Exception("Connection refused")
        mock_cls.return_value = mock_client

        result = await revettr_health()

        assert "Error checking API health" in result
        assert "Connection refused" in result

    @pytest.mark.asyncio
    @patch("autogen_revettr.tools.Revettr")
    async def test_health_402_error(self, mock_cls):
        mock_client = MagicMock()
        mock_client.health.side_effect = Exception("402 Payment Required")
        mock_cls.return_value = mock_client

        result = await revettr_health()

        assert "Payment required" in result
