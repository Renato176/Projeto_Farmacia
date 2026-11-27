"""Server-side Asaas adapter. Persistence and stock transactions belong to Xano.

Never call create_checkout with prices supplied by the browser. Its payload must
come from a persisted, authorized quote with stock reserved by the backend.
Creating a checkout does not confirm payment. This module deliberately does not
expose a webhook HTTP endpoint that could acknowledge an unpersisted event.
"""

from dataclasses import dataclass, field
from decimal import Decimal
import hmac
import os
from typing import Any
from urllib.parse import urlencode, urlparse
from uuid import UUID

import httpx


class AsaasError(Exception):
    """A sanitized provider error, safe to present without leaking secrets."""


class AsaasUncertainError(AsaasError):
    """Creation may have reached the provider. Reconcile before retrying."""


@dataclass(frozen=True)
class AsaasConfig:
    api_key: str = field(repr=False)
    environment: str = "sandbox"

    def __post_init__(self):
        if self.environment not in {"sandbox", "production"}:
            raise ValueError("ASAAS_ENVIRONMENT deve ser sandbox ou production.")
        if not self.api_key.strip():
            raise ValueError("Configure ASAAS_API_KEY no ambiente do backend.")

    @classmethod
    def from_env(cls):
        return cls(
            api_key=os.environ.get("ASAAS_API_KEY", ""),
            environment=os.environ.get("ASAAS_ENVIRONMENT", "sandbox"),
        )

    @property
    def api_url(self) -> str:
        host = "api-sandbox.asaas.com" if self.environment == "sandbox" else "api.asaas.com"
        return f"https://{host}/v3"

    def checkout_url(self, checkout_id: str) -> str:
        identifier = str(UUID(checkout_id))
        host = "sandbox.asaas.com" if self.environment == "sandbox" else "asaas.com"
        return f"https://{host}/checkoutSession/show?{urlencode({'id': identifier})}"


@dataclass(frozen=True)
class CheckoutSession:
    id: str
    url: str


def checkout_payload(
    *,
    reference: str,
    total: Decimal,
    billing_type: str,
    return_url: str,
    expires_in_minutes: int = 30,
) -> dict[str, Any]:
    """Build from a server-calculated, persisted sale quote, in BRL.

    One aggregate item keeps the provider amount equal to the rounded quote
    total. The pharmacy must retain the detailed sale items in its database.
    """
    if not isinstance(reference, str) or not reference.strip() or len(reference) > 200:
        raise ValueError("A referência persistida da venda é obrigatória (até 200 caracteres).")
    if (
        not isinstance(total, Decimal)
        or not total.is_finite()
        or total <= 0
        or total.as_tuple().exponent < -2
        or Decimal(str(float(total))) != total
    ):
        raise ValueError("O total deve ser um Decimal positivo com até duas casas decimais.")
    if billing_type not in {"PIX", "CREDIT_CARD"}:
        raise ValueError("O checkout suporta PIX ou cartão de crédito.")
    if type(expires_in_minutes) is not int or not 10 <= expires_in_minutes <= 1440:
        raise ValueError("A expiração deve estar entre 10 e 1440 minutos.")
    parsed = urlparse(return_url)
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("Configure uma URL de retorno HTTPS sem credenciais, query ou fragmento.")
    return {
        "billingTypes": [billing_type],
        "chargeTypes": ["DETACHED"],
        "minutesToExpire": expires_in_minutes,
        "externalReference": reference,
        "callback": {
            "successUrl": f"{return_url}?pagamento=retorno",
            "cancelUrl": f"{return_url}?pagamento=cancelado",
            "expiredUrl": f"{return_url}?pagamento=expirado",
        },
        "items": [{"name": "Compra DROGA-NONIMO", "quantity": 1, "value": float(total)}],
    }


class AsaasClient:
    def __init__(self, config: AsaasConfig, *, transport: httpx.AsyncBaseTransport | None = None):
        self.config = config
        self._transport = transport

    async def create_checkout(self, payload: dict[str, Any]) -> CheckoutSession:
        """Send once. Unknown outcomes must be reconciled, never blindly retried."""
        try:
            async with httpx.AsyncClient(transport=self._transport, timeout=20.0) as client:
                response = await client.post(
                    f"{self.config.api_url}/checkouts",
                    headers={
                        "access_token": self.config.api_key,
                        "User-Agent": "DROGA-NONIMO/1.0",
                    },
                    json=payload,
                )
        except httpx.RequestError:
            raise AsaasUncertainError(
                "Não foi possível confirmar a criação do pagamento. Concilie antes de repetir."
            ) from None
        if response.status_code >= 500:
            raise AsaasUncertainError(
                "O provedor apresentou uma falha. Concilie a criação antes de repetir."
            )
        if response.status_code not in {200, 201}:
            # Provider bodies can contain submitted data; do not expose them.
            raise AsaasError(f"O Asaas recusou a criação do checkout (HTTP {response.status_code}).")
        try:
            data = response.json()
            identifier = data["id"]
            if not isinstance(identifier, str):
                raise ValueError
            url = self.config.checkout_url(identifier)
        except (ValueError, KeyError, TypeError, AttributeError):
            raise AsaasUncertainError(
                "O Asaas não retornou um checkout válido. Concilie antes de repetir."
            ) from None
        return CheckoutSession(id=identifier, url=url)


@dataclass(frozen=True)
class CheckoutEvent:
    event_id: str
    checkout_id: str
    status: str


def authenticated_checkout_event(
    payload: Any, *, received_token: str, expected_token: str
) -> CheckoutEvent | None:
    """Authenticate and normalize only; the caller MUST durably persist before ACK.

    Deduplicate event_id in the database. Match checkout_id to an existing sale;
    externalReference and browser callbacks are never sufficient authorization.
    """
    if not 32 <= len(expected_token) <= 255 or any(c.isspace() for c in expected_token):
        raise ValueError("Configure um token de webhook independente com 32 a 255 caracteres.")
    if not hmac.compare_digest(received_token.encode(), expected_token.encode()):
        raise PermissionError("Webhook não autenticado.")
    statuses = {
        "CHECKOUT_CREATED": "pending",
        "CHECKOUT_PAID": "paid",
        "CHECKOUT_CANCELED": "canceled",
        "CHECKOUT_EXPIRED": "expired",
    }
    if not isinstance(payload, dict):
        raise ValueError("Evento inválido.")
    status = statuses.get(payload.get("event")) if isinstance(payload.get("event"), str) else None
    if status is None:
        return None
    event_id = payload.get("id")
    checkout = payload.get("checkout")
    if not isinstance(event_id, str) or not event_id.strip() or not isinstance(checkout, dict):
        raise ValueError("Evento sem identificadores válidos.")
    checkout_id = checkout.get("id")
    if not isinstance(checkout_id, str):
        raise ValueError("Checkout sem identificador válido.")
    try:
        UUID(checkout_id)
    except ValueError:
        raise ValueError("Checkout sem identificador válido.") from None
    return CheckoutEvent(event_id=event_id, checkout_id=checkout_id, status=status)
