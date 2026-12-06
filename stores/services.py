from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Max
from decimal import Decimal, InvalidOperation

from accounts.validators import normalize_mobile_e164
from common.geo import in_iran

from .models import (
    Store, StoreCategory, StoreCourierNomination, StoreEditRequest, StoreOrderReadiness,
    StoreMembership, StorePackageHandover, StorePackageNonHandoverAttestation, StoreReturnInspection, StoreReturnReceipt,
    StoreWeeklyHours, Vendor, MAX_STORE_CATEGORIES,
)


User = get_user_model()

MEMBER_ROLES = (
    StoreMembership.Role.MANAGER,
    StoreMembership.Role.STAFF,
)


def _lock_store(store):
    """
    قفل ردیف فروشگاه برای جلوگیری از اجرای هم‌زمان
    عملیات حساس روی یک فروشگاه.
    """
    return Store.objects.select_for_update().get(pk=store.pk)


def _require_owner(*, actor, store):
    """
    اطمینان از اینکه درخواست‌کننده مالک فعال و واقعی فروشگاه است.
    """
    membership = StoreMembership.objects.select_for_update().filter(
        store=store,
        user=actor,
        is_active=True,
        role=StoreMembership.Role.OWNER,
    ).first()

    if not membership or store.vendor.user_id != actor.pk:
        raise PermissionDenied(
            "فقط مالک فعلی فروشگاه اجازه این عملیات را دارد."
        )

    return membership


def _validate_member_role(role):
    if role not in MEMBER_ROLES:
        raise ValidationError(
            "نقش انتخاب‌شده برای عضو معتبر نیست."
        )


@transaction.atomic
def create_store(*, actor, vendor, weekly_hours_data=None, **store_data):
    """
    ایجاد فروشگاه، اتصال صنف‌های معتبر و ایجاد عضویت مالک.
    """
    if vendor.user_id != actor.id:
        raise PermissionDenied(
            "شما اجازه ایجاد فروشگاه برای این فروشنده را ندارید."
        )

    courier_responsibility = store_data.get("courier_responsibility")
    allowed_responsibilities = {
        value for value, _label in Store.COURIER_RESPONSIBILITY_CHOICES
    }
    if courier_responsibility not in allowed_responsibilities:
        raise ValidationError({
            "courier_responsibility": "مسئول تحویل باید صریحاً پیک فروشگاه یا پیک پین‌مارکت انتخاب شود."
        })

    latitude = store_data.get("latitude")
    longitude = store_data.get("longitude")

    if latitude is None or longitude is None:
        raise ValidationError({
            "latitude": "انتخاب موقعیت فروشگاه روی نقشه الزامی است."
        })

    try:
        latitude = Decimal(str(latitude))
        longitude = Decimal(str(longitude))
    except (InvalidOperation, TypeError, ValueError):
        raise ValidationError({
            "latitude": "مختصات واردشده معتبر نیست."
        })

    if not latitude.is_finite() or not longitude.is_finite():
        raise ValidationError({
            "latitude": "مختصات واردشده معتبر نیست."
        })

    if not in_iran(latitude, longitude):
        raise ValidationError({
            "latitude": "موقعیت فروشگاه باید داخل محدوده ایران باشد."
        })

    store_data["latitude"] = latitude
    store_data["longitude"] = longitude

    selected_categories = store_data.pop("categories", None)
    primary_category = store_data.get("primary_category")

    if not selected_categories:
        raise ValidationError({
            "categories": "حداقل یک صنف برای فروشگاه انتخاب کنید."
        })

    category_ids = set()
    try:
        for category in selected_categories:
            category_id = getattr(category, "pk", category)
            if category_id is None:
                raise ValueError
            category_ids.add(int(category_id))
    except (TypeError, ValueError):
        raise ValidationError({
            "categories": "فهرست صنف‌های انتخاب‌شده معتبر نیست."
        })

    if not category_ids:
        raise ValidationError({
            "categories": "حداقل یک صنف برای فروشگاه انتخاب کنید."
        })

    if len(category_ids) > MAX_STORE_CATEGORIES:
        raise ValidationError({
            "categories": f"هر فروشگاه حداکثر می‌تواند {MAX_STORE_CATEGORIES} صنف داشته باشد."
        })

    valid_categories = list(
        StoreCategory.objects.filter(
            pk__in=category_ids,
            is_active=True,
        )
    )

    if len(valid_categories) != len(category_ids):
        raise ValidationError({
            "categories": "یک یا چند صنف انتخاب‌شده نامعتبر یا غیرفعال هستند."
        })

    primary_id = getattr(primary_category, "pk", primary_category)
    try:
        primary_id = int(primary_id)
    except (TypeError, ValueError):
        raise ValidationError({
            "primary_category": "انتخاب صنف اصلی الزامی است."
        })

    if primary_id not in category_ids:
        raise ValidationError({
            "primary_category": "صنف اصلی باید یکی از صنف‌های انتخاب‌شده باشد."
        })

    primary_category = next(
        (category for category in valid_categories if category.pk == primary_id),
        None,
    )
    if primary_category is None:
        raise ValidationError({
            "primary_category": "صنف اصلی نامعتبر یا غیرفعال است."
        })

    store_data["primary_category"] = primary_category

    store = Store.objects.create(
        vendor=vendor,
        **store_data,
    )
    store.categories.set(valid_categories)

    StoreMembership.objects.create(
        store=store,
        user=actor,
        role=StoreMembership.Role.OWNER,
    )

    if weekly_hours_data is None or len(weekly_hours_data) != 7:
        raise ValidationError(
            "تنظیم ساعات کاری هر هفت روز هفته الزامی است."
        )

    days = {item["day_of_week"] for item in weekly_hours_data}
    if days != set(range(7)):
        raise ValidationError(
            "روزهای هفته باید دقیقاً یک‌بار تعریف شده باشند."
        )

    weekly_rows = []
    for item in weekly_hours_data:
        row = StoreWeeklyHours(store=store, **item)
        row.clean()
        weekly_rows.append(row)

    StoreWeeklyHours.objects.bulk_create(weekly_rows)

    return store


@transaction.atomic
def submit_store_edit_request(
    *,
    actor,
    store,
    cleaned_data,
    changed_fields,
):
    """
    ثبت تغییرات نیازمند تأیید ادمین.
    is_open و ساعات هفتگی خارج از این چرخه هستند.
    """
    store = _lock_store(store)

    membership = StoreMembership.objects.filter(
        store=store,
        user=actor,
        is_active=True,
        role__in=(
            StoreMembership.Role.OWNER,
            StoreMembership.Role.MANAGER,
        ),
    ).first()

    if not membership:
        raise PermissionDenied(
            "شما اجازه ویرایش این فروشگاه را ندارید."
        )

    if (
        membership.role == StoreMembership.Role.OWNER
        and store.vendor.user_id != actor.pk
    ):
        raise PermissionDenied("مالکیت فروشگاه معتبر نیست.")

    changed_fields = set(changed_fields)

    allowed_fields = (
        "name",
        "neighborhood",
        "address",
        "latitude",
        "longitude",
        "phone_number",
        "min_order_amount",
        "delivery_mode",
        "delivery_radius_km",
        "delivery_base_fee",
        "delivery_fee_per_km",
        "free_delivery_threshold",
    )

    changes = {}

    for field in allowed_fields:
        if field in changed_fields:
            value = cleaned_data.get(field)
            if isinstance(value, Decimal):
                value = str(value)
            changes[field] = value

    if "categories" in changed_fields:
        changes["categories"] = sorted(
            int(category.pk)
            for category in cleaned_data["categories"]
        )

    if "primary_category" in changed_fields:
        primary_category = cleaned_data.get("primary_category")
        changes["primary_category"] = (
            int(primary_category.pk) if primary_category else None
        )

    pending_logo = None

    if "logo" in changed_fields:
        pending_logo = cleaned_data.get("logo")
        if not pending_logo:
            changes["remove_logo"] = True

    # تغییرات عملیاتی یا فرم بدون تغییر، درخواست تأیید نمی‌سازند.
    if not changes and not pending_logo:
        return None

    # فقط وقتی تغییر نیازمند تأیید وجود دارد، درخواست قبلی بررسی می‌شود.
    if StoreEditRequest.objects.filter(
        store=store,
        status=StoreEditRequest.Status.PENDING,
    ).exists():
        raise ValidationError(
            "برای این فروشگاه یک درخواست ویرایش در انتظار بررسی وجود دارد."
        )

    return StoreEditRequest.objects.create(
        store=store,
        submitted_by=actor,
        changes=changes,
        pending_logo=pending_logo,
    )


@transaction.atomic
def add_store_member(*, actor, store, mobile, role):
    """
    افزودن مدیر یا کارمند جدید.

    فقط کاربران ثبت‌نام‌شده و فعال بدون سابقه عضویت پذیرفته می‌شوند.
    """
    store = _lock_store(store)
    _require_owner(actor=actor, store=store)
    _validate_member_role(role)

    normalized_mobile = normalize_mobile_e164(mobile)

    target_user = User.objects.select_for_update().filter(
        mobile=normalized_mobile,
        is_active=True,
    ).first()

    if target_user is None:
        raise ValidationError(
            "کاربر فعالی با این شماره موبایل در پین‌مارکت ثبت‌نام نکرده است."
        )

    if target_user.pk == actor.pk:
        raise ValidationError(
            "مالک فروشگاه نمی‌تواند خودش را به‌عنوان عضو اضافه کند."
        )

    if target_user.pk == store.vendor.user_id:
        raise ValidationError(
            "مالک فروشگاه نمی‌تواند عضو عادی همان فروشگاه باشد."
        )

    membership = StoreMembership.objects.select_for_update().filter(
        store=store,
        user=target_user,
    ).first()

    if membership:
        if membership.is_active:
            raise ValidationError(
                "این کاربر از قبل عضو فعال فروشگاه است؛ برای تغییر نقش او "
                "از بخش تغییر نقش استفاده کنید."
            )

        raise ValidationError(
            "این کاربر سابقه عضویت غیرفعال دارد؛ برای بازگرداندن دسترسی "
            "از دکمه فعال‌سازی مجدد استفاده کنید."
        )

    return StoreMembership.objects.create(
        store=store,
        user=target_user,
        role=role,
        is_active=True,
    )


@transaction.atomic
def reactivate_store_member(*, actor, store, member_user):
    """
    فعال‌سازی مجدد عضویت قبلی بدون تغییر نقش و بدون ایجاد رکورد جدید.
    فقط مالک فعلی فروشگاه مجاز است.
    """
    store = _lock_store(store)
    _require_owner(actor=actor, store=store)

    target_user = User.objects.select_for_update().filter(
        pk=member_user.pk,
        is_active=True,
    ).first()

    if target_user is None:
        raise ValidationError(
            "حساب کاربری این شخص فعال نیست؛ امکان فعال‌سازی عضویت وجود ندارد."
        )

    if target_user.pk == store.vendor.user_id:
        raise ValidationError(
            "مالک فعلی فروشگاه نیازی به فعال‌سازی عضویت ندارد."
        )

    membership = StoreMembership.objects.select_for_update().filter(
        store=store,
        user=target_user,
    ).first()

    if membership is None:
        raise ValidationError(
            "سابقه عضویتی برای این کاربر در فروشگاه پیدا نشد."
        )

    if membership.is_active:
        raise ValidationError(
            "عضویت این کاربر از قبل فعال است."
        )

    if membership.role == StoreMembership.Role.OWNER:
        raise ValidationError(
            "فعال‌سازی سابقه مالکیت از این مسیر مجاز نیست؛ "
            "برای واگذاری مالکیت از مسیر انتقال مالکیت استفاده کنید."
        )

    membership.is_active = True
    membership.save(update_fields=["is_active"])
    return membership


@transaction.atomic
def update_store_member_role(*, actor, store, member_user, role):
    """
    تغییر نقش مدیر یا کارمند.

    تغییر نقش مالک از این مسیر مجاز نیست.
    """
    store = _lock_store(store)
    _require_owner(actor=actor, store=store)
    _validate_member_role(role)

    if member_user.pk == store.vendor.user_id:
        raise ValidationError(
            "نقش مالک فقط از مسیر انتقال مالکیت قابل تغییر است."
        )

    membership = StoreMembership.objects.select_for_update().filter(
        store=store,
        user=member_user,
        is_active=True,
    ).first()

    if membership is None:
        raise ValidationError(
            "عضویت فعال این کاربر در فروشگاه پیدا نشد."
        )

    if membership.role == StoreMembership.Role.OWNER:
        raise ValidationError(
            "تغییر نقش مالک از این مسیر مجاز نیست."
        )

    membership.role = role
    membership.save(update_fields=["role"])

    return membership


@transaction.atomic
def deactivate_store_member(*, actor, store, member_user):
    """
    غیرفعال‌کردن عضویت مدیر یا کارمند بدون حذف سابقه.
    """
    store = _lock_store(store)
    _require_owner(actor=actor, store=store)

    if member_user.pk == store.vendor.user_id:
        raise ValidationError(
            "غیرفعال‌کردن مالک از این مسیر مجاز نیست."
        )

    membership = StoreMembership.objects.select_for_update().filter(
        store=store,
        user=member_user,
        is_active=True,
    ).first()

    if membership is None:
        raise ValidationError(
            "عضویت فعال این کاربر در فروشگاه پیدا نشد."
        )

    if membership.role == StoreMembership.Role.OWNER:
        raise ValidationError(
            "مالک را نمی‌توان از مسیر مدیریت اعضا غیرفعال کرد."
        )

    membership.is_active = False
    membership.save(update_fields=["is_active"])

    return membership


@transaction.atomic
def transfer_store_ownership(*, actor, store, new_owner):
    """
    انتقال مالکیت یک فروشگاه به یک کاربر ثبت‌نام‌شده و فعال.

    فروشگاه‌های دیگر مالک قبلی تحت تأثیر قرار نمی‌گیرند.
    عضویت مالک قبلی برای حفظ سابقه باقی می‌ماند.
    """
    store = _lock_store(store)
    old_membership = _require_owner(actor=actor, store=store)

    if new_owner.pk == actor.pk:
        raise ValidationError(
            "مالک فعلی و مالک جدید نمی‌توانند یک نفر باشند."
        )

    # شیء کاربر ورودی ممکن است قدیمی باشد؛ وضعیت حساب را
    # داخل همین تراکنش و با قفل دیتابیس دوباره بررسی می‌کنیم.
    try:
        new_owner = User.objects.select_for_update(no_key=True).get(
            pk=new_owner.pk,
            is_active=True,
        )
    except User.DoesNotExist:
        raise ValidationError(
            "حساب کاربر مقصد وجود ندارد یا غیرفعال است."
        )

    active_owners = list(
        StoreMembership.objects.select_for_update().filter(
            store=store,
            role=StoreMembership.Role.OWNER,
            is_active=True,
        )
    )

    if (
        len(active_owners) != 1
        or active_owners[0].user_id != store.vendor.user_id
        or old_membership.user_id != store.vendor.user_id
    ):
        raise ValidationError(
            "وضعیت مالکیت فروشگاه ناسازگار است؛ انتقال متوقف شد."
        )

    target_membership = StoreMembership.objects.select_for_update().filter(
        store=store,
        user=new_owner,
    ).first()

    if (
        target_membership
        and target_membership.is_active
        and target_membership.role == StoreMembership.Role.OWNER
    ):
        raise ValidationError(
            "کاربر مقصد از قبل مالک فعال این فروشگاه است."
        )

    vendor_name = new_owner.get_full_name() or new_owner.mobile

    new_vendor, _ = Vendor.objects.get_or_create(
        user=new_owner,
        defaults={"name": vendor_name},
    )

    # ابتدا مالک قبلی غیرفعال می‌شود.
    old_membership.is_active = False
    old_membership.save(update_fields=["is_active"])

    # عضویت قبلی مالک جدید را فعال و ارتقا می‌دهیم،
    # یا در صورت نبود عضویت، یک عضویت جدید ایجاد می‌کنیم.
    if target_membership:
        target_membership.role = StoreMembership.Role.OWNER
        target_membership.is_active = True
        target_membership.save(
            update_fields=["role", "is_active"]
        )
    else:
        StoreMembership.objects.create(
            store=store,
            user=new_owner,
            role=StoreMembership.Role.OWNER,
            is_active=True,
        )

    store.vendor = new_vendor
    store.save(update_fields=["vendor"])

    return store



@transaction.atomic
def nominate_store_courier(
    *, actor, store, courier_principal_ref, expected_current_version
):
    """
    Create or replace the Store's nominated Courier principal reference.

    The reference is opaque: this service does not assert Identity verification,
    Logistics admission, activation, vehicle qualification or Mission eligibility.
    expected_current_version=0 means no active nomination is expected.
    """
    from django.core.exceptions import ValidationError
    from django.db.models import Max

    from .models import StoreCourierNomination

    locked_store = _lock_store(store)
    _require_owner(actor=actor, store=locked_store)

    principal_ref = (courier_principal_ref or "").strip()
    if not principal_ref or len(principal_ref) > 128:
        raise ValidationError({
            "courier_principal_ref": "شناسه مرجع پیک معتبر و الزامی است."
        })

    active = StoreCourierNomination.objects.select_for_update().filter(
        store=locked_store,
        status=StoreCourierNomination.Status.ACTIVE,
    ).first()
    actual_version = active.version if active else 0
    if expected_current_version != actual_version:
        raise ValidationError(
            "نسخه معرفی پیک تغییر کرده است؛ اطلاعات را تازه‌سازی و دوباره تلاش کنید."
        )

    if active and active.courier_principal_ref == principal_ref:
        return active

    next_version = (
        StoreCourierNomination.objects.filter(store=locked_store)
        .aggregate(value=Max("version"))["value"] or 0
    ) + 1
    # Release the conditional one-active-row constraint before inserting the successor.
    # The enclosing transaction keeps the intermediate state invisible to other transactions.
    if active:
        active.status = StoreCourierNomination.Status.REPLACED
        active.save(update_fields=["status"])

    replacement = StoreCourierNomination.objects.create(
        store=locked_store,
        courier_principal_ref=principal_ref,
        version=next_version,
        status=StoreCourierNomination.Status.ACTIVE,
        nominated_by=actor,
    )
    if active:
        active.superseded_by = replacement
        active.save(update_fields=["superseded_by"])
    return replacement


@transaction.atomic
def revoke_store_courier(*, actor, store, expected_version):
    """Revoke the exact active nomination version; stale commands are rejected."""
    from django.core.exceptions import ValidationError
    from django.utils import timezone

    from .models import StoreCourierNomination

    locked_store = _lock_store(store)
    _require_owner(actor=actor, store=locked_store)

    nomination = StoreCourierNomination.objects.select_for_update().filter(
        store=locked_store,
        version=expected_version,
    ).first()
    if nomination and nomination.status == StoreCourierNomination.Status.REVOKED:
        return nomination

    active = StoreCourierNomination.objects.select_for_update().filter(
        store=locked_store,
        status=StoreCourierNomination.Status.ACTIVE,
    ).first()
    if not active or active.version != expected_version:
        raise ValidationError(
            "نسخه فعال معرفی پیک تغییر کرده است؛ لغو این درخواست مجاز نیست."
        )

    active.status = StoreCourierNomination.Status.REVOKED
    active.revoked_by = actor
    active.revoked_at = timezone.now()
    active.save(update_fields=["status", "revoked_by", "revoked_at"])
    return active



@transaction.atomic
def record_store_order_readiness(
    *, actor, store, fulfillment_authorization, status, idempotency_key,
):
    """Append an order-specific readiness assertion for one exact authorization generation."""
    from django.core.exceptions import ValidationError
    from orders.models import Order, VendorOrder, VendorOrderFulfillmentAuthorization
    from .permissions import ALL_ROLES, get_store_membership_or_404

    authorization_pk = getattr(fulfillment_authorization, "pk", None)
    if authorization_pk is None:
        raise ValidationError("نسل مجوز انجام برای ثبت آمادگی الزامی است.")
    authorization_hint = VendorOrderFulfillmentAuthorization.objects.select_related(
        "vendor_order"
    ).filter(pk=authorization_pk).first()
    if authorization_hint is None:
        raise ValidationError("نسل مجوز انجام پیدا نشد.")

    # Keep the same lock order as fulfillment authorization and handover operations.
    locked_order = Order.objects.select_for_update().get(
        pk=authorization_hint.vendor_order.order_id
    )
    locked_vendor_order = VendorOrder.objects.select_for_update().get(
        pk=authorization_hint.vendor_order_id
    )
    locked_store = _lock_store(store)
    authorization = VendorOrderFulfillmentAuthorization.objects.select_for_update().get(
        pk=authorization_pk
    )
    get_store_membership_or_404(actor, locked_store, roles=ALL_ROLES)

    normalized_status = (status or "").strip().upper()
    if normalized_status not in StoreOrderReadiness.Status.values:
        raise ValidationError({"status": "وضعیت آمادگی باید READY یا NOT_READY باشد."})
    key = (idempotency_key or "").strip()
    if not key or len(key) > 128:
        raise ValidationError({"idempotency_key": "کلید عملیات الزامی و حداکثر ۱۲۸ نویسه است."})

    replay = StoreOrderReadiness.objects.select_for_update().filter(
        store=locked_store, idempotency_key=key
    ).first()
    if replay:
        if (
            replay.fulfillment_authorization_id == authorization.pk
            and replay.status == normalized_status
            and replay.recorded_by_id == actor.pk
        ):
            return replay
        raise ValidationError("کلید عملیات قبلاً برای ثبت آمادگی دیگری استفاده شده است.")

    if authorization.status != VendorOrderFulfillmentAuthorization.Status.ACTIVE:
        raise ValidationError("نسل مجوز لغوشده است؛ ثبت آمادگی برای آن مجاز نیست.")
    if authorization.vendor_order_id != locked_vendor_order.pk:
        raise ValidationError("مجوز انجام به مرسوله دیگری تعلق دارد.")
    if locked_vendor_order.store_id != locked_store.pk:
        raise ValidationError("مرسوله به این فروشگاه تعلق ندارد.")
    if not locked_order.paid:
        raise ValidationError("سفارش پرداخت‌شده نیست؛ ثبت آمادگی مجاز نیست.")
    if not locked_store.is_active:
        raise ValidationError("فروشگاه غیرفعال است؛ ثبت آمادگی مجاز نیست.")
    if locked_vendor_order.status != "processing":
        raise ValidationError("ثبت آمادگی فقط برای مرسوله در حال آماده‌سازی مجاز است.")

    latest_revision = StoreOrderReadiness.objects.filter(
        fulfillment_authorization=authorization
    ).aggregate(value=Max("revision"))["value"] or 0
    return StoreOrderReadiness.objects.create(
        store=locked_store,
        fulfillment_authorization=authorization,
        revision=latest_revision + 1,
        status=normalized_status,
        idempotency_key=key,
        recorded_by=actor,
    )


@transaction.atomic
def record_store_return_receipt(
    *, actor, store, vendor_order, fulfillment_authorization,
    shipment_ref, return_attempt_ref, idempotency_key,
):
    """Record Store receipt of a physical return only; never mutate stock."""
    from .permissions import ALL_ROLES, get_store_membership_or_404
    from orders.models import Order, VendorOrderFulfillmentAuthorization

    locked_order = Order.objects.select_for_update().get(pk=vendor_order.order_id)
    locked_vendor_order = vendor_order.__class__.objects.select_for_update().get(pk=vendor_order.pk)
    locked_store = _lock_store(store)
    authorization = VendorOrderFulfillmentAuthorization.objects.select_for_update().filter(
        pk=getattr(fulfillment_authorization, "pk", None)
    ).first()
    if authorization is None:
        raise ValidationError("نسل مجوز انجام برای دریافت مرجوعی معتبر نیست.")
    get_store_membership_or_404(actor, locked_store, roles=ALL_ROLES)

    values = {
        "shipment_ref": (shipment_ref or "").strip(),
        "return_attempt_ref": (return_attempt_ref or "").strip(),
        "idempotency_key": (idempotency_key or "").strip(),
    }
    errors = {
        key: "این شناسه الزامی است و باید حداکثر ۱۲۸ نویسه باشد."
        for key, value in values.items()
        if not value or len(value) > 128
    }
    if errors:
        raise ValidationError(errors)

    existing = StoreReturnReceipt.objects.select_for_update().filter(
        store=locked_store, idempotency_key=values["idempotency_key"]
    ).first()
    if existing:
        if (
            existing.vendor_order_id == locked_vendor_order.pk
            and existing.fulfillment_authorization_id == authorization.pk
            and existing.shipment_ref == values["shipment_ref"]
            and existing.return_attempt_ref == values["return_attempt_ref"]
            and existing.received_by_id == actor.pk
        ):
            return existing
        raise ValidationError("کلید تکرارناپذیری قبلاً برای درخواست دیگری استفاده شده است.")

    if StoreReturnReceipt.objects.select_for_update().filter(
        store=locked_store,
        shipment_ref=values["shipment_ref"],
        return_attempt_ref=values["return_attempt_ref"],
    ).exists():
        raise ValidationError("برای این تلاش بازگشت قبلاً رسید دریافت ثبت شده است.")
    if authorization.vendor_order_id != locked_vendor_order.pk:
        raise ValidationError("نسل مجوز به مرسوله دیگری تعلق دارد.")
    if locked_vendor_order.store_id != locked_store.pk:
        raise ValidationError("مرسوله به این فروشگاه تعلق ندارد.")
    if authorization.status != VendorOrderFulfillmentAuthorization.Status.ACTIVE:
        raise ValidationError("نسل مجوز برای ثبت رسید مرجوعی فعال نیست.")
    if locked_vendor_order.status not in {"shipped", "completed"}:
        raise ValidationError("رسید مرجوعی فقط پس از ارسال مرسوله قابل ثبت است.")

    return StoreReturnReceipt.objects.create(
        store=locked_store,
        vendor_order=locked_vendor_order,
        fulfillment_authorization=authorization,
        received_by=actor,
        **values,
    )


@transaction.atomic
def record_store_return_inspection(*, actor, receipt, result, idempotency_key):
    """Record Store inspection separately from physical return receipt; never mutate stock."""
    from .permissions import ALL_ROLES, get_store_membership_or_404

    locked_receipt = StoreReturnReceipt.objects.select_for_update().select_related(
        "store", "vendor_order", "fulfillment_authorization"
    ).get(pk=receipt.pk)
    get_store_membership_or_404(actor, locked_receipt.store, roles=ALL_ROLES)

    normalized = (result or "").strip().upper()
    if normalized not in StoreReturnInspection.Result.values:
        raise ValidationError("نتیجه بازرسی مرجوعی نامعتبر است.")
    key = (idempotency_key or "").strip()
    if not key or len(key) > 128:
        raise ValidationError({"idempotency_key": "کلید یکتای عملیات الزامی و نامعتبر است."})

    existing = StoreReturnInspection.objects.select_for_update().filter(
        idempotency_key=key
    ).first()
    if existing:
        if existing.receipt_id == locked_receipt.pk and existing.inspected_by_id == actor.pk and existing.result == normalized:
            return existing
        raise ValidationError("کلید تکرارناپذیری قبلاً برای بازرسی دیگری استفاده شده است.")

    if StoreReturnInspection.objects.select_for_update().filter(receipt=locked_receipt).exists():
        raise ValidationError("برای این رسید قبلاً نتیجه بازرسی ثبت شده است.")

    return StoreReturnInspection.objects.create(
        receipt=locked_receipt,
        result=normalized,
        inspected_by=actor,
        idempotency_key=key,
    )


@transaction.atomic
def record_store_package_handover(
    *, actor, store, fulfillment_authorization, shipment_ref, pickup_attempt_ref,
    courier_principal_ref, idempotency_key,
):
    """Record the Store assertion only; arrival and courier receipt remain Logistics-owned."""
    from django.core.exceptions import ValidationError
    from orders.models import (
        Order, VendorOrder, VendorOrderFulfillmentAuthorization,
    )
    from .permissions import ALL_ROLES, get_store_membership_or_404

    authorization_pk = getattr(fulfillment_authorization, "pk", None)
    if authorization_pk is None:
        raise ValidationError("مجوز انجام معتبر برای ثبت تحویل الزامی است.")

    authorization_hint = VendorOrderFulfillmentAuthorization.objects.select_related(
        "vendor_order"
    ).filter(pk=authorization_pk).first()
    if authorization_hint is None:
        raise ValidationError("مجوز انجام معتبر پیدا نشد.")

    # Lock order -> VendorOrder -> Store -> authorization, matching Orders services.
    locked_order = Order.objects.select_for_update().get(
        pk=authorization_hint.vendor_order.order_id
    )
    locked_vendor_order = VendorOrder.objects.select_for_update().get(
        pk=authorization_hint.vendor_order_id
    )
    locked_store = _lock_store(store)
    authorization = VendorOrderFulfillmentAuthorization.objects.select_for_update().get(
        pk=authorization_pk
    )
    get_store_membership_or_404(actor, locked_store, roles=ALL_ROLES)

    values = {
        "shipment_ref": (shipment_ref or "").strip(),
        "pickup_attempt_ref": (pickup_attempt_ref or "").strip(),
        "courier_principal_ref": (courier_principal_ref or "").strip(),
        "idempotency_key": (idempotency_key or "").strip(),
    }
    errors = {
        key: "این شناسه الزامی است و باید حداکثر ۱۲۸ نویسه باشد."
        for key, value in values.items()
        if not value or len(value) > 128
    }
    if errors:
        raise ValidationError(errors)

    existing_key = StorePackageHandover.objects.select_for_update().filter(
        store=locked_store, idempotency_key=values["idempotency_key"]
    ).first()
    if existing_key:
        same_request = (
            existing_key.fulfillment_authorization_id == authorization.pk
            and existing_key.shipment_ref == values["shipment_ref"]
            and existing_key.pickup_attempt_ref == values["pickup_attempt_ref"]
            and existing_key.courier_principal_ref == values["courier_principal_ref"]
            and existing_key.handed_over_by_id == actor.pk
        )
        if same_request:
            return existing_key
        raise ValidationError("کلید تکرارناپذیری قبلاً برای درخواست دیگری استفاده شده است.")

    existing_attempt = StorePackageHandover.objects.select_for_update().filter(
        store=locked_store,
        shipment_ref=values["shipment_ref"],
        pickup_attempt_ref=values["pickup_attempt_ref"],
    ).first()
    if existing_attempt:
        raise ValidationError("برای این تلاش دریافت قبلاً تأیید تحویل ثبت شده است.")

    if authorization.status != VendorOrderFulfillmentAuthorization.Status.ACTIVE:
        raise ValidationError("نسل مجوز انجام لغو شده و برای تحویل قابل استفاده نیست.")
    if not locked_order.paid:
        raise ValidationError("سفارش دیگر پرداخت‌شده نیست؛ ثبت تحویل مجاز نیست.")
    if not locked_store.is_active:
        raise ValidationError("فروشگاه غیرفعال است؛ ثبت تحویل مجاز نیست.")
    if authorization.vendor_order_id != locked_vendor_order.pk:
        raise ValidationError("مجوز انجام به مرسوله دیگری تعلق دارد.")
    if locked_vendor_order.store_id != locked_store.pk:
        raise ValidationError("مجوز انجام به این فروشگاه تعلق ندارد.")
    if locked_vendor_order.status != "processing":
        raise ValidationError("تحویل فقط برای مرسوله در حال آماده‌سازی قابل ثبت است.")

    latest_readiness = StoreOrderReadiness.objects.select_for_update().filter(
        store=locked_store,
        fulfillment_authorization=authorization,
    ).order_by("-revision").first()
    if latest_readiness is None or latest_readiness.status != StoreOrderReadiness.Status.READY:
        raise ValidationError("تحویل بسته فقط پس از ثبت آخرین وضعیت READY برای همین نسل مجوز مجاز است.")

    snapshot_store = (authorization.snapshot or {}).get("store", {})
    pinned_responsibility = snapshot_store.get("courier_responsibility")
    if (
        pinned_responsibility != locked_store.courier_responsibility
        or pinned_responsibility not in {
            Store.COURIER_RESPONSIBILITY_STORE,
            Store.COURIER_RESPONSIBILITY_PINMARKET,
        }
    ):
        raise ValidationError("مسئولیت تحویل پس از صدور مجوز تغییر کرده است؛ نسل جدید لازم است.")

    if pinned_responsibility == Store.COURIER_RESPONSIBILITY_STORE:
        pinned_nomination = snapshot_store.get("courier_nomination") or {}
        current_nomination = StoreCourierNomination.objects.select_for_update().filter(
            store=locked_store, status=StoreCourierNomination.Status.ACTIVE
        ).first()
        if (
            current_nomination is None
            or not pinned_nomination
            or current_nomination.version != pinned_nomination.get("version")
            or current_nomination.courier_principal_ref != pinned_nomination.get("courier_principal_ref")
            or current_nomination.courier_principal_ref != values["courier_principal_ref"]
        ):
            raise ValidationError("پیک تحویل‌گیرنده با معرفی فعال و نسخه مجوز انجام مطابقت ندارد.")

    return StorePackageHandover.objects.create(
        store=locked_store,
        fulfillment_authorization=authorization,
        handed_over_by=actor,
        **values
    )


@transaction.atomic
def record_store_package_nonhandover_attestation(
    *, actor, store, fulfillment_authorization, shipment_ref,
    pickup_attempt_ref, courier_principal_ref, idempotency_key, reason,
):
    """Record an immutable Store-side non-handover assertion for an exact attempt."""
    from orders.models import Order, VendorOrder, VendorOrderFulfillmentAuthorization
    from .permissions import ALL_ROLES, get_store_membership_or_404

    authorization_pk = getattr(fulfillment_authorization, "pk", None)
    if authorization_pk is None:
        raise ValidationError("The exact fulfillment authorization is required.")
    hint = VendorOrderFulfillmentAuthorization.objects.select_related("vendor_order").filter(pk=authorization_pk).first()
    if hint is None:
        raise ValidationError("Unknown fulfillment authorization.")
    Order.objects.select_for_update().get(pk=hint.vendor_order.order_id)
    vendor_order = VendorOrder.objects.select_for_update().get(pk=hint.vendor_order_id)
    locked_store = _lock_store(store)
    authorization = VendorOrderFulfillmentAuthorization.objects.select_for_update().get(pk=authorization_pk)
    get_store_membership_or_404(actor, locked_store, roles=ALL_ROLES)

    values = {
        "shipment_ref": (shipment_ref or "").strip(),
        "pickup_attempt_ref": (pickup_attempt_ref or "").strip(),
        "courier_principal_ref": (courier_principal_ref or "").strip(),
        "idempotency_key": (idempotency_key or "").strip(),
        "reason": (reason or "").strip(),
    }
    errors = {
        key: "This value is required and must be at most 128 characters."
        for key in ("shipment_ref", "pickup_attempt_ref", "courier_principal_ref", "idempotency_key")
        if not values[key] or len(values[key]) > 128
    }
    if not values["reason"] or len(values["reason"]) > 1000:
        errors["reason"] = "A reason of 1 to 1000 characters is required."
    if errors:
        raise ValidationError(errors)
    if vendor_order.store_id != locked_store.pk or authorization.vendor_order_id != vendor_order.pk:
        raise ValidationError("Authorization, VendorOrder and Store do not match.")

    replay = StorePackageNonHandoverAttestation.objects.select_for_update().filter(
        store=locked_store, idempotency_key=values["idempotency_key"]
    ).first()
    if replay:
        same = (
            replay.fulfillment_authorization_id == authorization.pk
            and replay.shipment_ref == values["shipment_ref"]
            and replay.pickup_attempt_ref == values["pickup_attempt_ref"]
            and replay.courier_principal_ref == values["courier_principal_ref"]
            and replay.attested_by_id == actor.pk and replay.reason == values["reason"]
        )
        if same:
            return replay, False
        raise ValidationError("Idempotency key was reused with conflicting Store evidence.")
    existing = StorePackageNonHandoverAttestation.objects.select_for_update().filter(
        store=locked_store, shipment_ref=values["shipment_ref"],
        pickup_attempt_ref=values["pickup_attempt_ref"],
    ).first()
    if existing:
        raise ValidationError("A Store non-handover attestation already exists for this exact attempt.")
    evidence = StorePackageNonHandoverAttestation.objects.create(
        store=locked_store, fulfillment_authorization=authorization,
        attested_by=actor, **values,
    )
    return evidence, True
