# LOG-915: Store lifecycle, durable event evidence and PostgreSQL mutation guard.
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


GUARD_SQL = r"""
CREATE OR REPLACE FUNCTION public.stores_storelifecycleevent_immutable_guard()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    IF NEW.store_id IS DISTINCT FROM OLD.store_id
       AND NOT (OLD.store_id IS NOT NULL AND NEW.store_id IS NULL) THEN
        RAISE EXCEPTION 'StoreLifecycleEvent store reference may only be nulled'
            USING ERRCODE = '23000';
    END IF;
    IF NEW.actor_id IS DISTINCT FROM OLD.actor_id
       AND NOT (OLD.actor_id IS NOT NULL AND NEW.actor_id IS NULL) THEN
        RAISE EXCEPTION 'StoreLifecycleEvent actor reference may only be nulled'
            USING ERRCODE = '23000';
    END IF;
    IF (to_jsonb(NEW) - ARRAY['store_id', 'actor_id'])
       IS DISTINCT FROM
       (to_jsonb(OLD) - ARRAY['store_id', 'actor_id']) THEN
        RAISE EXCEPTION 'StoreLifecycleEvent facts and snapshots are immutable'
            USING ERRCODE = '23000';
    END IF;
    RETURN NEW;
END;
$$;

REVOKE ALL ON FUNCTION public.stores_storelifecycleevent_immutable_guard() FROM PUBLIC;

CREATE TRIGGER stores_storelifecycleevent_immutable
BEFORE UPDATE ON public.stores_storelifecycleevent
FOR EACH ROW
EXECUTE FUNCTION public.stores_storelifecycleevent_immutable_guard();
"""

REVERSE_GUARD_SQL = r"""
DROP TRIGGER IF EXISTS stores_storelifecycleevent_immutable
ON public.stores_storelifecycleevent;
DROP FUNCTION IF EXISTS public.stores_storelifecycleevent_immutable_guard();
"""


class Migration(migrations.Migration):
    dependencies = [
        ("stores", "0024_store_nonhandover_attestation"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="store",
            name="lifecycle_status",
            field=models.CharField(
                choices=[("ACTIVE", "فعال"), ("SUSPENDED", "تعلیق‌شده"), ("RETIRED", "بازنشسته")],
                default="ACTIVE", max_length=12, verbose_name="وضعیت چرخهٔ عمر",
            ),
        ),
        migrations.AddField(
            model_name="store",
            name="vendor_order_write_revision",
            field=models.PositiveBigIntegerField(
                default=0, editable=False, verbose_name="نسخهٔ ثبت سفارش فروشگاهی",
            ),
        ),
        migrations.AlterModelOptions(
            name="store",
            options={
                "verbose_name": "فروشگاه",
                "verbose_name_plural": "فروشگاه‌ها",
                "permissions": [
                    ("manage_store_lifecycle", "Can manage Store lifecycle transitions"),
                    ("reactivate_retired_store", "Can exceptionally reactivate retired Stores"),
                ],
            },
        ),
        migrations.AddConstraint(
            model_name="store",
            constraint=models.CheckConstraint(
                condition=models.Q(lifecycle_status__in=["ACTIVE", "SUSPENDED", "RETIRED"]),
                name="store_lifecycle_status_valid",
            ),
        ),
        migrations.CreateModel(
            name="StoreLifecycleEvent",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("store_pk_snapshot", models.CharField(max_length=64, verbose_name="شناسهٔ تاریخی فروشگاه")),
                ("store_name_snapshot", models.CharField(max_length=200, verbose_name="نام تاریخی فروشگاه")),
                ("store_slug_snapshot", models.CharField(max_length=255, verbose_name="شناسهٔ تاریخی فروشگاه")),
                ("previous_status", models.CharField(choices=[("ACTIVE", "فعال"), ("SUSPENDED", "تعلیق‌شده"), ("RETIRED", "بازنشسته")], max_length=12, verbose_name="وضعیت قبلی")),
                ("new_status", models.CharField(choices=[("ACTIVE", "فعال"), ("SUSPENDED", "تعلیق‌شده"), ("RETIRED", "بازنشسته")], max_length=12, verbose_name="وضعیت جدید")),
                ("actor_pk_snapshot", models.CharField(max_length=64, verbose_name="شناسهٔ تاریخی عامل")),
                ("actor_label_snapshot", models.CharField(max_length=255, verbose_name="نام نمایشی هنگام ثبت")),
                ("reason", models.CharField(max_length=1000, verbose_name="دلیل تغییر")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="زمان ثبت")),
                ("actor", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="authored_store_lifecycle_events", to=settings.AUTH_USER_MODEL, verbose_name="عامل تغییر")),
                ("store", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="lifecycle_events", to="stores.store", verbose_name="فروشگاه")),
            ],
            options={
                "verbose_name": "رویداد چرخهٔ عمر فروشگاه",
                "verbose_name_plural": "رویدادهای چرخهٔ عمر فروشگاه",
                "ordering": ["id"],
                "default_manager_name": "objects",
                "base_manager_name": "collector_objects",
            },
            managers=[
                ("objects", models.Manager()),
                ("collector_objects", models.Manager()),
            ],
        ),
        migrations.AddIndex(
            model_name="storelifecycleevent",
            index=models.Index(fields=["store_pk_snapshot", "id"], name="store_lifecycle_hist_idx"),
        ),
        migrations.AddConstraint(
            model_name="storelifecycleevent",
            constraint=models.CheckConstraint(
                condition=models.Q(previous_status__in=["ACTIVE", "SUSPENDED", "RETIRED"]),
                name="store_lifecycle_event_previous_valid",
            ),
        ),
        migrations.AddConstraint(
            model_name="storelifecycleevent",
            constraint=models.CheckConstraint(
                condition=models.Q(new_status__in=["ACTIVE", "SUSPENDED", "RETIRED"]),
                name="store_lifecycle_event_new_valid",
            ),
        ),
        migrations.AddConstraint(
            model_name="storelifecycleevent",
            constraint=models.CheckConstraint(
                condition=~models.Q(reason=""),
                name="store_lifecycle_event_reason_nonempty",
            ),
        ),
        migrations.RunSQL(GUARD_SQL, REVERSE_GUARD_SQL),
    ]
