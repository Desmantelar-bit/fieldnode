from __future__ import annotations

from decimal import Decimal
from django.db import transaction
from django.utils import timezone

from api_tcc.models import Part, PurchaseRequest, StockItem, StockMovement, WorkOrder


def _requirements(order):
    prescription = getattr(getattr(order, "decision", None), "prescription", None)
    data = prescription.payload if prescription else {}
    requirements = data.get("estoque", {}).get("pecas") if isinstance(data, dict) else None
    if requirements is None:
        requirements = data.get("procedimento", {}).get("pecas", []) if isinstance(data, dict) else []
    return requirements if isinstance(requirements, list) else []


@transaction.atomic
def reserve_work_order(order: WorkOrder, user):
    requirements = _requirements(order)
    missing, allocations = [], []
    for raw in requirements:
        if isinstance(raw, str):
            sku, quantity, required = raw, Decimal("1"), True
        elif isinstance(raw, dict):
            sku, quantity, required = raw.get("sku"), Decimal(str(raw.get("quantity", 1))), raw.get("is_required", raw.get("required", True))
        else:
            continue
        if not sku or not required:
            continue
        part = Part.objects.filter(organization=order.machine.organization, sku=sku, active=True).first()
        items = list(StockItem.objects.select_for_update().filter(organization=order.machine.organization, part=part).order_by("id")) if part else []
        available = sum((item.available_quantity for item in items), Decimal("0"))
        if not part or available < quantity:
            missing.append({"sku": sku, "requested": str(quantity), "available": str(available)})
        else:
            allocations.append((part, items, quantity))
    if missing:
        for item in missing:
            part = Part.objects.filter(organization=order.machine.organization, sku=item["sku"]).first()
            if part:
                PurchaseRequest.objects.get_or_create(organization=order.machine.organization, part=part, work_order=order, status=PurchaseRequest.Status.ABERTA, defaults={"quantity_requested": Decimal(item["requested"]) - Decimal(item["available"]), "reason": "Peça obrigatória indisponível para a OS.", "requested_by": user})
        return {"ready": False, "missing": missing}
    for part, items, quantity in allocations:
        remaining = quantity
        for item in items:
            take = min(remaining, item.available_quantity)
            if take <= 0:
                continue
            item.quantity_reserved += take
            item.save(update_fields=["quantity_reserved", "updated_at"])
            StockMovement.objects.create(organization=order.machine.organization, part=part, stock_item=item, movement_type=StockMovement.Type.RESERVA, quantity=take, work_order=order, performed_by=user, occurred_at=timezone.now(), idempotency_key=f"reserve:{order.pk}:{item.pk}", reason="Reserva atômica na preparação da OS.")
            remaining -= take
            if remaining <= 0:
                break
    return {"ready": True, "missing": []}
