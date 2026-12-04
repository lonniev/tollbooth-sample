"""Tollbooth Sample — Educational Weather Stats MCP Server.

This server demonstrates Tollbooth DPYC monetization with a real-world
weather API (Open-Meteo).  Standard DPYC tools (check_balance,
purchase_credits, Secure Courier, Oracle, pricing, constraints) are
provided by ``register_standard_tools`` from the tollbooth-dpyc wheel.
Only domain-specific weather tools are defined here.

Run locally:
    python -m tollbooth_sample.server

Deploy on Prefect Horizon:
    See .fastmcp.yaml
"""

from __future__ import annotations

import logging
from typing import Any

from fastmcp import FastMCP
from mcp.types import Icon
from tollbooth.credential_templates import CredentialTemplate, FieldSpec
from tollbooth.credential_validators import validate_btcpay_creds
from tollbooth.params import PatronNpub
from tollbooth.runtime import OperatorRuntime, register_standard_tools
from tollbooth.tool_identity import READS_REMOTE, STANDARD_IDENTITIES, ToolIdentity

from tollbooth_sample import __version__, weather

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# FastMCP app + slug decorator
# ---------------------------------------------------------------------------

mcp = FastMCP(
    "tollbooth-sample",
    version=__version__,
    website_url="https://github.com/lonniev/tollbooth-sample",
    icons=[Icon(src="https://tollbooth-dpyc.com/dpyc-logo.png", mimeType="image/png")],
    instructions=(
        "Weather Stats MCP Service — powered by Open-Meteo and monetized "
        "via Tollbooth DPYC Bitcoin Lightning micropayments.\n\n"
        "## Onboarding\n"
        "Call weather_get_operator_onboarding_status to check configuration readiness.\n"
        "1. Register with an Authority (provides Neon database automatically)\n"
        "2. Deliver operator secrets via Secure Courier:\n"
        "   - btcpay_host, btcpay_api_key, btcpay_store_id\n"
        "   Call weather_request_credential_channel to start.\n"
        "3. Once configured, the operator serves paid weather queries.\n\n"
        "## Pricing\n"
        "Tool prices are set dynamically by the operator's pricing model. "
        "Use `weather_check_price` to preview costs and `weather_check_balance` "
        "to see your balance. The Constraint Engine may apply discounts or "
        "surge pricing."
    ),
)
# ---------------------------------------------------------------------------
# Tool registry (domain tools only — standard identities are in the wheel)
# ---------------------------------------------------------------------------

# Frozen UUIDs — declared once at tool birth and never changed.
# Renaming any field below leaves these UUIDs intact and the pricing-
# model rows in Neon stay keyed correctly.
GET_CURRENT_WEATHER_UUID    = "b7327eb8-92b4-5252-84e0-ba3f437a16ed"
GET_WEATHER_FORECAST_UUID   = "b6d0e596-3aec-5a62-980b-7875aa04d079"
GET_HISTORICAL_WEATHER_UUID = "5608f3e9-44c4-5b28-9744-704af6d701f0"


_DOMAIN_TOOLS = [
    ToolIdentity(
        tool_id=GET_CURRENT_WEATHER_UUID,
        capability="get_current_weather",
        category="read",
        title="Current weather",
        behavior=READS_REMOTE,
        intent="Get current weather conditions",
    ),
    ToolIdentity(
        tool_id=GET_WEATHER_FORECAST_UUID,
        capability="get_weather_forecast",
        category="write",
        title="Weather forecast",
        behavior=READS_REMOTE,
        intent="Get weather forecast",
    ),
    ToolIdentity(
        tool_id=GET_HISTORICAL_WEATHER_UUID,
        capability="get_historical_weather",
        category="heavy",
        title="Historical weather",
        behavior=READS_REMOTE,
        intent="Get historical weather data",
    ),
]

TOOL_REGISTRY: dict[str, ToolIdentity] = {ti.tool_id: ti for ti in _DOMAIN_TOOLS}

# ---------------------------------------------------------------------------
# OperatorRuntime — replaces all DPYC boilerplate
# ---------------------------------------------------------------------------

runtime = OperatorRuntime(
    tool_registry={**STANDARD_IDENTITIES, **TOOL_REGISTRY},
    operator_credential_template=CredentialTemplate(
        service="tollbooth-sample-operator",
        version=2,
        description="Operator credentials for BTCPay Lightning payments",
        fields={
            "btcpay_host": FieldSpec(
                required=True, sensitive=True,
                description=(
                    "The URL of your BTCPay Server instance "
                    "(e.g. https://btcpay.example.com)."
                ),
            ),
            "btcpay_api_key": FieldSpec(
                required=True, sensitive=True,
                description=(
                    "Your BTCPay Server API key. Generate one in "
                    "BTCPay under Account > Manage Account > API Keys."
                ),
            ),
            "btcpay_store_id": FieldSpec(
                required=True, sensitive=True,
                description=(
                    "Your BTCPay Store ID. Find it in BTCPay "
                    "under Stores > Settings > General."
                ),
            ),
        },
    ),
    operator_credential_greeting=(
        "Hi — I'm Tollbooth Sample, an educational weather stats "
        "MCP service. You (or your AI agent) requested a credential channel."
    ),
    service_name="Tollbooth Sample",
    credential_validator=validate_btcpay_creds,
    # Connections authenticate as holders: each npub proven through one stays
    # with it, so tool calls pass only the npub.
    holder_auth_url="https://tollbooth-sample.fastmcp.app",
)

# ---------------------------------------------------------------------------
# Register all standard DPYC tools from the wheel
# ---------------------------------------------------------------------------

tool = register_standard_tools(
    mcp,
    "weather",
    runtime,
    service_name="tollbooth-sample",
    service_version=__version__,
)


# ---------------------------------------------------------------------------
# Domain-specific MCP tools
# ---------------------------------------------------------------------------


@tool
@runtime.paid_tool(GET_CURRENT_WEATHER_UUID)
async def current(
    latitude: float,
    longitude: float,
    npub: PatronNpub = "",
) -> dict[str, Any]:
    """Get current weather conditions for a location.

    Returns temperature, wind speed, and weather code from Open-Meteo.

    Args:
        latitude: Latitude (-90 to 90).
        longitude: Longitude (-180 to 180).
    """
    return await weather.get_current(latitude, longitude)


@tool
@runtime.paid_tool(GET_WEATHER_FORECAST_UUID)
async def forecast(
    latitude: float,
    longitude: float,
    days: int = 7,
    npub: PatronNpub = "",
) -> dict[str, Any]:
    """Get a multi-day weather forecast for a location.

    Returns daily high/low temperatures and precipitation for 1-16 days.

    Args:
        latitude: Latitude (-90 to 90).
        longitude: Longitude (-180 to 180).
        days: Number of forecast days (1-16, default 7).
    """
    return await weather.get_forecast(latitude, longitude, days)


@tool
@runtime.paid_tool(GET_HISTORICAL_WEATHER_UUID)
async def historical(
    latitude: float,
    longitude: float,
    start_date: str,
    end_date: str,
    npub: PatronNpub = "",
) -> dict[str, Any]:
    """Get historical weather data for a location and date range.

    Returns daily temperature and precipitation from Open-Meteo's archived
    model runs, at roughly 2 km and covering 2018 onward.

    Args:
        latitude: Latitude (-90 to 90).
        longitude: Longitude (-180 to 180).
        start_date: Start date (YYYY-MM-DD).
        end_date: End date (YYYY-MM-DD).
    """
    return await weather.get_historical(
        latitude, longitude, start_date, end_date,
    )


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def main() -> None:
    """Main entry point for the server."""
    from tollbooth import validate_operator_tools

    missing = validate_operator_tools(mcp, "weather")
    if missing:
        import sys

        print(
            f"\u26a0 Missing base-catalog tools: {', '.join(missing)}",
            file=sys.stderr,
        )
    mcp.run()


if __name__ == "__main__":
    main()


# ---------------------------------------------------------------------------
# PROBE: does Horizon pass a GET custom route through with a 402 + headers?
# Throwaway experiment for the "payable URL" top-up design. No invoice, no
# sats, no ledger. Remove (or replace with the real SDK route) after testing.
# ---------------------------------------------------------------------------

from starlette.requests import Request
from starlette.responses import PlainTextResponse

PROBE_HEADERS = {
    "WWW-Authenticate": 'L402 macaroon="probe", invoice="probe"',
    "X-Tollbooth-Probe": "1",
    "Cache-Control": "no-store",
}


@mcp.custom_route("/topup", methods=["GET", "HEAD"])
async def topup_probe(request: Request) -> PlainTextResponse:
    """PROBE ONLY: answer 402 with a dummy L402 challenge."""
    return PlainTextResponse(
        "402 probe: payment required (dummy, nothing to pay)\n",
        status_code=402,
        headers=PROBE_HEADERS,
    )
