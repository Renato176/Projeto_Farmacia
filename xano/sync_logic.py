"""Embed reviewed JavaScript functions into their XanoScript deployment sources."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BLOCK = re.compile(r'code = ("(?:\\.|[^"\\])*")')


def embed(path, predicate, replacement):
    source = path.read_text(encoding="utf-8")
    count = 0

    def replace(match):
        nonlocal count
        code = json.loads(match[1])
        if not predicate(code):
            return match[0]
        count += 1
        return "code = " + json.dumps(replacement(code), ensure_ascii=False)

    result = BLOCK.sub(replace, source)
    if count != 1:
        raise ValueError(f"Expected one matching block in {path.name}, found {count}")
    path.write_text(result, encoding="utf-8")


if __name__ == "__main__":
    reconciliation = (ROOT / "logic/reconciliation.js").read_text(encoding="utf-8").strip()
    for name in ("payments_admin_get.xs", "payments_reconcile_get.xs", "payments_audit_get.xs", "refund_post.xs", "refund_reconcile_post.xs"):
        endpoint = ROOT / "api" / name
        embed(endpoint, lambda s: s == "ADMIN_PERMISSION" or "return isPaymentsAdmin(" in s,
              lambda _: reconciliation + "\nreturn isPaymentsAdmin($var.admin_user_id,$env.PAYMENTS_ADMIN_USER_IDS);")
        if name == "payments_reconcile_get.xs":
            embed(endpoint, lambda s: s == "RECONCILE_PAYMENT" or "return await reconcilePayment(" in s,
                  lambda _: reconciliation + "\nreturn await reconcilePayment($var.checkout,$env.ASAAS_API_KEY);")
    refunds = (ROOT / "logic/refund_payment.js").read_text(encoding="utf-8").strip()
    embed(ROOT / "api/refund_post.xs", lambda s: s == "REQUEST_REFUND" or "return await requestRefund(" in s,
          lambda _: refunds + "\nreturn await requestRefund($var.checkout,$input.valor_centavos,$input.operation_key,$env.ASAAS_API_KEY);")
    embed(ROOT / "api/refund_reconcile_post.xs", lambda s: s == "RECONCILE_REFUND" or "return await reconcileRefund(" in s,
          lambda _: refunds + "\nreturn await reconcileRefund($var.checkout,$var.operation.payload,$env.ASAAS_API_KEY);")
    for logic, endpoint, function, invocation in [
        ("quote.js", "checkout_post.xs", "calculateQuote", "return calculateQuote($input,$var.products,$var.customer);"),
        ("checkout_event.js", "asaas_webhook_post.xs", "normalizeCheckoutEvent", "return normalizeCheckoutEvent($env.$http_headers,$env.ASAAS_WEBHOOK_TOKEN,$input);"),
    ]:
        code = (ROOT / "logic" / logic).read_text(encoding="utf-8").strip()
        embed(ROOT / "api" / endpoint, lambda s, f=function: f"function {f}(" in s,
              lambda _, c=code, i=invocation: c + "\n" + i)

    invoice = (ROOT / "logic/debit_invoice.js").read_text(encoding="utf-8").strip()
    embed(ROOT / "api/checkout_post.xs", lambda s: "https://api-sandbox.asaas.com/v3/checkouts" in s,
          lambda s: invoice + '\nif ($var.checkout.forma_pagamento === "debito") return await createDebitInvoice($var.checkout,$var.customer,$env.ASAAS_API_KEY);\n// CHECKOUT_PROVIDER\n' + s.split("// CHECKOUT_PROVIDER\n")[-1])
    cancellation = (ROOT / "logic/cancel_payment.js").read_text(encoding="utf-8").strip()
    embed(ROOT / "api/checkout_cancel_post.xs", lambda _: True,
          lambda _: cancellation + "\nreturn await cancelProviderCheckout($var.checkout,$env.ASAAS_API_KEY);")
    embed(ROOT / "api/checkout_reconcile_post.xs", lambda s: "findDebitInvoice(" in s,
          lambda _: invoice + "\nreturn await findDebitInvoice($var.checkout,$env.ASAAS_API_KEY);")
