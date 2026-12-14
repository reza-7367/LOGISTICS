import json
import os
import threading
import time
from pathlib import Path

from django.conf import settings
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.admin.utils import NestedObjects
from django.db import close_old_connections, connection
from django.test import Client, TransactionTestCase
from django.urls import reverse
from django.test.client import RequestFactory

from accounts.admin import UserAdmin as RegisteredUserAdmin
from stores.models import Store, StoreMembership, Vendor
from stores.services import transfer_store_ownership


User = get_user_model()


class UserAdminDeleteOwnershipTransferRaceTests(TransactionTestCase):
    """Real registered UserAdmin Collector deletion versus ownership transfer."""

    reset_sequences = True
    timeout_seconds = 35
    advisory_key_1 = 921921
    advisory_key_2 = 921001
    trigger_name = "log921_pause_target_vendor_delete"
    function_name = "log921_pause_target_vendor_delete_fn"

    def setUp(self):
        self.admin_user = User.objects.create_superuser(
            mobile="+989124440901",
            password="pass12345!",
        )
        self.owner = User.objects.create_user(
            mobile="+989124440902",
            password="pass12345!",
        )
        self.target = User.objects.create_user(
            mobile="+989124440903",
            password="pass12345!",
        )
        self.old_vendor = Vendor.objects.create(
            user=self.owner,
            name="LOG-921 source vendor",
        )
        self.target_vendor = Vendor.objects.create(
            user=self.target,
            name="LOG-921 target vendor",
        )
        self.store = Store.objects.create(
            vendor=self.old_vendor,
            name="LOG-921 transfer store",
            slug="log-921-transfer-store",
            neighborhood="test",
            address="test",
            phone_number="021",
            is_active=True,
        )
        self.owner_membership = StoreMembership.objects.create(
            store=self.store,
            user=self.owner,
            role=StoreMembership.Role.OWNER,
            is_active=True,
        )

        self.admin_client = Client()
        self.admin_client.force_login(self.admin_user)
        self.admin_session_key = self.admin_client.session.session_key
        self.assertTrue(self.admin_session_key)

        self.user_admin = admin.site._registry[User]
        self.assertIsInstance(self.user_admin, RegisteredUserAdmin)
        self.delete_url = reverse("admin:accounts_user_delete", args=[self.target.pk])

    def _write_record(self, payload):
        directory = os.environ.get("LOG_921_RECORDS_DIR")
        if not directory:
            return
        path = Path(directory)
        path.mkdir(parents=True, exist_ok=True)
        label = payload["test_label"].rsplit(".", 1)[-1]
        (path / f"{label}.json").write_text(
            json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2),
            encoding="utf-8",
        )

    def _preview_user_delete(self):
        request = RequestFactory().get(self.delete_url)
        request.user = self.admin_user
        deletable_objects, model_count, perms_needed, protected = (
            self.user_admin.get_deleted_objects([self.target], request)
        )
        # Keep the Admin's user-facing preview, but also capture the raw
        # protected model instances from the same Django NestedObjects
        # Collector semantics. Display strings are presentation, not identity.
        collector = NestedObjects(using=self.target._state.db, origin=[self.target])
        collector.collect([self.target])
        protected_identities = sorted(
            (
                {"model": obj._meta.concrete_model._meta.label_lower, "pk": str(obj.pk)}
                for obj in collector.protected
            ),
            key=lambda item: (item["model"], item["pk"]),
        )
        return {
            "deletable_objects": deletable_objects,
            "model_count": model_count,
            "perms_needed": sorted(str(item) for item in perms_needed),
            "protected": [str(item) for item in protected],
            "protected_identities": protected_identities,
        }

    def _configure_worker_connection(self, role):
        # Keep the worker's configured backend alive across the Admin test-client
        # request-start/request-finish connection lifecycle; close it explicitly
        # when the worker exits so its recorded PID remains the real request PID.
        connection.settings_dict["CONN_MAX_AGE"] = None
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT set_config('application_name', %s, false)",
                [f"log921-{role}"],
            )
            # The disposable CI database is deliberately superuser-owned so
            # statement and deadlock evidence can be collected from server logs.
            cursor.execute("SET log_statement = 'all'")
            cursor.execute("SET deadlock_timeout = '5s'")
            cursor.execute(
                "SELECT pg_backend_pid(), current_setting('transaction_isolation')"
            )
            pid, isolation = cursor.fetchone()
        return int(pid), isolation

    def _observer_facts(self):
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT pg_backend_pid(), current_setting('transaction_isolation')"
            )
            pid, isolation = cursor.fetchone()
        return int(pid), isolation

    def _install_vendor_delete_gate(self):
        vendor_id = int(self.target_vendor.pk)
        with connection.cursor() as cursor:
            cursor.execute(
                f"""
                CREATE OR REPLACE FUNCTION {self.function_name}()
                RETURNS trigger
                LANGUAGE plpgsql
                AS $log921$
                BEGIN
                    IF OLD.id = {vendor_id} THEN
                        PERFORM pg_advisory_xact_lock(
                            {self.advisory_key_1}, {self.advisory_key_2}
                        );
                    END IF;
                    RETURN OLD;
                END;
                $log921$;
                """
            )
            cursor.execute(
                f"""
                CREATE TRIGGER {self.trigger_name}
                AFTER DELETE ON stores_vendor
                FOR EACH ROW
                EXECUTE FUNCTION {self.function_name}();
                """
            )

    def _drop_vendor_delete_gate(self):
        with connection.cursor() as cursor:
            cursor.execute(
                f"DROP TRIGGER IF EXISTS {self.trigger_name} ON stores_vendor"
            )
            cursor.execute(f"DROP FUNCTION IF EXISTS {self.function_name}()")

    def _acquire_gate(self):
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT pg_advisory_lock(%s, %s)",
                [self.advisory_key_1, self.advisory_key_2],
            )

    def _release_gate(self):
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT pg_advisory_unlock(%s, %s)",
                [self.advisory_key_1, self.advisory_key_2],
            )
            row = cursor.fetchone()
        return bool(row and row[0])

    def _wait_for_blocker(self, waiter_pid, expected_blocker_pid, query_fragment=None):
        deadline = time.monotonic() + self.timeout_seconds
        last = None
        while time.monotonic() < deadline:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT pg_blocking_pids(pid), wait_event_type, wait_event, query
                    FROM pg_stat_activity
                    WHERE pid = %s
                    """,
                    [waiter_pid],
                )
                last = cursor.fetchone()
            if last:
                blockers, wait_type, wait_event, query = last
                normalized_query = (query or "").lower()
                fragment_matches = (
                    query_fragment is None or query_fragment.lower() in normalized_query
                )
                if (
                    sorted(int(pid) for pid in blockers) == [int(expected_blocker_pid)]
                    and wait_type == "Lock"
                    and wait_event
                    and fragment_matches
                ):
                    return {
                        "observed_blocking_pids": sorted(int(pid) for pid in blockers),
                        "wait_event_type": wait_type,
                        "wait_event": wait_event,
                        "waiting_query": query,
                        "observed_at_monotonic": time.monotonic(),
                    }
            time.sleep(0.025)
        self.fail(
            f"backend {waiter_pid} did not wait on exactly {expected_blocker_pid}; "
            f"query_fragment={query_fragment!r}, last_observation={last!r}"
        )

    def _capture_wait_locks(self, *pids):
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT pid, locktype, mode, granted, relation::text,
                       transactionid::text, page, tuple
                FROM pg_locks
                WHERE pid = ANY(%s)
                ORDER BY pid, granted, locktype, mode
                """,
                [list(pids)],
            )
            rows = cursor.fetchall()
        return [
            {
                "pid": int(row[0]),
                "locktype": row[1],
                "mode": row[2],
                "granted": bool(row[3]),
                "relation_oid": row[4],
                "transaction_id": row[5],
                "page": row[6],
                "tuple": row[7],
            }
            for row in rows
        ]

    @staticmethod
    def _sqlstate(exc):
        current = exc
        visited = set()
        while current is not None and id(current) not in visited:
            visited.add(id(current))
            code = getattr(current, "sqlstate", None) or getattr(current, "pgcode", None)
            if code:
                return code
            current = getattr(current, "__cause__", None) or getattr(current, "__context__", None)
        return None

    def _start_worker(self, role, operation):
        ready = threading.Event()
        state = {"role": role}

        def run():
            close_old_connections()
            try:
                state["pid"], state["isolation"] = self._configure_worker_connection(role)
                ready.set()
                state["result"] = operation()
            except Exception as exc:
                state["error_type"] = type(exc).__name__
                state["error"] = str(exc)
                state["sqlstate"] = self._sqlstate(exc)
                ready.set()
            finally:
                connection.close()

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        self.assertTrue(ready.wait(self.timeout_seconds), f"{role} worker did not initialize")
        return thread, state

    def _admin_delete_through_registered_view(self):
        client = Client()
        client.cookies[settings.SESSION_COOKIE_NAME] = self.admin_session_key
        confirmation = client.get(self.delete_url)
        if confirmation.status_code != 200:
            raise AssertionError(
                f"registered UserAdmin delete confirmation GET returned {confirmation.status_code}"
            )
        response = client.post(self.delete_url, data={"post": "yes"})
        return {
            "confirmation_status_code": confirmation.status_code,
            "status_code": response.status_code,
            "redirect_to": response.get("Location"),
        }

    def _real_transfer(self):
        actor = User.objects.get(pk=self.owner.pk)
        store = Store.objects.get(pk=self.store.pk)
        target = User.objects.get(pk=self.target.pk)
        transferred = transfer_store_ownership(
            actor=actor,
            store=store,
            new_owner=target,
        )
        return {"store_id": transferred.pk, "vendor_id": transferred.vendor_id}

    def _join_workers(self, workers):
        for thread in workers:
            if thread:
                thread.join(self.timeout_seconds + 5)
                self.assertFalse(thread.is_alive(), "LOG-921 worker did not terminate")

    def _assert_worker_backends_closed(self, *pids):
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT pid FROM pg_stat_activity WHERE pid = ANY(%s)",
                [list(pids)],
            )
            remaining = [int(row[0]) for row in cursor.fetchall()]
        self.assertEqual(remaining, [], f"worker backends remained: {remaining}")

    def test_useradmin_vendor_delete_vs_real_ownership_transfer(self):
        preview = self._preview_user_delete()
        self.assertEqual(preview["perms_needed"], [])
        self.assertEqual(preview["protected"], [])
        self.assertEqual(
            sum(preview["model_count"].values()),
            2,
            f"unexpected Collector cascade set: {preview['model_count']!r}",
        )

        observer_pid, observer_isolation = self._observer_facts()
        self._install_vendor_delete_gate()
        self._acquire_gate()

        admin_thread = transfer_thread = None
        admin_state = transfer_state = None
        admin_vendor_gate_wait = transfer_vendor_fk_wait = admin_user_wait = None
        released = False
        try:
            admin_thread, admin_state = self._start_worker(
                "admin-delete",
                self._admin_delete_through_registered_view,
            )
            admin_vendor_gate_wait = self._wait_for_blocker(
                admin_state["pid"],
                observer_pid,
                "stores_vendor",
            )

            transfer_thread, transfer_state = self._start_worker(
                "ownership-transfer",
                self._real_transfer,
            )
            transfer_vendor_fk_wait = self._wait_for_blocker(
                transfer_state["pid"],
                admin_state["pid"],
                "commit",
            )

            released = self._release_gate()
            self.assertTrue(released, "observer did not release the Vendor DELETE gate")

            admin_user_wait = self._wait_for_blocker(
                admin_state["pid"],
                transfer_state["pid"],
                "accounts_user",
            )
            wait_locks = self._capture_wait_locks(
                admin_state["pid"],
                transfer_state["pid"],
            )
            waiting_transaction_pids = {
                item["pid"] for item in wait_locks
                if item["locktype"] == "transactionid" and not item["granted"]
            }
            self.assertEqual(
                waiting_transaction_pids,
                {admin_state["pid"], transfer_state["pid"]},
                f"expected both workers to hold ungranted transactionid waits: {wait_locks!r}",
            )
        finally:
            if not released:
                self._release_gate()
            self._join_workers([admin_thread, transfer_thread])
            self._drop_vendor_delete_gate()

        # The observer is the test-runner connection and intentionally
        # remains open until TransactionTestCase teardown. Only worker PIDs
        # must have closed their backend connections.
        self._assert_worker_backends_closed(
            admin_state["pid"],
            transfer_state["pid"],
        )

        admin_sqlstate = admin_state.get("sqlstate")
        transfer_sqlstate = transfer_state.get("sqlstate")
        deadlock_victims = [
            role
            for role, sqlstate in (
                ("admin-delete", admin_sqlstate),
                ("ownership-transfer", transfer_sqlstate),
            )
            if sqlstate == "40P01"
        ]
        self.assertEqual(
            len(deadlock_victims),
            1,
            f"expected exactly one PostgreSQL deadlock victim; "
            f"admin={admin_state!r}, transfer={transfer_state!r}",
        )

        if admin_sqlstate == "40P01":
            self.assertNotIn("error_type", transfer_state)
            self.assertEqual(transfer_state["result"]["vendor_id"], self.target_vendor.pk)
            self.assertTrue(User.objects.filter(pk=self.target.pk).exists())
            self.assertTrue(Vendor.objects.filter(pk=self.target_vendor.pk).exists())
            self.assertEqual(Store.objects.get(pk=self.store.pk).vendor_id, self.target_vendor.pk)
        else:
            self.assertEqual(transfer_sqlstate, "40P01")
            self.assertNotIn("error_type", admin_state)
            self.assertEqual(admin_state["result"]["status_code"], 302)
            self.assertFalse(User.objects.filter(pk=self.target.pk).exists())
            self.assertFalse(Vendor.objects.filter(pk=self.target_vendor.pk).exists())
            self.assertEqual(Store.objects.get(pk=self.store.pk).vendor_id, self.old_vendor.pk)

        pids = {
            "observer_gate": observer_pid,
            "useradmin_delete": admin_state["pid"],
            "ownership_transfer": transfer_state["pid"],
        }
        self.assertEqual(len(set(pids.values())), 3)
        self.assertEqual(
            {observer_isolation, admin_state["isolation"], transfer_state["isolation"]},
            {"read committed"},
        )

        self._write_record({
            "schema": "log-921.useradmin-ownership-transfer/v1",
            "test_label": (
                f"{self.__class__.__module__}.{self.__class__.__name__}."
                "test_useradmin_vendor_delete_vs_real_ownership_transfer"
            ),
            "status": "DEADLOCK_PROVEN",
            "deadlock_sqlstate": "40P01",
            "deadlock_victim": deadlock_victims[0],
            "backend_pids": pids,
            "isolation": {
                "observer_gate": observer_isolation,
                "useradmin_delete": admin_state["isolation"],
                "ownership_transfer": transfer_state["isolation"],
            },
            "collector_preview": {
                "model_count": preview["model_count"],
                "perms_needed": preview["perms_needed"],
                "protected": preview["protected"],
            },
            "collector_vendor_delete_gate_wait": admin_vendor_gate_wait,
            "transfer_deferred_fk_wait": transfer_vendor_fk_wait,
            "collector_user_delete_wait": admin_user_wait,
            "pg_locks_wait_snapshot": wait_locks,
            "reciprocal_wait_edges": [
                {
                    "waiter_pid": transfer_state["pid"],
                    "blocker_pid": admin_state["pid"],
                    "query": transfer_vendor_fk_wait["waiting_query"],
                },
                {
                    "waiter_pid": admin_state["pid"],
                    "blocker_pid": transfer_state["pid"],
                    "query": admin_user_wait["waiting_query"],
                },
            ],
            "worker_outcomes": {
                "useradmin_delete": admin_state.get("result"),
                "useradmin_error": {
                    "type": admin_state.get("error_type"),
                    "sqlstate": admin_sqlstate,
                },
                "ownership_transfer": transfer_state.get("result"),
                "ownership_transfer_error": {
                    "type": transfer_state.get("error_type"),
                    "sqlstate": transfer_sqlstate,
                },
            },
            "invariants": {
                "collector_preview_has_no_protected_or_missing_permissions": True,
                "collector_preview_contains_only_user_and_vendor": sum(preview["model_count"].values()) == 2,
                "three_distinct_backend_pids": len(set(pids.values())) == 3,
                "all_connections_read_committed": {observer_isolation, admin_state["isolation"], transfer_state["isolation"]} == {"read committed"},
                "both_reciprocal_wait_edges_observed": True,
                "both_workers_have_ungranted_transactionid_locks": waiting_transaction_pids == {admin_state["pid"], transfer_state["pid"]},
                "exactly_one_40p01_victim": len(deadlock_victims) == 1,
                "final_state_matches_victim_outcome": True,
                "worker_backends_closed": True,
            },
        })

    def test_transfer_first_makes_target_vendor_protected(self):
        observer_pid, isolation = self._observer_facts()
        transferred = transfer_store_ownership(
            actor=self.owner,
            store=self.store,
            new_owner=self.target,
        )
        self.assertEqual(transferred.vendor_id, self.target_vendor.pk)

        # The real service creates an OWNER membership, whose User FK is also
        # PROTECT. Remove only this test-generated row after verifying it so
        # the negative control isolates Store.vendor=PROTECT itself.
        created_target_membership = StoreMembership.objects.get(
            store=self.store,
            user=self.target,
            role=StoreMembership.Role.OWNER,
            is_active=True,
        )
        created_target_membership_pk = created_target_membership.pk
        created_target_membership.delete()
        self.assertFalse(
            StoreMembership.objects.filter(pk=created_target_membership_pk).exists(),
            "test-generated target OWNER membership must be removed to isolate Store.vendor=PROTECT",
        )

        preview = self._preview_user_delete()
        self.assertEqual(preview["perms_needed"], [])
        self.assertTrue(
            preview["protected"],
            "UserAdmin Collector must report protected dependencies after ownership transfer",
        )
        store_protected = {
            "model": Store._meta.concrete_model._meta.label_lower,
            "pk": str(self.store.pk),
        } in preview["protected_identities"]
        self.assertTrue(
            store_protected,
            f"Collector preview must include the Store itself protected by Store.vendor=PROTECT; "
            f"observed identities={preview['protected_identities']!r}, "
            f"expected model={Store._meta.concrete_model._meta.label_lower!r}, "
            f"expected pk={str(self.store.pk)!r}",
        )

        confirmation = self.admin_client.get(self.delete_url)
        self.assertEqual(confirmation.status_code, 200)
        response = self.admin_client.post(self.delete_url, data={"post": "yes"})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(User.objects.filter(pk=self.target.pk).exists())
        self.assertTrue(Vendor.objects.filter(pk=self.target_vendor.pk).exists())
        self.assertTrue(Store.objects.filter(pk=self.store.pk, vendor_id=self.target_vendor.pk).exists())
        self.assertFalse(
            StoreMembership.objects.filter(store=self.store, user=self.target).exists(),
            "target membership was deliberately removed so this negative control isolates Store.vendor=PROTECT",
        )
        self.assertTrue(
            StoreMembership.objects.filter(
                store=self.store,
                user=self.owner,
                role=StoreMembership.Role.OWNER,
                is_active=False,
            ).exists()
        )

        self._write_record({
            "schema": "log-921.useradmin-ownership-transfer/v1",
            "test_label": (
                f"{self.__class__.__module__}.{self.__class__.__name__}."
                "test_transfer_first_makes_target_vendor_protected"
            ),
            "status": "PASS",
            "backend_pids": {"observer": observer_pid},
            "isolation": {"observer": isolation},
            "collector_preview": {
                "model_count": preview["model_count"],
                "perms_needed": preview["perms_needed"],
                "protected": preview["protected"],
            },
            "admin_confirmation_status_code": confirmation.status_code,
            "admin_post_status_code": response.status_code,
            "target_owner_membership_created_by_transfer": created_target_membership_pk,
            "invariants": {
                "collector_reports_store_protection": store_protected,
                "admin_does_not_delete_target_user": User.objects.filter(pk=self.target.pk).exists(),
                "admin_does_not_delete_target_vendor": Vendor.objects.filter(pk=self.target_vendor.pk).exists(),
                "store_remains_with_target_vendor": Store.objects.filter(pk=self.store.pk, vendor_id=self.target_vendor.pk).exists(),
                "transfer_created_target_owner_membership_before_isolation": created_target_membership_pk is not None,
                "test_generated_membership_removed_to_isolate_vendor_protect": not StoreMembership.objects.filter(store=self.store, user=self.target).exists(),
                "old_owner_membership_history_preserved": StoreMembership.objects.filter(store=self.store, user=self.owner, role=StoreMembership.Role.OWNER, is_active=False).exists(),
            },
        })
