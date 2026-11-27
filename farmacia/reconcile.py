"""Read-only administrative reconciliation, retaining partial audit results."""

import argparse
import asyncio
from datetime import datetime, timezone
import getpass
import json
from pathlib import Path
from typing import Any

from farmacia import xano


FINANCIAL_FIELDS = {
    "pedido_id", "payment_id", "provider_status", "result", "financial_status",
    "total_centavos", "estornado_centavos", "estorno_pendente_centavos",
    "saldo_apos_estorno_centavos", "chargeback_status", "chargeback_reason", "reason", "http",
}


async def collect(token: str, *, request=None, interval: float = 5.0, sleep=asyncio.sleep) -> dict[str, Any]:
    """Never mutates orders/refunds. An incomplete scan never reports success."""
    if not token.strip():
        raise ValueError("Autenticação administrativa necessária.")
    transport = request or xano.request

    async def call(*args, **kwargs):
        # Xano Free allows ten requests per twenty seconds, shared by the app.
        await sleep(interval)
        for attempt in range(3):
            response = await transport(*args, **kwargs)
            if response.status_code != 429 or attempt == 2:
                return response
            # GET only: wait for the shared quota window, never retry a mutation.
            await sleep(30.0)
    report: dict[str, Any] = {
        "started_at": datetime.now(timezone.utc).isoformat(),
        "environment": "sandbox", "complete": False, "pages": 0,
        "orders": [], "error": None,
    }
    seen: set[int] = set()
    page = 1
    try:
        while True:
            response = await call(
                "GET", "/admin/pagamentos", params={"page": page},
                auth_token=token, base_url=xano.XANO_PHARMACY_API_URL,
            )
            if response.status_code != 200:
                raise ValueError("admin_http_" + str(response.status_code))
            body = xano.response_data(response)
            if (not isinstance(body, dict) or type(body.get("page")) is not int
                    or body["page"] != page or not isinstance(body.get("pedidos"), list)):
                raise ValueError("invalid_page")
            report["pages"] += 1
            for order in body["pedidos"]:
                identifier = order.get("id") if isinstance(order, dict) else None
                if type(identifier) is not int or identifier < 1 or identifier in seen:
                    raise ValueError("invalid_or_duplicate_order")
                seen.add(identifier)
                if order.get("ambiente") != "sandbox":
                    raise ValueError("environment_mismatch")
                # Persist only selected identifiers/state, never raw provider payloads.
                entry = {"pedido_id": identifier, "status": order.get("status"),
                         "venda_id": order.get("venda_id"), "comparison": None}
                report["orders"].append(entry)
                result = await call(
                    "GET", "/admin/pagamentos/conciliar", params={"pedido_id": identifier},
                    auth_token=token, base_url=xano.XANO_PHARMACY_API_URL, timeout=25.0,
                )
                if result.status_code != 200:
                    raise ValueError("comparison_http_" + str(result.status_code))
                comparison = xano.response_data(result)
                if (not isinstance(comparison, dict) or type(comparison.get("pedido_id")) is not int
                        or comparison["pedido_id"] != identifier
                        or comparison.get("result") not in {"matched", "manual_review", "unavailable"}):
                    raise ValueError("invalid_comparison")
                entry["comparison"] = {k: comparison[k] for k in FINANCIAL_FIELDS if k in comparison}
            next_page = body.get("next_page")
            if next_page is None:
                report["complete"] = True
                break
            if type(next_page) is not int or next_page != page + 1 or next_page > 10000:
                raise ValueError("invalid_pagination")
            page = next_page
    except Exception as exc:
        # Exception messages from HTTP clients may contain credentials or raw payloads.
        known = str(exc) if isinstance(exc, ValueError) else "network_or_runtime_failure"
        report["error"] = known if known.startswith(("admin_http_", "comparison_http_")) or known in {
            "invalid_page", "invalid_or_duplicate_order", "environment_mismatch",
            "invalid_comparison", "invalid_pagination",
        } else "network_or_runtime_failure"
    report["finished_at"] = datetime.now(timezone.utc).isoformat()
    report["needs_review"] = sum(
        entry["comparison"] is None or entry["comparison"].get("result") != "matched"
        for entry in report["orders"]
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Conciliação administrativa Sandbox, somente leitura.")
    parser.add_argument("--output", required=True, type=Path, help="Novo arquivo JSON para auditoria.")
    args = parser.parse_args()
    # Never accept tokens as command arguments or write them to the audit file.
    token = getpass.getpass("Token Xano do administrador (oculto): ")
    report = asyncio.run(collect(token))
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(f"Pedidos: {len(report['orders'])}; revisão: {report['needs_review']}; completa: {report['complete']}")
    return 0 if report["complete"] and not report["needs_review"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
