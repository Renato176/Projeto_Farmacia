"""Validated, authenticated client for the Xano checkout contracts."""

from typing import Any
from urllib.parse import urlparse, parse_qs
from uuid import UUID
import re

from farmacia import xano


CHECKOUT_STATUSES = {"creating", "pending", "uncertain", "paid", "failed", "canceled", "expired", "manual_review"}
OPEN_STATUSES = {"creating", "pending", "uncertain", "manual_review"}


def validated_checkout(data: Any) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise ValueError("O Xano não retornou um pedido válido.")
    identifier = data.get("pedido_id", data.get("id"))
    total = data.get("total_centavos")
    status = data.get("status")
    if type(identifier) is not int or identifier < 1 or type(total) is not int or total < 1 or not isinstance(status, str) or status not in CHECKOUT_STATUSES:
        raise ValueError("O Xano retornou um estado de pagamento inválido.")
    sale_id = data.get("venda_id")
    if status == "paid" and (type(sale_id) is not int or sale_id < 1):
        raise ValueError("O pagamento não contém uma venda confirmada.")
    url = data.get("checkout_url") or ""
    if not isinstance(url, str):
        raise ValueError("Link de pagamento inválido.")
    if url:
        parsed = urlparse(url)
        invoice = (parsed.scheme == "https" and parsed.netloc == "sandbox.asaas.com"
                   and re.fullmatch(r"/i/[A-Za-z0-9_-]{6,100}", parsed.path)
                   and not parsed.query and not parsed.fragment)
        query = parse_qs(parsed.query)
        if not invoice:
            try:
                UUID(query["id"][0])
            except (KeyError, ValueError, IndexError):
                raise ValueError("Link de pagamento inválido.") from None
            if parsed.scheme != "https" or parsed.netloc != "sandbox.asaas.com" or parsed.path != "/checkoutSession/show" or parsed.fragment or set(query) != {"id"} or len(query["id"]) != 1:
                raise ValueError("O link não pertence ao checkout Sandbox do Asaas.")
    return {**data, "id": identifier, "checkout_url": url}


async def get_checkouts(token: str, *, pedido_id: int = 0, idempotency_key: str = "", all_pages: bool = False) -> list[dict[str, Any]]:
    if not token:
        raise ValueError("Entre novamente para consultar o pagamento.")
    params: dict[str, Any] = {}
    if pedido_id:
        params["pedido_id"] = pedido_id
    elif idempotency_key:
        params["idempotency_key"] = idempotency_key
    records = []
    seen = set()
    page = 1
    while True:
        query = {**params, **({"page": page} if page > 1 else {})}
        response = await xano.request("GET", "/venda/checkout", params=query,
                                      auth_token=token, base_url=xano.XANO_PHARMACY_API_URL)
        if response.status_code != 200:
            raise ValueError("Não foi possível consultar os pagamentos no Xano.")
        data = xano.response_data(response)
        if not isinstance(data, dict) or not isinstance(data.get("pedidos"), list):
            raise ValueError("O Xano retornou uma lista de pagamentos inválida.")
        for row in data["pedidos"]:
            record = validated_checkout(row)
            if record["id"] not in seen:
                records.append(record)
                seen.add(record["id"])
        next_page = data.get("next_page")
        if not all_pages or pedido_id or idempotency_key or next_page is None:
            break
        if type(next_page) is not int or next_page != page + 1 or next_page > 100:
            raise ValueError("A consulta de pagamentos não pôde ser concluída. Confira a paginação no Xano.")
        page = next_page
    if pedido_id and any(row["id"] != pedido_id for row in records):
        raise ValueError("O Xano retornou outro pedido na consulta de pagamento.")
    if idempotency_key and not pedido_id and any(row.get("idempotency_key") != idempotency_key for row in records):
        raise ValueError("O Xano não confirmou a chave do pedido consultado.")
    return records
