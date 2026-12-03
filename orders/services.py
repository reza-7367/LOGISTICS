from django.db import transaction
from django.db.models import F, Max
from django.core.exceptions import PermissionDenied, ValidationError
from django.utils import timezone
import hashlib
import json

from stores.models import (
    Product, Store, StoreCourierNomination, StoreMembership, StorePackageHandover, StoreWeeklyHours,
)

from .models import (
    Order, OrderItem, VendorOrder, VendorOrderFulfillmentAuthorization,
)


class PaymentError(Exception):
    """پرداخت نهایی نشد؛ product_ids محصولاتی‌اند که مشکل موجودی/فعال‌بودن دارند."""

    def __init__(self, message, product_ids=()):
        super().__init__(message)
        self.product_ids = list(product_ids)


def finalize_payment(order):
    """
    پرداخت اتمیک سفارش مادر.
    هیچ مرسوله لغوشده‌ای قابل پرداخت نیست و پرداخت جزئی پشتیبانی نمی‌شود.
    """
    with transaction.atomic():
        locked_order = Order.objects.select_for_update().get(pk=order.pk)

        # idempotency: اگر درخواست دیگری قبلاً پرداخت را نهایی کرده باشد.
        if locked_order.paid:
            order.refresh_from_db()
            return order

        vendor_orders = list(
            VendorOrder.objects.select_for_update()
            .filter(order_id=locked_order.pk)
            .order_by('pk')
        )

        if not vendor_orders:
            raise PaymentError('این سفارش هیچ مرسوله‌ی قابل پرداختی ندارد.')

        if any(vo.status == 'cancelled' for vo in vendor_orders):
            raise PaymentError(
                'این سفارش دارای مرسوله‌ی لغوشده است و پرداخت کل سفارش امکان‌پذیر نیست.'
            )

        vendor_order_ids = [vo.pk for vo in vendor_orders]
        items = list(
            OrderItem.objects.filter(vendor_order_id__in=vendor_order_ids)
            .order_by('product_id', 'pk')
        )

        quantities = {}
        for item in items:
            quantities[item.product_id] = (
                quantities.get(item.product_id, 0) + item.quantity
            )

        product_ids = sorted(quantities)
        store_ids = sorted({item.product.store_id for item in items})

        # ترتیب قفل منابع وابسته: Store سپس Product؛ هر دو با ترتیب pk.
        stores = {
            store.pk: store
            for store in Store.objects.select_for_update()
            .filter(pk__in=store_ids)
            .order_by('pk')
        }
        products = {
            product.pk: product
            for product in Product.objects.select_for_update()
            .filter(pk__in=product_ids)
            .order_by('pk')
        }

        # ابتدا همه‌ی کالاها و فروشگاه‌ها اعتبارسنجی می‌شوند.
        for item in items:
            product = products.get(item.product_id)
            store = stores.get(product.store_id) if product else None

            if (
                product is None
                or store is None
                or not product.is_active
                or not store.is_active
                or not store.is_open
            ):
                raise PaymentError(
                    f'محصول «{item.product.name}» دیگر قابل سفارش نیست.',
                    [item.product_id],
                )

        # موجودی هر محصول فقط یک‌بار و با شرط کافی بودن کسر می‌شود.
        for product_id in product_ids:
            quantity = quantities[product_id]
            updated = Product.objects.filter(
                pk=product_id,
                stock__gte=quantity,
            ).update(stock=F('stock') - quantity)

            if not updated:
                product = products[product_id]
                raise PaymentError(
                    f'متأسفانه محصول «{product.name}» در حین خرید شما به اتمام رسید '
                    'یا موجودی آن کافی نیست.',
                    [product_id],
                )

        # پرداخت تنها پس از اعتبارسنجی و کسر موفق همه‌ی موجودی‌ها ثبت می‌شود.
        locked_order.paid = True
        locked_order.save(update_fields=['paid'])

    order.refresh_from_db()
    return order


def cancel_unpaid_order(order, by=None, reason=''):
    """
    لغو امن همه‌ی مرسوله‌های سفارش پرداخت‌نشده.
    اگر پرداخت هم‌زمان قبلاً موفق شده باشد، هیچ مرسوله‌ای لغو نمی‌شود.
    """
    with transaction.atomic():
        locked_order = Order.objects.select_for_update().get(pk=order.pk)

        if locked_order.paid:
            return False

        vendor_orders = list(
            VendorOrder.objects.select_for_update()
            .filter(order_id=locked_order.pk)
            .order_by('pk')
        )

        for vendor_order in vendor_orders:
            vendor_order.change_status('cancelled', by=by, reason=reason)

    return True



def _require_fulfillment_authorization_actor(*, actor, store):
    allowed = StoreMembership.objects.filter(
        store=store,
        user=actor,
        is_active=True,
    ).filter(
        models_q_manager_or_owner(actor)
    ).exists()
    if not allowed:
        raise PermissionDenied(
            "صدور یا لغو مجوز انجام فقط برای مالک واقعی یا مدیر فروشگاه مجاز است."
        )


def models_q_manager_or_owner(actor):
    from django.db.models import Q
    return (
        Q(role=StoreMembership.Role.MANAGER)
        | Q(
            role=StoreMembership.Role.OWNER,
            store__vendor__user_id=actor.pk,
        )
    )


def _fulfillment_snapshot(*, order, vendor_order, store):
    if not store.is_active:
        raise ValidationError("فروشگاه تأییدشده و فعال نیست.")
    if store.courier_responsibility not in {
        Store.COURIER_RESPONSIBILITY_STORE,
        Store.COURIER_RESPONSIBILITY_PINMARKET,
    }:
        raise ValidationError(
            "مسئول تحویل فروشگاه صریحاً تعیین نشده است؛ از قیمت ارسال نمی‌توان آن را استنتاج کرد."
        )

    weekly_hours = list(
        StoreWeeklyHours.objects.filter(store=store).order_by("day_of_week")
    )
    if len(weekly_hours) != 7 or {row.day_of_week for row in weekly_hours} != set(range(7)):
        raise ValidationError(
            "برنامه هفتگی معتبر فروشگاه برای صدور مجوز انجام کامل نیست."
        )

    nomination = None
    if store.courier_responsibility == Store.COURIER_RESPONSIBILITY_STORE:
        nomination = StoreCourierNomination.objects.select_for_update().filter(
            store=store,
            status=StoreCourierNomination.Status.ACTIVE,
        ).first()
        if nomination is None:
            raise ValidationError(
                "فروشگاه پیک اختصاصی را انتخاب کرده اما پیک معتبری معرفی نکرده است."
            )

    order_items = list(
        OrderItem.objects.filter(vendor_order=vendor_order).order_by("pk")
    )
    if not order_items:
        raise ValidationError("مرسوله فاقد اقلام سفارش است.")

    product_ids = sorted({item.product_id for item in order_items})
    products = {
        product.pk: product
        for product in Product.objects.select_for_update()
        .filter(pk__in=product_ids)
        .order_by("pk")
    }
    if len(products) != len(product_ids):
        raise ValidationError("یکی از محصولات مرسوله دیگر در دسترس نیست.")

    snapshot_items = []
    for item in order_items:
        product = products[item.product_id]
        if product.store_id != store.pk:
            raise ValidationError("مرسوله شامل محصول متعلق به فروشگاه دیگری است.")
        snapshot_items.append({
            "order_item_id": item.pk,
            "product_id": product.pk,
            "product_name": product.name,
            "unit": product.unit,
            "unit_price": str(item.price),
            "quantity": item.quantity,
        })

    def time_value(value):
        return value.isoformat() if value is not None else None

    snapshot = {
        "schema": "pinmarket.vendor-order-fulfillment/v1",
        "order": {
            "id": order.pk,
            "recipient_first_name": order.first_name,
            "recipient_last_name": order.last_name,
            "recipient_phone": order.phone_number,
            "address_title": order.address_title,
            "address": order.address,
            "latitude": str(order.latitude) if order.latitude is not None else None,
            "longitude": str(order.longitude) if order.longitude is not None else None,
        },
        "vendor_order": {
            "id": vendor_order.pk,
            "store_id": store.pk,
            "status_at_authorization": vendor_order.status,
            "delivery_fee": str(vendor_order.delivery_fee),
            "delivery_distance_km": (
                str(vendor_order.delivery_distance_km)
                if vendor_order.delivery_distance_km is not None else None
            ),
        },
        "store": {
            "id": store.pk,
            "name": store.name,
            "address": store.address,
            "phone_number": store.phone_number,
            "latitude": str(store.latitude) if store.latitude is not None else None,
            "longitude": str(store.longitude) if store.longitude is not None else None,
            "manual_open": store.is_open,
            "operating_hours_revision": store.operating_hours_revision,
            "preparation_minutes": store.preparation_minutes,
            "courier_responsibility": store.courier_responsibility,
            "courier_nomination": (
                {
                    "version": nomination.version,
                    "courier_principal_ref": nomination.courier_principal_ref,
                } if nomination else None
            ),
            "weekly_hours": [
                {
                    "day_of_week": row.day_of_week,
                    "status": row.status,
                    "opening_time": time_value(row.opening_time),
                    "closing_time": time_value(row.closing_time),
                    "opening_time2": time_value(row.opening_time2),
                    "closing_time2": time_value(row.closing_time2),
                }
                for row in weekly_hours
            ],
        },
        "items": snapshot_items,
    }
    canonical = json.dumps(
        snapshot, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    return snapshot, hashlib.sha256(canonical.encode("utf-8")).hexdigest()


@transaction.atomic
def authorize_vendor_order_fulfillment(*, actor, vendor_order, idempotency_key):
    """
    Explicitly authorize one immutable VendorOrder fulfillment generation.
    Payment and status are preconditions, never substitutes for this record.
    """
    key = (idempotency_key or "").strip()
    if not key or len(key) > 128:
        raise ValidationError({"idempotency_key": "کلید یکتای عملیات الزامی و نامعتبر است."})

    locked_order = Order.objects.select_for_update().get(pk=vendor_order.order_id)
    locked_vendor_order = VendorOrder.objects.select_for_update().get(pk=vendor_order.pk)
    store = Store.objects.select_for_update().get(pk=locked_vendor_order.store_id)
    _require_fulfillment_authorization_actor(actor=actor, store=store)

    replay = VendorOrderFulfillmentAuthorization.objects.select_for_update().filter(
        idempotency_key=key
    ).first()
    if replay:
        if (
            replay.vendor_order_id != locked_vendor_order.pk
            or replay.authorized_by_id != actor.pk
        ):
            raise ValidationError(
                "این کلید عملیات قبلاً برای درخواست دیگری استفاده شده است."
            )
        return replay

    if not locked_order.paid:
        raise ValidationError("سفارش باید پیش از صدور مجوز انجام، پرداخت شده باشد.")
    if locked_vendor_order.status != "processing":
        raise ValidationError(
            "صدور مجوز انجام فقط پس از پذیرش مرسوله و شروع آماده‌سازی مجاز است."
        )

    active = VendorOrderFulfillmentAuthorization.objects.select_for_update().filter(
        vendor_order=locked_vendor_order,
        status=VendorOrderFulfillmentAuthorization.Status.ACTIVE,
    ).first()
    if active:
        raise ValidationError(
            "برای این مرسوله از قبل مجوز فعال وجود دارد؛ مجوز تکراری صادر نمی‌شود."
        )

    snapshot, snapshot_hash = _fulfillment_snapshot(
        order=locked_order,
        vendor_order=locked_vendor_order,
        store=store,
    )
    generation = (
        VendorOrderFulfillmentAuthorization.objects.filter(
            vendor_order=locked_vendor_order
        ).aggregate(value=Max("generation"))["value"] or 0
    ) + 1

    authorization = VendorOrderFulfillmentAuthorization(
        vendor_order=locked_vendor_order,
        generation=generation,
        idempotency_key=key,
        status=VendorOrderFulfillmentAuthorization.Status.ACTIVE,
        snapshot=snapshot,
        snapshot_sha256=snapshot_hash,
        authorized_by=actor,
    )
    authorization._allow_creation = True
    try:
        authorization.save(force_insert=True)
    finally:
        authorization._allow_creation = False
    authorization.record_lifecycle_event(
        event_type="authorization.activated",
        lifecycle_version=1,
        occurred_at=authorization.authorized_at,
    )
    return authorization


@transaction.atomic
def revoke_vendor_order_fulfillment_authorization(
    *, actor, vendor_order, generation, reason=""
):
    """Revoke one exact authorization before dispatch; does not change stock or custody."""
    locked_order = Order.objects.select_for_update().get(pk=vendor_order.order_id)
    locked_vendor_order = VendorOrder.objects.select_for_update().get(pk=vendor_order.pk)
    store = Store.objects.select_for_update().get(pk=locked_vendor_order.store_id)
    _require_fulfillment_authorization_actor(actor=actor, store=store)

    authorization = VendorOrderFulfillmentAuthorization.objects.select_for_update().filter(
        vendor_order=locked_vendor_order,
        generation=generation,
    ).first()
    if authorization is None:
        raise ValidationError("نسل مجوز انجام پیدا نشد.")
    if authorization.status == VendorOrderFulfillmentAuthorization.Status.REVOKED:
        return authorization
    if locked_vendor_order.status in {"shipped", "completed"}:
        raise ValidationError(
            "پس از تحویل بسته به پیک، مجوز انجام قابل لغو نیست؛ وضعیت فیزیکی باید جداگانه رسیدگی شود."
        )

    # Handover and revocation share the Order -> VendorOrder -> Store ->
    # Authorization lock order. A Store handover on this exact generation
    # blocks revocation even if VendorOrder remains in "processing".
    # This Store assertion is not Courier arrival/receipt or Logistics Custody.
    if StorePackageHandover.objects.select_for_update().filter(
        fulfillment_authorization=authorization,
    ).exists():
        raise ValidationError(
            "برای این نسل مجوز، تحویل بسته توسط فروشگاه ثبت شده است؛ لغو مجوز تا تعیین تکلیف فیزیکی مجاز نیست."
        )

    authorization.revoke(actor=actor, reason=reason)
    return authorization
