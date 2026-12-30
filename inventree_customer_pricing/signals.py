"""Keep InvenTree's own sale prices in step with customer prices.

InvenTree reloads plugin modules while it runs, which replaces the model classes.
A receiver tied to one class then never fires again, so these receivers listen to
every model and recognise their own by name.
"""

from django.db import transaction
from django.db.models.signals import post_delete, post_save

PRICE_LIST = "inventree_customer_pricing.customerpricelist"
PRICE_BREAK = "inventree_customer_pricing.customerpricebreak"


def _label(model) -> str:
    """Return the name of a live model, or nothing for a migration's copy of it."""

    meta = getattr(model, "_meta", None)
    if meta is None or getattr(model, "__module__", "") == "__fake__":
        return ""
    return meta.label_lower


def _queue_sync(part_id: int) -> None:
    """Run sync after the surrounding database transaction commits."""

    def sync():
        # Imported late, so a reload never leaves an outdated copy in use.
        from .native_sync import sync_part_sale_prices_safely

        sync_part_sale_prices_safely(part_id)

    transaction.on_commit(sync)


def _part_id_of_break(price_break) -> int | None:
    """Return the part of a price break, unless its price list is already gone."""

    from django.core.exceptions import ObjectDoesNotExist

    try:
        return price_break.price_list.part_id
    except ObjectDoesNotExist:
        return None


def pricing_saved(sender, instance, created=False, raw=False, **kwargs):
    """Synchronize after a price list or one of its tiers was saved."""

    label = _label(sender)
    if raw or label not in (PRICE_LIST, PRICE_BREAK):
        # "raw" is a data import, which brings the sale prices along itself.
        return

    if label == PRICE_BREAK:
        part_id = _part_id_of_break(instance)
    elif created and not instance.breaks.exists():
        return
    else:
        part_id = instance.part_id

    if part_id is not None:
        _queue_sync(part_id)


def pricing_deleted(sender, instance, origin=None, **kwargs):
    """Synchronize after a price list or one of its tiers was deleted."""

    label = _label(sender)
    if label == PRICE_LIST:
        _queue_sync(instance.part_id)
    elif label == PRICE_BREAK and _label(type(origin)) != PRICE_LIST:
        # Tiers that go together with their list are covered by the list itself.
        part_id = _part_id_of_break(instance)
        if part_id is not None:
            _queue_sync(part_id)


def connect() -> None:
    """Connect the receivers once, replacing those from before a reload."""

    for signal, receiver, uid in (
        (post_save, pricing_saved, "customer_pricing_saved"),
        (post_delete, pricing_deleted, "customer_pricing_deleted"),
    ):
        signal.disconnect(dispatch_uid=uid)
        signal.connect(receiver, dispatch_uid=uid, weak=False)


connect()
