"""Revettr counterparty risk scoring tools for AutoGen agents."""

from __future__ import annotations

import os
from typing import Any

from revettr import Revettr


def _make_client() -> Any:
    """Create a Revettr client, injecting wallet key if available."""
    wallet_key = os.getenv("REVETTR_WALLET_KEY")
    client_kwargs: dict[str, Any] = {}
    if wallet_key:
        client_kwargs["wallet_key"] = wallet_key
    return Revettr(**client_kwargs)


def _handle_error(e: Exception, action: str = "scoring counterparty") -> str:
    """Standardised error formatting."""
    error_msg = str(e)
    if "402" in error_msg:
        return (
            f"Payment required: Set REVETTR_WALLET_KEY environment variable "
            f"with an EVM private key funded with USDC on Base. "
            f"Cost: $0.01 per score. Details: {error_msg}"
        )
    return f"Error {action}: {error_msg}"


async def revettr_score(
    domain: str | None = None,
    ip: str | None = None,
    wallet_address: str | None = None,
    chain: str = "base",
    company_name: str | None = None,
    stellar_wallet: str | None = None,
    email: str | None = None,
    amount: float | None = None,
) -> str:
    """Score a counterparty 0-100 before sending payments in agentic commerce.

    Covers domain intelligence, IP reputation, wallet history, and sanctions
    screening (OFAC/EU/UN). Accepts any combination of identifiers for higher
    confidence. Pricing: $0.01 USDC per score via x402 on Base.

    Args:
        domain: Domain or URL of the counterparty (e.g., 'uniswap.org').
        ip: IP address of the counterparty server.
        wallet_address: EVM wallet address (0x...).
        chain: Blockchain network for wallet analysis (default: 'base').
        company_name: Legal name to screen against OFAC/EU/UN sanctions lists.
        stellar_wallet: Stellar wallet address for cross-chain scoring.
        email: Contact email address for additional enrichment.
        amount: Transaction amount in USD for risk-adjusted scoring.

    Returns:
        Formatted risk score with per-signal breakdown.
    """
    if not any([domain, ip, wallet_address, company_name, stellar_wallet, email]):
        return (
            "Error: At least one identifier is required. "
            "Provide a domain, IP address, wallet address, company name, "
            "stellar wallet, or email."
        )

    try:
        client = _make_client()

        score_kwargs: dict[str, Any] = {}
        if domain:
            score_kwargs["domain"] = domain
        if ip:
            score_kwargs["ip"] = ip
        if wallet_address:
            score_kwargs["wallet_address"] = wallet_address
            score_kwargs["chain"] = chain
        if company_name:
            score_kwargs["company_name"] = company_name
        if stellar_wallet:
            score_kwargs["stellar_wallet"] = stellar_wallet
        if email:
            score_kwargs["email"] = email
        if amount is not None:
            score_kwargs["amount_usd"] = amount

        result = client.score(**score_kwargs)

        lines = [
            "Revettr Counterparty Risk Score",
            "=" * 40,
            f"Score: {result.score}/100",
            f"Tier: {result.tier}",
            f"Confidence: {result.confidence}",
        ]

        if hasattr(result, "flags") and result.flags:
            lines.append("\nFlags:")
            for flag in result.flags:
                lines.append(f"  - {flag}")

        if hasattr(result, "signals") and result.signals:
            lines.append("\nSignal Breakdown:")
            for signal in result.signals:
                name = getattr(signal, "name", str(signal))
                score = getattr(signal, "score", "N/A")
                lines.append(f"  {name}: {score}")

        return "\n".join(lines)

    except Exception as e:
        return _handle_error(e)


async def revettr_is_safe(
    wallet_address: str,
    chain: str = "base",
    amount_usd: float | None = None,
    min_score: int = 60,
) -> str:
    """Check whether a counterparty is safe to transact with.

    Scores the wallet and applies a minimum-score threshold to produce a
    simple safe/unsafe decision with blocking flags.

    Args:
        wallet_address: EVM wallet address (0x...).
        chain: Blockchain network (default: 'base').
        amount_usd: Transaction amount in USD for risk-adjusted scoring.
        min_score: Minimum acceptable score (default: 60).

    Returns:
        Formatted safety verdict with score and any blocking flags.
    """
    try:
        client = _make_client()

        result = client.is_safe_to_transact(
            wallet_address=wallet_address,
            chain=chain,
            amount_usd=amount_usd,
            min_score=min_score,
        )

        safe = result["safe"]
        score = result["score"]
        blocking_flags = result.get("blocking_flags", [])

        verdict = "SAFE" if safe else "UNSAFE"
        lines = [
            f"Transaction Safety Check: {verdict}",
            "=" * 40,
            f"Score: {score}/100 (minimum: {min_score})",
            f"Wallet: {wallet_address}",
            f"Chain: {chain}",
        ]

        if amount_usd is not None:
            lines.append(f"Amount: ${amount_usd:,.2f}")

        if blocking_flags:
            lines.append("\nBlocking Flags:")
            for flag in blocking_flags:
                lines.append(f"  - {flag}")
        elif not safe:
            lines.append("\nScore below minimum threshold.")

        return "\n".join(lines)

    except Exception as e:
        return _handle_error(e, "checking transaction safety")


async def revettr_explain(
    wallet_address: str | None = None,
    chain: str = "base",
    domain: str | None = None,
    ip: str | None = None,
    company_name: str | None = None,
) -> str:
    """Get a human-readable risk explanation for a counterparty.

    Returns a narrative summary of risk factors, a recommendation, the
    numeric score, and the risk tier.

    Args:
        wallet_address: EVM wallet address (0x...).
        chain: Blockchain network (default: 'base').
        domain: Domain or URL of the counterparty.
        ip: IP address of the counterparty server.
        company_name: Legal name for sanctions screening.

    Returns:
        Formatted risk narrative with factors and recommendation.
    """
    if not any([wallet_address, domain, ip, company_name]):
        return (
            "Error: At least one identifier is required. "
            "Provide a wallet address, domain, IP, or company name."
        )

    try:
        client = _make_client()

        kwargs: dict[str, Any] = {}
        if wallet_address:
            kwargs["wallet_address"] = wallet_address
            kwargs["chain"] = chain
        if domain:
            kwargs["domain"] = domain
        if ip:
            kwargs["ip"] = ip
        if company_name:
            kwargs["company_name"] = company_name

        result = client.explain_risk(**kwargs)

        lines = [
            "Revettr Risk Explanation",
            "=" * 40,
            f"Score: {result['score']}/100  |  Tier: {result['tier']}",
            "",
            f"Summary: {result['summary']}",
        ]

        risk_factors = result.get("risk_factors", [])
        if risk_factors:
            lines.append("\nRisk Factors:")
            for i, factor in enumerate(risk_factors, 1):
                lines.append(f"  {i}. {factor}")

        lines.append(f"\nRecommendation: {result['recommendation']}")

        return "\n".join(lines)

    except Exception as e:
        return _handle_error(e, "explaining risk")


async def revettr_health() -> str:
    """Check the Revettr API health status.

    Returns:
        Formatted API health status.
    """
    try:
        client = _make_client()
        result = client.health()

        lines = [
            "Revettr API Health",
            "=" * 40,
        ]

        if isinstance(result, dict):
            for key, value in result.items():
                lines.append(f"{key}: {value}")
        else:
            lines.append(str(result))

        return "\n".join(lines)

    except Exception as e:
        return _handle_error(e, "checking API health")
