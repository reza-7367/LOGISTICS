from django.core.exceptions import PermissionDenied, ValidationError
from django.db import router, transaction
from django.db.models import F

from .models import Store, StoreLifecycleEvent


def is_retryable_transaction_error(exc):
    cause = getattr(exc, "__cause__", None)
    sqlstate = (
        getattr(cause, "sqlstate", None)
        or getattr(cause, "pgcode", None)
        or getattr(exc, "sqlstate", None)
    )
    return sqlstate in {"40001", "40P01"}


def _actor_label(actor):
    # accounts.User uses mobile as USERNAME_FIELD; never snapshot username/str(actor).
    label = actor.get_full_name().strip()
    return label[:255] if label else "کاربر"


def change_store_lifecycle(*, actor, store_id, new_status, reason, using=None):
    """The supported application path for an attributable lifecycle transition."""
    alias = using or router.db_for_write(Store)
    with transaction.atomic(using=alias):
        if not getattr(actor, "is_authenticated", False) or not actor.is_active:
            raise PermissionDenied("کاربر معتبر برای تغییر وضعیت فروشگاه لازم است.")
        if not actor.has_perm("stores.manage_store_lifecycle"):
            raise PermissionDenied("مجوز مدیریت چرخهٔ عمر فروشگاه را ندارید.")
        if new_status not in Store.LifecycleStatus.values:
            raise ValidationError({"new_status": "وضعیت چرخهٔ عمر نامعتبر است."})
        reason = (reason or "").strip()
        if not reason:
            raise ValidationError({"reason": "ثبت دلیل تغییر وضعیت الزامی است."})
        if len(reason) > 1000:
            raise ValidationError({"reason": "دلیل تغییر حداکثر ۱۰۰۰ نویسه است."})

        store = Store.objects.using(alias).select_for_update().get(pk=store_id)
        previous = store.lifecycle_status
        if previous == new_status:
            raise ValidationError("فروشگاه از قبل در همین وضعیت قرار دارد.")

        allowed = {
            Store.LifecycleStatus.ACTIVE: {Store.LifecycleStatus.SUSPENDED, Store.LifecycleStatus.RETIRED},
            Store.LifecycleStatus.SUSPENDED: {Store.LifecycleStatus.ACTIVE, Store.LifecycleStatus.RETIRED},
            Store.LifecycleStatus.RETIRED: set(),
        }
        exceptional_reactivation = previous == Store.LifecycleStatus.RETIRED and new_status == Store.LifecycleStatus.ACTIVE
        if exceptional_reactivation:
            if not actor.has_perm("stores.reactivate_retired_store"):
                raise PermissionDenied("بازفعال‌سازی فروشگاه بازنشسته نیازمند مجوز ویژه است.")
        elif new_status not in allowed.get(previous, set()):
            raise ValidationError("انتقال درخواستی در چرخهٔ عمر فروشگاه مجاز نیست.")

        store.lifecycle_status = new_status
        store.save(using=alias, update_fields=["lifecycle_status"])
        event = StoreLifecycleEvent.objects.using(alias).create(
            store=store,
            store_pk_snapshot=str(store.pk),
            store_name_snapshot=store.name,
            store_slug_snapshot=store.slug,
            previous_status=previous,
            new_status=new_status,
            actor=actor,
            actor_pk_snapshot=str(actor.pk),
            actor_label_snapshot=_actor_label(actor),
            reason=reason,
        )
        return store, event


def lock_stores_for_vendor_order_creation(*, store_ids, using=None):
    """Lock all Stores in PK order and bump a row version before VendorOrder writes."""
    alias = using or router.db_for_write(Store)
    with transaction.atomic(using=alias):
        ids = sorted({int(value) for value in store_ids})
        if not ids:
            raise ValidationError("سفارش باید دست‌کم یک فروشگاه داشته باشد.")
        stores = list(Store.objects.using(alias).select_for_update().filter(pk__in=ids).order_by("pk"))
        if len(stores) != len(ids):
            raise ValidationError("یکی از فروشگاه‌های سبد دیگر وجود ندارد.")
        by_id = {store.pk: store for store in stores}
        for store in stores:
            if not store.is_active:
                raise ValidationError(f"فروشگاه «{store.name}» تأیید ادمین ندارد.")
            if store.lifecycle_status != Store.LifecycleStatus.ACTIVE:
                raise ValidationError(f"فروشگاه «{store.name}» فعال نیست و سفارش جدید نمی‌پذیرد.")
            if not store.is_open:
                raise ValidationError(f"فروشگاه «{store.name}» فعلاً سفارش نمی‌پذیرد.")
        # Under REPEATABLE READ a stale locker now receives a serialization failure
        # if another compliant writer changed this Store after its snapshot.
        for store in stores:
            Store.objects.using(alias).filter(pk=store.pk).update(
                vendor_order_write_revision=F("vendor_order_write_revision") + 1
            )
            store.vendor_order_write_revision += 1
        return by_id


def delete_stores(*, store_ids, using=None):
    """All-or-nothing Store deletion, serialized against every compliant order writer."""
    from orders.models import VendorOrder

    alias = using or router.db_for_write(Store)
    with transaction.atomic(using=alias):
        ids = sorted({int(value) for value in store_ids})
        if not ids:
            return []
        locked = list(Store.objects.using(alias).select_for_update().filter(pk__in=ids).order_by("pk"))
        if len(locked) != len(ids):
            raise ValidationError("حداقل یکی از فروشگاه‌های انتخاب‌شده دیگر وجود ندارد.")
        if VendorOrder.objects.using(alias).filter(store_id__in=ids).exists():
            names = "، ".join(store.name for store in locked)
            raise ValidationError(
                f"حذف فیزیکی متوقف شد: حداقل یکی از فروشگاه‌های انتخاب‌شده سفارش فروشگاهی دارد. "
                f"هیچ فروشگاهی حذف نشد. فروشگاه‌ها را تعلیق یا بازنشسته کنید. ({names})"
            )
        Store.objects.using(alias).filter(pk__in=ids).delete()
        return locked
