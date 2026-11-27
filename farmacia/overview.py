"""Summaries of persisted sales, using the pharmacy's business timezone."""

import asyncio
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

import httpx

from farmacia import payments, xano

BUSINESS_TZ = timezone(timedelta(hours=-3))


async def load_summary(token):
    """Load the dashboard without loading unrelated sales-page resources twice."""
    if not token:
        raise ValueError("Entre novamente para consultar a Visão Geral.")
    responses = await asyncio.gather(*(
        xano.request("GET", endpoint, auth_token=token, base_url=xano.XANO_PHARMACY_API_URL)
        for endpoint in ("/venda", "/produto")
    ))
    records = []
    for response, resource in zip(responses, ("vendas", "produtos")):
        if response.status_code != 200:
            raise ValueError(f"Não foi possível atualizar {resource}. Tente novamente em instantes.")
        records.append(xano.response_records(xano.response_data(response), resource))
    warning = ""
    try:
        orders = await payments.get_checkouts(token, all_pages=True)
    except (httpx.RequestError, ValueError):
        orders = []
        warning = "Totais atualizados. Os detalhes dos produtos vendidos estão indisponíveis; tente atualizar novamente."
    return summarize(*records, orders), warning


def currency(value):
    return f"R$ {value:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")


def sale_date(value):
    try:
        if isinstance(value, (int, float)):
            return datetime.fromtimestamp(value / 1000, timezone.utc).astimezone(BUSINESS_TZ)
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return parsed.replace(tzinfo=BUSINESS_TZ) if parsed.tzinfo is None else parsed.astimezone(BUSINESS_TZ)
    except (ValueError, TypeError, OverflowError, OSError):
        return None


def summarize(sales, products, checkouts, now=None):
    today = (now or datetime.now(BUSINESS_TZ)).astimezone(BUSINESS_TZ).date()
    totals = {"today": Decimal(0), "week": Decimal(0), "month": Decimal(0)}
    count = 0
    rows = []
    seen = set()
    paid = {order.get("venda_id"): order for order in checkouts if order.get("status") == "paid"}
    for sale in sales:
        identifier = sale.get("id")
        if not identifier or identifier in seen:
            continue
        seen.add(identifier)
        date = sale_date(sale.get("criado_em") or sale.get("created_at"))
        try:
            amount = Decimal(str(sale.get("valor_total"))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        except (InvalidOperation, ValueError):
            continue
        if not amount.is_finite() or amount < 0:
            continue
        if date and date.date() <= today:
            if date.date() == today:
                totals["today"] += amount
                count += 1
            if today - timedelta(days=6) <= date.date():
                totals["week"] += amount
            if date.year == today.year and date.month == today.month:
                totals["month"] += amount
        order = paid.get(identifier, {})
        items = "; ".join(f"{item.get('quantidade', 0)} × {item.get('nome', 'Produto')}" for item in order.get("itens", []))
        rows.append({"id": str(identifier), "total": currency(amount),
                     "date": date.strftime("%d/%m/%Y %H:%M") if date else "Data indisponível",
                     "items": items or "Consulte os detalhes no histórico de vendas.",
                     "method": {"pix": "PIX", "credito": "Crédito", "debito": "Débito"}.get(
                         sale.get("forma_pagamento"), str(sale.get("forma_pagamento") or "Não informado")),
                     "sort": date.timestamp() if date else 0})
    rows.sort(key=lambda row: (row["sort"], int(row["id"])), reverse=True)
    stock = sum(max(0, int(product.get("estoque_quantidade") or 0)) for product in products)
    return {**{key: currency(value) for key, value in totals.items()},
            "count": f"{count} vendas realizadas", "stock": str(stock),
            "products": f"{len(products)} produtos cadastrados", "rows": rows[:10]}
