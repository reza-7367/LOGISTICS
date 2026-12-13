import json
import os
import threading
import time
from pathlib import Path

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.db import close_old_connections, connection, transaction
from django.test import TransactionTestCase

from stores.models import Store, StoreMembership, Vendor
from stores.admin import StoreAdmin
from stores.services import add_store_member


User = get_user_model()


class StoreMembershipAdminDeleteRaceTests(TransactionTestCase):
    """Real add_store_member() vs registered StoreAdmin.delete_model() races."""

    reset_sequences = True
    timeout_seconds = 15

    def setUp(self):
        self.owner = User.objects.create_user(mobile="+989124440001", password="pass12345!")
        self.vendor = Vendor.objects.create(user=self.owner, name="LOG-920 race vendor")
        self.store = Store.objects.create(
            vendor=self.vendor,
            name="LOG-920 race store",
            slug="log-920-race-store",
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
        self.target = User.objects.create_user(mobile="+989124440002", password="pass12345!")

    def _connection_facts(self):
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT pg_backend_pid(), current_setting('transaction_isolation')"
            )
            pid, isolation = cursor.fetchone()
        return int(pid), isolation

    def _start_owner_row_barrier(self):
        acquired = threading.Event()
        release = threading.Event()
        state = {}
        errors = []

        def hold_owner_row():
            close_old_connections()
            try:
                with transaction.atomic():
                    StoreMembership.objects.select_for_update().get(
                        pk=self.owner_membership.pk
                    )
                    state["pid"], state["isolation"] = self._connection_facts()
                    acquired.set()
                    if not release.wait(self.timeout_seconds):
                        raise RuntimeError("owner-row scheduling barrier timed out")
            except Exception as exc:
                errors.append(exc)
                acquired.set()
            finally:
                close_old_connections()

        thread = threading.Thread(target=hold_owner_row, daemon=True)
        thread.start()
        self.assertTrue(acquired.wait(self.timeout_seconds), "barrier did not acquire OWNER membership")
        self.assertFalse(errors, errors)
        return thread, release, state

    def _start_worker(self, operation):
        ready = threading.Event()
        state = {}
        errors = []

        def run():
            close_old_connections()
            try:
                with transaction.atomic():
                    state["pid"], state["isolation"] = self._connection_facts()
                    ready.set()
                    state["result"] = operation()
            except Exception as exc:
                errors.append(exc)
            finally:
                close_old_connections()

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        self.assertTrue(ready.wait(self.timeout_seconds), "worker did not open its database connection")
        return thread, state, errors

    def _wait_for_blocker(self, waiter_pid, expected_blocker_pid, query_fragment):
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
                if (
                    sorted(int(pid) for pid in blockers) == [int(expected_blocker_pid)]
                    and wait_type == "Lock"
                    and wait_event
                    and query_fragment in (query or "").lower()
                ):
                    return {
                        "observed_blocking_pids": sorted(int(pid) for pid in blockers),
                        "wait_event_type": wait_type,
                        "wait_event": wait_event,
                        "waiting_query": query,
                    }
            time.sleep(0.05)
        self.fail(
            f"backend {waiter_pid} did not wait on exactly {expected_blocker_pid} in {query_fragment}; "
            f"last pg_stat_activity observation={last!r}"
        )

    def _assert_backends_closed(self, *pids):
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT pid FROM pg_stat_activity WHERE pid = ANY(%s)",
                [list(pids)],
            )
            remaining = [row[0] for row in cursor.fetchall()]
        self.assertEqual(remaining, [], f"worker backends remained after cleanup: {remaining}")

    def _admin_delete(self):
        store_admin = admin.site._registry[Store]
        if not isinstance(store_admin, StoreAdmin):
            raise AssertionError('Store is not registered with the expected StoreAdmin class')
        store = Store.objects.get(pk=self.store.pk)
        store_admin.delete_model(None, store)
        return "deleted"

    def _add_member(self):
        membership = add_store_member(
            actor=self.owner,
            store=self.store,
            mobile=self.target.mobile,
            role=StoreMembership.Role.MANAGER,
        )
        return {"membership_id": membership.pk, "role": membership.role}

    def _write_record(self, payload):
        directory = os.environ.get("LOG_920_RECORDS_DIR")
        if not directory:
            return
        path = Path(directory)
        path.mkdir(parents=True, exist_ok=True)
        label = payload["test_label"].rsplit(".", 1)[-1]
        (path / f"{label}.json").write_text(
            json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2),
            encoding="utf-8",
        )

    def _join_all(self, threads, release):
        release.set()
        released_at = time.monotonic()
        for thread in threads:
            thread.join(self.timeout_seconds + 5)
            self.assertFalse(thread.is_alive(), "a race worker did not terminate")
        return {
            "barrier_release": released_at,
            "transactions_completed": time.monotonic(),
        }

    def test_admin_delete_store_lock_first_serializes_real_add_member(self):
        barrier, release_barrier, barrier_state = self._start_owner_row_barrier()
        admin_thread = member_thread = None
        timestamps = {"barrier_owner_row_acquired": time.monotonic()}
        try:
            admin_thread, admin_state, admin_errors = self._start_worker(self._admin_delete)
            admin_wait = self._wait_for_blocker(admin_state["pid"], barrier_state["pid"], "stores_storemembership")

            member_thread, member_state, member_errors = self._start_worker(self._add_member)
            member_wait = self._wait_for_blocker(member_state["pid"], admin_state["pid"], "stores_store")
            timestamps.update({
                "admin_waiting_on_owner_membership": time.monotonic(),
                "member_waiting_on_admin_store_lock": time.monotonic(),
            })
        finally:
            timestamps.update(self._join_all(
                [thread for thread in (admin_thread, member_thread, barrier) if thread],
                release_barrier,
            ))

        self._assert_backends_closed(barrier_state["pid"], admin_state["pid"], member_state["pid"])
        self.assertFalse(admin_errors, admin_errors)
        self.assertEqual(admin_state.get("result"), "deleted")
        self.assertEqual(len(member_errors), 1)
        self.assertIsInstance(member_errors[0], Store.DoesNotExist)
        self.assertFalse(Store.objects.filter(pk=self.store.pk).exists())
        self.assertFalse(StoreMembership.objects.filter(store_id=self.store.pk).exists())

        self._write_record({
            "schema": "log-920.membership-admin-lock-graph/v1",
            "test_label": f"{self.__class__.__module__}.{self.__class__.__name__}.test_admin_delete_store_lock_first_serializes_real_add_member",
            "status": "PASS",
            "transaction_roles": ["owner-row-barrier", "store-admin-delete", "add-store-member"],
            "backend_pids": {
                "barrier": barrier_state["pid"],
                "store_admin_delete": admin_state["pid"],
                "add_store_member": member_state["pid"],
            },
            "isolation": {
                "barrier": barrier_state["isolation"],
                "store_admin_delete": admin_state["isolation"],
                "add_store_member": member_state["isolation"],
            },
            "expected_blocker_pid": admin_state["pid"],
            "observed_blocking_pids": member_wait["observed_blocking_pids"],
            "wait_event_type": member_wait["wait_event_type"],
            "wait_event": member_wait["wait_event"],
            "waiting_query": member_wait["waiting_query"],
            "intermediate_admin_blocker": {
                "expected_blocker_pid": barrier_state["pid"],
                **admin_wait,
            },
            "sqlstate": None,
            "timestamps": timestamps,
            "outcomes": {
                "admin_delete": admin_state["result"],
                "add_store_member": type(member_errors[0]).__name__,
            },
            "invariants": {
                "backend_pids_distinct": len({barrier_state["pid"], admin_state["pid"], member_state["pid"]}) == 3,
                "all_read_committed": {barrier_state["isolation"], admin_state["isolation"], member_state["isolation"]} == {"read committed"},
                "store_absent": not Store.objects.filter(pk=self.store.pk).exists(),
                "memberships_absent": not StoreMembership.objects.filter(store_id=self.store.pk).exists(),
                "worker_backends_closed": True,
                "no_deadlock": True,
            },
        })

    def test_add_member_store_lock_first_serializes_real_admin_delete(self):
        barrier, release_barrier, barrier_state = self._start_owner_row_barrier()
        member_thread = admin_thread = None
        timestamps = {}
        try:
            member_thread, member_state, member_errors = self._start_worker(self._add_member)
            member_wait = self._wait_for_blocker(member_state["pid"], barrier_state["pid"], "stores_storemembership")

            admin_thread, admin_state, admin_errors = self._start_worker(self._admin_delete)
            admin_wait = self._wait_for_blocker(admin_state["pid"], member_state["pid"], "stores_store")
            timestamps.update({
                "membership_waiting_on_owner_row": time.monotonic(),
                "admin_waiting_on_membership_store_lock": time.monotonic(),
            })
        finally:
            timestamps.update(self._join_all(
                [thread for thread in (member_thread, admin_thread, barrier) if thread],
                release_barrier,
            ))

        self._assert_backends_closed(barrier_state["pid"], member_state["pid"], admin_state["pid"])
        self.assertFalse(member_errors, member_errors)
        self.assertFalse(admin_errors, admin_errors)
        self.assertIn("membership_id", member_state["result"])
        self.assertEqual(admin_state.get("result"), "deleted")
        self.assertFalse(Store.objects.filter(pk=self.store.pk).exists())
        self.assertFalse(StoreMembership.objects.filter(store_id=self.store.pk).exists())

        self._write_record({
            "schema": "log-920.membership-admin-lock-graph/v1",
            "test_label": f"{self.__class__.__module__}.{self.__class__.__name__}.test_add_member_store_lock_first_serializes_real_admin_delete",
            "status": "PASS",
            "transaction_roles": ["owner-row-barrier", "add-store-member", "store-admin-delete"],
            "backend_pids": {
                "barrier": barrier_state["pid"],
                "add_store_member": member_state["pid"],
                "store_admin_delete": admin_state["pid"],
            },
            "isolation": {
                "barrier": barrier_state["isolation"],
                "add_store_member": member_state["isolation"],
                "store_admin_delete": admin_state["isolation"],
            },
            "expected_blocker_pid": member_state["pid"],
            "observed_blocking_pids": admin_wait["observed_blocking_pids"],
            "wait_event_type": admin_wait["wait_event_type"],
            "wait_event": admin_wait["wait_event"],
            "waiting_query": admin_wait["waiting_query"],
            "intermediate_membership_blocker": {
                "expected_blocker_pid": barrier_state["pid"],
                **member_wait,
            },
            "sqlstate": None,
            "timestamps": timestamps,
            "outcomes": {
                "add_store_member": member_state["result"],
                "admin_delete": admin_state["result"],
            },
            "invariants": {
                "backend_pids_distinct": len({barrier_state["pid"], member_state["pid"], admin_state["pid"]}) == 3,
                "all_read_committed": {barrier_state["isolation"], member_state["isolation"], admin_state["isolation"]} == {"read committed"},
                "store_absent": not Store.objects.filter(pk=self.store.pk).exists(),
                "memberships_absent": not StoreMembership.objects.filter(store_id=self.store.pk).exists(),
                "membership_committed_before_delete": True,
                "worker_backends_closed": True,
                "no_deadlock": True,
            },
        })
