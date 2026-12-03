import hashlib
import json
import uuid

from django.db import models, transaction
from django.db.models import F
from django.core.exceptions import ValidationError
from django.utils import timezone
from stores.models import Store
from stores.models import Product
from stores.models import StorePackageHandover
from django.conf import settings

class Order(models.Model):
    """سفارش مادر (کل سبد خرید کاربر به عنوان یک تراکنش واحد)"""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True, related_name='orders', verbose_name='کاربر')
    first_name = models.CharField(max_length=50, verbose_name='نام')
    last_name = models.CharField(max_length=50, verbose_name='نام خانوادگی')
    phone_number = models.CharField(max_length=15, verbose_name='شماره تماس')
    address = models.TextField(verbose_name='آدرس دقیق')
    
    created = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ثبت')
    paid = models.BooleanField(default=False, verbose_name='پرداخت شده')
    # عنوان آدرس انتخاب‌شده/ذخیره‌شده (منزل، محل کار، ...)؛ برای آدرس دستیِ ذخیره‌نشده خالی است
    address_title = models.CharField(max_length=30, blank=True, default='', verbose_name='عنوان آدرس')
    # نقطه‌ی تحویل روی نقشه (اختیاری) برای فروشنده/پیک
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True, verbose_name='عرض جغرافیایی تحویل')
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True, verbose_name='طول جغرافیایی تحویل')

    class Meta:
        ordering = ['-created']
        verbose_name = 'سفارش مادر'
        verbose_name_plural = 'سفارش‌های مادر'

    def __str__(self):
        return f'سفارش مادر شماره {self.id}'

    def get_items_cost(self):
        return sum(v.get_items_cost() for v in self.vendor_orders.all())

    def get_delivery_cost(self):
        return sum(v.delivery_fee for v in self.vendor_orders.all())

    def get_total_cost(self):
        # جمع کل قابل پرداخت: کالاها + هزینه‌ی ارسال همه‌ی مرسوله‌ها
        return sum(sub_order.get_total_cost() for sub_order in self.vendor_orders.all())

    @property
    def has_location(self):
        return self.latitude is not None and self.longitude is not None

    @property
    def map_url(self):
        if not self.has_location:
            return ''
        return f'https://www.openstreetmap.org/?mlat={self.latitude}&mlon={self.longitude}#map=17/{self.latitude}/{self.longitude}'


class VendorOrder(models.Model):
    """زیرسفارش / مرسوله اختصاصی هر فروشگاه"""
    order = models.ForeignKey(Order, related_name='vendor_orders', on_delete=models.CASCADE, verbose_name='سفارش مادر')
    store = models.ForeignKey(Store, related_name='vendor_orders', on_delete=models.CASCADE, verbose_name='فروشگاه')
    
    STATUS_CHOICES = (
        ('pending', 'در حال بررسی'),
        ('processing', 'در حال آماده‌سازی'),
        ('shipped', 'ارسال شده'),
        ('completed', 'تحویل داده شده'),
        ('cancelled', 'لغو شده'),
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='وضعیت مرسوله')
    created = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ثبت') # اضافه شد
    # مشتری موقع ثبت سفارش قبول کرده که چون فروشگاه بسته بود، سفارش در اولین ساعت کاری ارسال شود
    deliver_at_opening = models.BooleanField(default=False, verbose_name='ارسال در اولین ساعت کاری')
    # هزینه‌ی ارسال این فروشگاه (در لحظه‌ی ثبت سفارش محاسبه و ثابت می‌شود) و فاصله‌ی تا مقصد
    delivery_fee = models.DecimalField(max_digits=10, decimal_places=0, default=0, verbose_name='هزینه‌ی ارسال')
    delivery_distance_km = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True, verbose_name='فاصله‌ی تا مقصد (کیلومتر)')

    class Meta:
        verbose_name = 'مرسوله فروشگاهی'
        verbose_name_plural = 'مرسوله‌های فروشگاهی'

    # گذارها فقط رو به جلو هستند. لغو فقط پیش از تحویل بسته به پیک مجاز است؛
    # پس از shipped، هر بازگشت فیزیکی باید جداگانه دریافت/بازرسی و تعیین تکلیف موجودی شود.
    ALLOWED_TRANSITIONS = {
        'pending': {'processing', 'cancelled'},
        'processing': {'shipped', 'cancelled'},
        'shipped': {'completed'},
        'completed': set(),
        'cancelled': set(),
    }

    # علت‌های آماده‌ی لغو؛ علت نهایی به مشتری نمایش داده می‌شود
    CANCEL_REASONS = (
        ('out_of_stock', 'اتمام موجودی کالا'),
        ('store_closed', 'عدم امکان ارسال در این زمان (بسته بودن فروشگاه)'),
        ('out_of_range', 'آدرس خارج از محدوده‌ی ارسال فروشگاه'),
        ('unreachable', 'عدم دسترسی به مشتری یا آدرس نامعتبر'),
        ('customer_request', 'درخواست مشتری'),
        ('other', 'سایر موارد (توضیح دهید)'),
    )
    cancel_reason = models.CharField(max_length=300, blank=True, default='', verbose_name='علت لغو')

    # برچسب و ظاهر دکمه‌های صفحه‌ی جزئیات برای هر گذار: (برچسب، رنگ، نیازمند تأیید، برگشت به عقب؟)
    ACTION_UI = {
        ('pending', 'processing'): ('بررسی شد — شروع آماده‌سازی', 'btn-info', False, False),
        ('processing', 'shipped'): ('ارسال شد', 'btn-primary', False, False),
        ('shipped', 'completed'): ('تحویل داده شد', 'btn-success', False, False),
        ('pending', 'cancelled'): ('لغو مرسوله', 'btn-danger', True, False),
        ('processing', 'cancelled'): ('لغو مرسوله', 'btn-danger', True, False),
    }

    TARGET_ICONS = {
        'processing': 'bi-search', 'shipped': 'bi-truck', 'completed': 'bi-box-seam', 'cancelled': 'bi-x-circle-fill',
    }

    def available_actions(self):
        """دکمه‌های مجازِ تغییر وضعیت از وضعیت فعلی (به ترتیب: جلو، بعد برگشت، بعد لغو)."""
        actions = []
        for target in self.ALLOWED_TRANSITIONS.get(self.status, ()):
            if target == 'shipped':
                authorization = self.fulfillment_authorizations.filter(
                    status=VendorOrderFulfillmentAuthorization.Status.ACTIVE,
                ).first()
                if authorization is None or not self._has_confirmed_logistics_custody(authorization):
                    continue
            label, style, confirm, undo = self.ACTION_UI.get(
                (self.status, target), (dict(self.STATUS_CHOICES)[target], 'btn-secondary', True, False)
            )
            actions.append({'status': target, 'label': label, 'style': style, 'confirm': confirm, 'undo': undo,
                            'icon': self.TARGET_ICONS.get(target, 'bi-arrow-left-circle')})
        order = lambda a: (a['status'] == 'cancelled', a['undo'])
        return sorted(actions, key=order)

    def _has_confirmed_logistics_custody(self, authorization, *, lock=False):
        """Require Logistics custody for the exact immutable authorization generation."""
        from logistics.pickup.models import ShipmentCustody
        from logistics.shipments.models import Shipment

        shipments = Shipment.objects.filter(
            source_authorization_ref=str(authorization.pk),
            source_vendor_order_ref=str(self.pk),
            source_store_ref=str(self.store_id),
            source_generation=authorization.generation,
        ).order_by("pk")
        if lock:
            shipments = shipments.select_for_update()
        for shipment in shipments:
            custody_qs = ShipmentCustody.objects.select_related(
                "pickup_attempt", "courier_receipt", "assignment",
            ).filter(shipment=shipment)
            if lock:
                custody_qs = custody_qs.select_for_update(of=("self",))
            custody = custody_qs.first()
            if custody is None:
                continue
            if (
                custody.assignment.courier_principal_ref != custody.courier_principal_ref
                or custody.pickup_attempt.assignment_id != custody.assignment_id
                or custody.pickup_attempt.courier_principal_ref != custody.courier_principal_ref
                or custody.pickup_attempt.arrived_by_id is None
                or str(custody.pickup_attempt.arrived_by_id) != custody.courier_principal_ref
                or str(custody.courier_receipt.received_by_id) != custody.courier_principal_ref
            ):
                continue
            handovers = StorePackageHandover.objects.filter(
                pk=custody.store_handover_ref,
                store_id=self.store_id,
                fulfillment_authorization=authorization,
                shipment_ref=str(shipment.reference),
                pickup_attempt_ref=str(custody.pickup_attempt.reference),
                courier_principal_ref=custody.courier_principal_ref,
            )
            if lock:
                handovers = handovers.select_for_update()
            if handovers.exists():
                return True
        return False

    @property
    def tracking_code(self):
        # بدون بارگذاری همه‌ی مرسوله‌ها: ترتیب این مرسوله میان مرسوله‌های همین سفارش
        index = self.order.vendor_orders.filter(id__lt=self.id).count() + 1
        return f"{self.order_id}/{index:03d}"

    def change_status(self, new_status, by=None, reason=''):
        """تغییر وضعیت اتمیک؛ وضعیت و پرداخت از رکوردهای قفل‌شده خوانده می‌شوند."""
        with transaction.atomic():
            # ترتیب قفل در کل چرخه سفارش: Order سپس VendorOrder سپس Product.
            locked_order = Order.objects.select_for_update().get(pk=self.order_id)
            current = VendorOrder.objects.select_for_update().get(pk=self.pk)

            if new_status == current.status:
                self.status = current.status
                self.cancel_reason = current.cancel_reason
                return True, ''

            # «shipped» مرز محافظه‌کارانه‌ی تحویل به پیک است. لغو تجاری پس از آن
            # نباید موجودی قابل‌فروش را بدون دریافت/بازرسی مرجوعی افزایش دهد.
            if new_status == 'cancelled' and current.status == 'shipped':
                return False, 'پس از ارسال مرسوله، لغو ممکن نیست؛ بازگشت کالا باید جداگانه دریافت و بررسی شود.'

            if new_status not in self.ALLOWED_TRANSITIONS.get(current.status, set()):
                return False, 'این تغییر وضعیت مجاز نیست.'

            if new_status == 'cancelled':
                # A Store handover on any generation is a physical boundary. Orders
                # must not cancel the commercial VendorOrder after that assertion.
                handover_probe = StorePackageHandover.objects.select_for_update(
                    of=("self",),
                ).filter(fulfillment_authorization__vendor_order=current)
                # exists() rewrites the SELECT list and drops the explicit
                # FOR UPDATE OF target for this joined query on PostgreSQL.
                # first() keeps the probe bounded and preserves the narrow lock.
                if handover_probe.first() is not None:
                    return False, 'پس از ثبت تحویل بسته توسط فروشگاه، لغو مرسوله مجاز نیست؛ بازگشت فیزیکی باید جداگانه رسیدگی شود.'

            if new_status == 'shipped':
                # Orders owns the commercial state; Logistics owns the physical
                # custody proof. Bind the proof to this exact VendorOrder generation.
                active_authorization = VendorOrderFulfillmentAuthorization.objects.select_for_update().filter(
                    vendor_order=current,
                    status=VendorOrderFulfillmentAuthorization.Status.ACTIVE,
                ).first()
                if active_authorization is None:
                    return False, 'برای ارسال این مرسوله، مجوز فعال و مختص همین مرسوله لازم است.'
                if not current._has_confirmed_logistics_custody(active_authorization, lock=True):
                    return False, 'ثبت وضعیت ارسال فقط پس از تحویل بسته توسط فروشگاه، دریافت آن توسط پیک و ثبت مدرک Custody در Logistics برای همین نسل مجوز مجاز است.'

            if new_status == 'cancelled' and locked_order.paid:
                quantities = {}
                for item in current.items.order_by('product_id', 'pk'):
                    quantities[item.product_id] = (
                        quantities.get(item.product_id, 0) + item.quantity
                    )

                # قفل و به‌روزرسانی محصولات با ترتیب ثابت برای کاهش احتمال deadlock.
                product_ids = sorted(quantities)
                list(
                    Product.objects.select_for_update()
                    .filter(pk__in=product_ids)
                    .order_by('pk')
                    .values_list('pk', flat=True)
                )
                for product_id in product_ids:
                    Product.objects.filter(pk=product_id).update(
                        stock=F('stock') + quantities[product_id]
                    )

            old_status = current.status
            current.status = new_status
            fields = ['status']
            if new_status == 'cancelled':
                current.cancel_reason = (reason or '')[:300]
                fields.append('cancel_reason')

            current.save(update_fields=fields)

            # Cancellation invalidates any still-active fulfillment authorization
            # for this exact VendorOrder generation. The authorization is an
            # Orders-owned eligibility fact and must not remain usable after the
            # commercial VendorOrder becomes terminal.
            if new_status == 'cancelled':
                active_authorizations = list(
                    current.fulfillment_authorizations.select_for_update().filter(
                        status=VendorOrderFulfillmentAuthorization.Status.ACTIVE,
                    )
                )
                for authorization in active_authorizations:
                    authorization.revoke(
                        actor=by,
                        reason=reason or 'لغو مرسوله',
                    )

            VendorOrderStatusLog.objects.create(
                vendor_order=current,
                from_status=old_status,
                to_status=new_status,
                changed_by=by if getattr(by, 'pk', None) else None,
            )

            # نمونه‌ای که متد از روی آن فراخوانی شده نیز تازه‌سازی شود.
            self.status = current.status
            self.cancel_reason = current.cancel_reason

        return True, ''

    def __str__(self):
        return f"مرسوله {self.tracking_code} - فروشگاه {self.store.name}"

    def get_items_cost(self):
        return sum(item.get_cost() for item in self.items.all())

    def get_total_cost(self):
        # کالاها + هزینه‌ی ارسال همین فروشگاه
        return self.get_items_cost() + self.delivery_fee


class OrderItem(models.Model):
    """آیتم‌های داخل هر مرسوله فروشگاهی"""
    vendor_order = models.ForeignKey(VendorOrder, related_name='items', on_delete=models.CASCADE, verbose_name='مرسوله فروشگاهی')
    product = models.ForeignKey(Product, related_name='order_items', on_delete=models.CASCADE, verbose_name='محصول')
    price = models.DecimalField(max_digits=10, decimal_places=0, verbose_name='قیمت واحد')
    quantity = models.PositiveIntegerField(default=1, verbose_name='تعداد')

    class Meta:
        verbose_name = 'آیتم سفارش'
        verbose_name_plural = 'آیتم‌های سفارش'

    def __str__(self):
        return str(self.id)

    def get_cost(self):
        return self.price * self.quantity


class ImmutableVendorOrderStatusLogQuerySet(models.QuerySet):
    """Keep VendorOrder status history append-only through the default ORM manager."""

    def update(self, **kwargs):
        raise ValidationError("تاریخچه وضعیت مرسوله از مسیر ویرایش گروهی قابل تغییر نیست.")

    def delete(self):
        raise ValidationError("تاریخچه وضعیت مرسوله از مسیر حذف گروهی قابل حذف نیست.")

    def bulk_create(self, objs, **kwargs):
        raise ValidationError("ثبت گروهی تاریخچه وضعیت مجاز نیست؛ تغییر وضعیت را از مسیر معتبر انجام دهید.")

    def bulk_update(self, objs, fields, batch_size=None):
        raise ValidationError("ویرایش گروهی تاریخچه وضعیت مجاز نیست.")


ImmutableVendorOrderStatusLogManager = models.Manager.from_queryset(
    ImmutableVendorOrderStatusLogQuerySet
)


class VendorOrderStatusLog(models.Model):
    """تاریخچه‌ی تغییر وضعیت هر مرسوله (چه کسی، کی، از چه وضعیتی به چه وضعیتی)."""
    vendor_order = models.ForeignKey(VendorOrder, related_name='status_logs', on_delete=models.CASCADE, verbose_name='مرسوله')
    from_status = models.CharField(max_length=20, verbose_name='از وضعیت')
    to_status = models.CharField(max_length=20, verbose_name='به وضعیت')
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, verbose_name='تغییر داده توسط'
    )
    created = models.DateTimeField(auto_now_add=True, verbose_name='زمان')

    objects = ImmutableVendorOrderStatusLogManager()

    class Meta:
        ordering = ['created', 'id']
        verbose_name = 'تاریخچه‌ی وضعیت مرسوله'
        verbose_name_plural = 'تاریخچه‌ی وضعیت مرسوله‌ها'

    def save(self, *args, **kwargs):
        if self.pk and type(self).objects.filter(pk=self.pk).exists():
            raise ValidationError("تاریخچه وضعیت مرسوله قابل ویرایش نیست.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("تاریخچه وضعیت مرسوله قابل حذف نیست.")

    def __str__(self):
        return f'{self.vendor_order_id}: {self.from_status} → {self.to_status}'

    @property
    def from_display(self):
        return dict(VendorOrder.STATUS_CHOICES).get(self.from_status, self.from_status)

    @property
    def to_display(self):
        return dict(VendorOrder.STATUS_CHOICES).get(self.to_status, self.to_status)



class ImmutableFulfillmentAuthorizationQuerySet(models.QuerySet):
    """Keep authorization history on validated instance/service paths, never bulk ORM writes."""

    def update(self, **kwargs):
        raise ValidationError("مجوز انجام از مسیر ویرایش گروهی قابل تغییر نیست.")

    def delete(self):
        raise ValidationError("سابقه مجوز انجام از مسیر حذف گروهی قابل حذف نیست.")

    def bulk_create(self, objs, **kwargs):
        raise ValidationError("صدور گروهی مجوز انجام مجاز نیست؛ از سرویس صدور مجوز استفاده کنید.")

    def bulk_update(self, objs, fields, batch_size=None):
        raise ValidationError("ویرایش گروهی مجوز انجام مجاز نیست.")


ImmutableFulfillmentAuthorizationManager = models.Manager.from_queryset(
    ImmutableFulfillmentAuthorizationQuerySet
)


class VendorOrderFulfillmentAuthorization(models.Model):
    """Immutable, attributable authorization for one VendorOrder fulfillment generation."""

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "فعال"
        REVOKED = "REVOKED", "لغوشده"

    reference = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    vendor_order = models.ForeignKey(
        VendorOrder,
        on_delete=models.PROTECT,
        related_name="fulfillment_authorizations",
        verbose_name="مرسوله فروشگاهی",
    )
    generation = models.PositiveIntegerField(verbose_name="نسل مجوز انجام")
    idempotency_key = models.CharField(max_length=128, unique=True, verbose_name="کلید یکتای عملیات")
    status = models.CharField(
        max_length=12,
        choices=Status.choices,
        default=Status.ACTIVE,
        verbose_name="وضعیت مجوز",
    )
    snapshot = models.JSONField(verbose_name="تصویر ثابت اطلاعات انجام سفارش")
    snapshot_sha256 = models.CharField(max_length=64, verbose_name="هش تصویر ثابت")
    authorized_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="issued_vendor_order_fulfillment_authorizations",
        verbose_name="صادرکننده مجوز",
    )
    authorized_at = models.DateTimeField(auto_now_add=True, verbose_name="زمان صدور")
    revoked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="revoked_vendor_order_fulfillment_authorizations",
        verbose_name="لغوکننده مجوز",
    )
    revoked_at = models.DateTimeField(null=True, blank=True, verbose_name="زمان لغو")
    revocation_reason = models.CharField(max_length=300, blank=True, default="", verbose_name="علت لغو")

    class Meta:
        verbose_name = "مجوز انجام مرسوله"
        verbose_name_plural = "مجوزهای انجام مرسوله"
        ordering = ["vendor_order_id", "-generation"]
        constraints = [
            models.UniqueConstraint(
                fields=["vendor_order", "generation"],
                name="unique_vendor_order_fulfillment_generation",
            ),
            models.UniqueConstraint(
                fields=["vendor_order"],
                condition=models.Q(status="ACTIVE"),
                name="unique_active_vendor_order_fulfillment_authorization",
            ),
        ]

    objects = ImmutableFulfillmentAuthorizationManager()

    IMMUTABLE_FIELDS = (
        "reference",
        "vendor_order_id",
        "generation",
        "idempotency_key",
        "snapshot",
        "snapshot_sha256",
        "authorized_by_id",
        "authorized_at",
    )

    def save(self, *args, **kwargs):
        if not self.pk and not getattr(self, "_allow_creation", False):
            raise ValidationError(
                "صدور مجوز فقط از مسیر سرویس اتمیک صدور مجوز و ثبت Outbox مجاز است."
            )
        if self.pk:
            original = type(self).objects.filter(pk=self.pk).values(
                *self.IMMUTABLE_FIELDS, "status"
            ).first()
            if original:
                changed = [
                    field for field in self.IMMUTABLE_FIELDS
                    if getattr(self, field) != original[field]
                ]
                if changed:
                    raise ValidationError(
                        "اطلاعات پایه و تصویر ثابت مجوز انجام قابل ویرایش نیست."
                    )
                persists_status = (
                    kwargs.get("update_fields") is None
                    or "status" in kwargs.get("update_fields", ())
                )
                if persists_status and self.status != original["status"]:
                    allowed = (
                        getattr(self, "_allow_status_transition", False)
                        and original["status"] == self.Status.ACTIVE
                        and self.status == self.Status.REVOKED
                    )
                    if not allowed:
                        raise ValidationError(
                            "تغییر وضعیت مجوز فقط از مسیر انتقال اتمیک چرخه عمر مجاز است."
                        )
        super().save(*args, **kwargs)

    def record_lifecycle_event(self, *, event_type, lifecycle_version, occurred_at=None):
        if not transaction.get_connection().in_atomic_block:
            raise ValidationError("ثبت رویداد مجوز باید در همان تراکنش تغییر چرخه عمر انجام شود.")
        expected = {
            "authorization.activated": (self.Status.ACTIVE, 1),
            "authorization.revoked": (self.Status.REVOKED, 2),
        }.get(event_type)
        if expected != (self.status, lifecycle_version):
            raise ValidationError("نوع رویداد با وضعیت و نسخه چرخه عمر مجوز سازگار نیست.")

        occurred_at = occurred_at or (
            self.authorized_at
            if event_type == "authorization.activated"
            else self.revoked_at
        ) or timezone.now()
        # Stable identity makes repeated recording of the same logical transition
        # converge on the original event rather than minting a conflicting ID.
        event_id = uuid.uuid5(
            self.reference,
            f"pinmarket:orders:authorization-lifecycle:{lifecycle_version}",
        )
        payload = {
            "event_id": str(event_id),
            "event_type": event_type,
            "event_schema_version": "1.0",
            "authorization_ref": str(self.reference),
            "vendor_order_ref": str(self.vendor_order_id),
            "generation": self.generation,
            "lifecycle_version": lifecycle_version,
            "occurred_at": occurred_at.isoformat(),
            "source_snapshot_schema": str(self.snapshot.get("schema", "")),
            "source_snapshot_sha256": self.snapshot_sha256,
        }
        canonical = json.dumps(
            payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode("utf-8")
        event, created = VendorOrderFulfillmentOutboxEvent.objects.get_or_create(
            authorization=self,
            lifecycle_version=lifecycle_version,
            defaults={
                "event_id": event_id,
                "authorization_ref": self.reference,
                "vendor_order_ref": str(self.vendor_order_id),
                "generation": self.generation,
                "event_type": event_type,
                "event_schema_version": "1.0",
                "occurred_at": occurred_at,
                "source_snapshot_schema": str(self.snapshot.get("schema", "")),
                "source_snapshot_sha256": self.snapshot_sha256,
                "payload": payload,
                "payload_sha256": hashlib.sha256(canonical).hexdigest(),
            },
        )
        if not created and (
            event.authorization_ref != self.reference
            or event.generation != self.generation
            or event.event_type != event_type
            or event.payload != payload
            or event.payload_sha256 != hashlib.sha256(canonical).hexdigest()
        ):
            raise ValidationError("رویداد Outbox موجود با انتقال مجوز تعارض دارد.")
        return event

    def revoke(self, *, actor=None, reason="", occurred_at=None):
        if not transaction.get_connection().in_atomic_block:
            raise ValidationError("لغو مجوز باید در تراکنش اتمیک انجام شود.")
        if self.status == self.Status.REVOKED:
            return False
        if self.status != self.Status.ACTIVE:
            raise ValidationError("فقط مجوز فعال قابل لغو است.")
        occurred_at = occurred_at or timezone.now()
        self.status = self.Status.REVOKED
        self.revoked_by = actor if getattr(actor, "pk", None) else None
        self.revoked_at = occurred_at
        self.revocation_reason = (reason or "").strip()[:300]
        self._allow_status_transition = True
        try:
            self.save(update_fields=[
                "status", "revoked_by", "revoked_at", "revocation_reason"
            ])
        finally:
            self._allow_status_transition = False
        self.record_lifecycle_event(
            event_type="authorization.revoked",
            lifecycle_version=2,
            occurred_at=occurred_at,
        )
        return True

    def delete(self, *args, **kwargs):
        raise ValidationError("سابقه مجوز انجام قابل حذف نیست.")

    def __str__(self):
        return f"VendorOrder {self.vendor_order_id} / generation {self.generation}"


class ImmutableVendorOrderFulfillmentOutboxQuerySet(models.QuerySet):
    """Outbox delivery state is changed only through the guarded lifecycle service."""

    def update(self, **kwargs):
        raise ValidationError("Outbox delivery state must use the guarded lifecycle service.")

    def bulk_update(self, objs, fields, batch_size=None):
        raise ValidationError("Bulk Outbox state changes are not permitted.")

    def bulk_create(self, objs, **kwargs):
        raise ValidationError("Outbox events must be recorded with their owning authorization transaction.")

    def delete(self):
        raise ValidationError("Outbox history cannot be deleted.")


ImmutableVendorOrderFulfillmentOutboxManager = models.Manager.from_queryset(
    ImmutableVendorOrderFulfillmentOutboxQuerySet
)


class VendorOrderFulfillmentOutboxEvent(models.Model):
    """Durable, PII-minimized Orders lifecycle event awaiting at-least-once delivery."""

    class Status(models.TextChoices):
        PENDING = "PENDING", "در انتظار انتشار"
        LEASED = "LEASED", "در اختیار ناشر"
        PUBLISHED = "PUBLISHED", "منتشرشده"
        RETRY = "RETRY", "تلاش مجدد"
        QUARANTINED = "QUARANTINED", "قرنطینه"

    event_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    authorization = models.ForeignKey(
        VendorOrderFulfillmentAuthorization,
        on_delete=models.PROTECT,
        related_name="outbox_events",
    )
    authorization_ref = models.UUIDField()
    vendor_order_ref = models.CharField(max_length=64)
    generation = models.PositiveIntegerField()
    lifecycle_version = models.PositiveSmallIntegerField()
    event_type = models.CharField(max_length=40)
    event_schema_version = models.CharField(max_length=16, default="1.0")
    occurred_at = models.DateTimeField()
    source_snapshot_schema = models.CharField(max_length=100)
    source_snapshot_sha256 = models.CharField(max_length=64)
    payload = models.JSONField()
    payload_sha256 = models.CharField(max_length=64)
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.PENDING
    )
    attempt_count = models.PositiveIntegerField(default=0)
    available_at = models.DateTimeField(default=timezone.now)
    lease_token = models.UUIDField(null=True, blank=True)
    lease_expires_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    published_at = models.DateTimeField(null=True, blank=True)
    last_error_code = models.CharField(max_length=80, blank=True, default="")

    class Meta:
        ordering = ["created_at", "pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["authorization", "lifecycle_version"],
                name="ord_outbox_auth_version_uniq",
            ),
        ]
        indexes = [
            models.Index(
                fields=["status", "available_at", "created_at"],
                name="ord_outbox_status_due_idx",
            ),
            models.Index(
                fields=["authorization_ref", "generation", "lifecycle_version"],
                name="ord_outbox_auth_gen_idx",
            ),
        ]

    objects = ImmutableVendorOrderFulfillmentOutboxManager()

    IMMUTABLE_FIELDS = (
        "event_id", "authorization_id", "authorization_ref", "vendor_order_ref",
        "generation", "lifecycle_version", "event_type", "event_schema_version",
        "occurred_at", "source_snapshot_schema", "source_snapshot_sha256",
        "payload", "payload_sha256", "created_at",
    )
    DELIVERY_FIELDS = (
        "status", "attempt_count", "available_at", "lease_token",
        "lease_expires_at", "published_at", "last_error_code",
    )
    ALLOWED_STATUS_TRANSITIONS = {
        Status.PENDING: {Status.LEASED, Status.QUARANTINED},
        Status.LEASED: {Status.PUBLISHED, Status.RETRY, Status.QUARANTINED},
        Status.RETRY: {Status.LEASED, Status.QUARANTINED},
        Status.QUARANTINED: set(),
        Status.PUBLISHED: set(),
    }

    def save(self, *args, **kwargs):
        if not self.pk:
            if (
                self.status != self.Status.PENDING
                or self.attempt_count != 0
                or self.lease_token is not None
                or self.lease_expires_at is not None
                or self.published_at is not None
            ):
                raise ValidationError("New Outbox events must begin in clean PENDING state.")
        else:
            original = type(self).objects.filter(pk=self.pk).values(
                *self.IMMUTABLE_FIELDS, *self.DELIVERY_FIELDS
            ).first()
            if original:
                changed = [
                    field for field in self.IMMUTABLE_FIELDS
                    if getattr(self, field) != original[field]
                ]
                if changed:
                    raise ValidationError("محتوای اصلی رویداد Outbox قابل ویرایش نیست.")
                delivery_changed = [
                    field for field in self.DELIVERY_FIELDS
                    if getattr(self, field) != original[field]
                ]
                if delivery_changed and not getattr(self, "_allow_delivery_transition", False):
                    raise ValidationError("Outbox delivery state must use the guarded lifecycle service.")
                if (
                    self.status != original["status"]
                    and self.status not in self.ALLOWED_STATUS_TRANSITIONS.get(original["status"], set())
                ):
                    raise ValidationError("Invalid Outbox delivery-state transition.")

        if self.status == self.Status.LEASED:
            if self.lease_token is None or self.lease_expires_at is None:
                raise ValidationError("LEASED Outbox events require a lease token and expiry.")
        elif self.lease_token is not None or self.lease_expires_at is not None:
            raise ValidationError("Outbox lease fields must be cleared outside LEASED state.")

        if self.status == self.Status.PUBLISHED and self.published_at is None:
            raise ValidationError("PUBLISHED Outbox events require published_at.")
        if self.status in {self.Status.RETRY, self.Status.QUARANTINED} and not self.last_error_code:
            raise ValidationError("RETRY/QUARANTINED Outbox events require a stable error code.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("سابقه Outbox قابل حذف نیست.")
