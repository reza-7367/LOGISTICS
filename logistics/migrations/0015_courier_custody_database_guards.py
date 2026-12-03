"""PostgreSQL guards for Courier-to-Courier Custody handoff evidence.

The triggers enforce append-only evidence and relational invariants for ordinary
DML, including direct SQL writes. They do not authenticate a database client:
asserted_by is bound to the declared Courier principal, while authentication
and authorization remain the responsibility of the trusted application layer.
Non-PostgreSQL development databases retain the Django-layer guards only.
"""
from django.db import migrations


FORWARD_SQL = (
    """
    CREATE OR REPLACE FUNCTION logistics_guard_courier_custody_handoff()
    RETURNS trigger AS $$
    DECLARE
        root_shipment_id bigint;
        root_assignment_id bigint;
        root_courier_ref varchar(128);
        source_courier_ref varchar(128);
        receiver_courier_ref varchar(128);
        predecessor_shipment_id bigint;
        predecessor_receiver_ref varchar(128);
        predecessor_receiver_assignment_id bigint;
        latest_transfer_id bigint;
    BEGIN
        IF TG_OP = 'DELETE' THEN
            RAISE EXCEPTION 'Courier Custody handoff history is append-only'
                USING ERRCODE = 'integrity_constraint_violation';
        END IF;

        IF TG_OP = 'INSERT' THEN
            IF NEW.status <> 'PENDING' OR NEW.completed_at IS NOT NULL THEN
                RAISE EXCEPTION 'A new handoff must begin PENDING without completed_at'
                    USING ERRCODE = 'check_violation';
            END IF;
            IF NEW.releasing_courier_principal_ref = NEW.receiving_courier_principal_ref THEN
                RAISE EXCEPTION 'A Courier cannot hand Custody to themselves'
                    USING ERRCODE = 'check_violation';
            END IF;

            PERFORM 1 FROM logistics_shipment WHERE id = NEW.shipment_id FOR UPDATE;

            SELECT shipment_id, assignment_id, courier_principal_ref
              INTO root_shipment_id, root_assignment_id, root_courier_ref
              FROM logistics_shipmentcustody WHERE id = NEW.source_custody_id;
            IF NOT FOUND OR root_shipment_id <> NEW.shipment_id THEN
                RAISE EXCEPTION 'Handoff source Custody belongs to another Shipment'
                    USING ERRCODE = 'foreign_key_violation';
            END IF;

            SELECT courier_principal_ref INTO source_courier_ref
              FROM logistics_missionassignment WHERE id = NEW.source_assignment_id;
            SELECT courier_principal_ref INTO receiver_courier_ref
              FROM logistics_missionassignment WHERE id = NEW.receiving_assignment_id;
            IF source_courier_ref IS DISTINCT FROM NEW.releasing_courier_principal_ref
               OR receiver_courier_ref IS DISTINCT FROM NEW.receiving_courier_principal_ref THEN
                RAISE EXCEPTION 'Handoff Assignment identities do not match its Custody principals'
                    USING ERRCODE = 'check_violation';
            END IF;
            IF NEW.initiated_by_id::text <> NEW.releasing_courier_principal_ref THEN
                RAISE EXCEPTION 'Handoff initiator principal does not match the releasing Courier'
                    USING ERRCODE = 'check_violation';
            END IF;

            IF NEW.predecessor_transfer_id IS NULL THEN
                IF root_courier_ref <> NEW.releasing_courier_principal_ref
                   OR root_assignment_id <> NEW.source_assignment_id
                   OR EXISTS (
                       SELECT 1 FROM logistics_couriercustodytransfer
                       WHERE shipment_id = NEW.shipment_id
                   ) THEN
                    RAISE EXCEPTION 'Initial Handoff must follow the root Custody; later Handoffs must name a predecessor'
                        USING ERRCODE = 'check_violation';
                END IF;
            ELSE
                SELECT shipment_id, to_courier_principal_ref, receiving_assignment_id
                  INTO predecessor_shipment_id, predecessor_receiver_ref, predecessor_receiver_assignment_id
                  FROM logistics_couriercustodytransfer WHERE id = NEW.predecessor_transfer_id;
                IF NOT FOUND THEN
                    RAISE EXCEPTION 'Handoff predecessor Transfer does not exist'
                        USING ERRCODE = 'check_violation';
                END IF;
                SELECT id INTO latest_transfer_id
                  FROM logistics_couriercustodytransfer
                 WHERE shipment_id = NEW.shipment_id
                 ORDER BY sequence DESC LIMIT 1;
                IF NOT FOUND OR latest_transfer_id IS DISTINCT FROM NEW.predecessor_transfer_id
                   OR predecessor_shipment_id <> NEW.shipment_id
                   OR predecessor_receiver_ref <> NEW.releasing_courier_principal_ref
                   OR predecessor_receiver_assignment_id <> NEW.source_assignment_id THEN
                    RAISE EXCEPTION 'Handoff predecessor does not establish the current Custody holder'
                        USING ERRCODE = 'check_violation';
                END IF;
            END IF;
            RETURN NEW;
        END IF;

        IF ROW(
            NEW.reference, NEW.shipment_id, NEW.source_custody_id, NEW.predecessor_transfer_id,
            NEW.source_assignment_id, NEW.receiving_assignment_id,
            NEW.releasing_courier_principal_ref, NEW.receiving_courier_principal_ref,
            NEW.initiated_by_id, NEW.idempotency_key, NEW.created_at
        ) IS DISTINCT FROM ROW(
            OLD.reference, OLD.shipment_id, OLD.source_custody_id, OLD.predecessor_transfer_id,
            OLD.source_assignment_id, OLD.receiving_assignment_id,
            OLD.releasing_courier_principal_ref, OLD.receiving_courier_principal_ref,
            OLD.initiated_by_id, OLD.idempotency_key, OLD.created_at
        ) THEN
            RAISE EXCEPTION 'Courier Custody handoff identity is immutable'
                USING ERRCODE = 'integrity_constraint_violation';
        END IF;

        IF NEW.status <> OLD.status AND NOT (
            OLD.status = 'PENDING' AND NEW.status IN ('REVIEW_REQUIRED', 'COMPLETED')
        ) THEN
            RAISE EXCEPTION 'Invalid Courier Custody handoff status transition'
                USING ERRCODE = 'check_violation';
        END IF;
        IF OLD.completed_at IS NOT NULL AND NEW.completed_at IS DISTINCT FROM OLD.completed_at THEN
            RAISE EXCEPTION 'Handoff completion timestamp is immutable'
                USING ERRCODE = 'integrity_constraint_violation';
        END IF;
        IF NEW.status = 'COMPLETED' THEN
            IF NEW.completed_at IS NULL OR NOT EXISTS (
                SELECT 1 FROM logistics_couriercustodytransfer WHERE handoff_id = OLD.id
            ) THEN
                RAISE EXCEPTION 'Completed handoff requires its immutable Transfer and completion timestamp'
                    USING ERRCODE = 'check_violation';
            END IF;
        ELSIF NEW.completed_at IS NOT NULL THEN
            RAISE EXCEPTION 'Only a completed handoff may have completed_at'
                USING ERRCODE = 'check_violation';
        END IF;
        RETURN NEW;
    END;
    $$ LANGUAGE plpgsql;
    """,
    """
    CREATE OR REPLACE FUNCTION logistics_guard_courier_custody_assertion()
    RETURNS trigger AS $$
    DECLARE
        h logistics_couriercustodyhandoff%ROWTYPE;
        expected_principal varchar(128);
    BEGIN
        IF TG_OP <> 'INSERT' THEN
            RAISE EXCEPTION 'Courier Custody handoff assertions are append-only'
                USING ERRCODE = 'integrity_constraint_violation';
        END IF;

        PERFORM 1 FROM logistics_shipment WHERE id = NEW.shipment_id FOR UPDATE;
        SELECT * INTO h FROM logistics_couriercustodyhandoff
         WHERE id = NEW.handoff_id FOR UPDATE;
        IF NOT FOUND OR h.status <> 'PENDING' OR h.shipment_id <> NEW.shipment_id THEN
            RAISE EXCEPTION 'Assertion requires a pending handoff for the same Shipment'
                USING ERRCODE = 'check_violation';
        END IF;

        IF NEW.kind = 'RELEASE' THEN
            expected_principal := h.releasing_courier_principal_ref;
        ELSIF NEW.kind = 'RECEIPT' THEN
            expected_principal := h.receiving_courier_principal_ref;
        ELSE
            RAISE EXCEPTION 'Unknown Custody handoff assertion kind'
                USING ERRCODE = 'check_violation';
        END IF;
        IF NEW.courier_principal_ref <> expected_principal
           OR NEW.asserted_by_id::text <> NEW.courier_principal_ref THEN
            RAISE EXCEPTION 'Assertion principal and actor identity do not match the handoff role'
                USING ERRCODE = 'check_violation';
        END IF;
        RETURN NEW;
    END;
    $$ LANGUAGE plpgsql;
    """,
    """
    CREATE OR REPLACE FUNCTION logistics_guard_courier_custody_transfer()
    RETURNS trigger AS $$
    DECLARE
        h logistics_couriercustodyhandoff%ROWTYPE;
        source_courier_ref varchar(128);
        receiver_courier_ref varchar(128);
        predecessor logistics_couriercustodytransfer%ROWTYPE;
        release_count integer;
        receipt_count integer;
    BEGIN
        IF TG_OP <> 'INSERT' THEN
            RAISE EXCEPTION 'Courier Custody Transfer history is append-only'
                USING ERRCODE = 'integrity_constraint_violation';
        END IF;

        PERFORM 1 FROM logistics_shipment WHERE id = NEW.shipment_id FOR UPDATE;
        SELECT * INTO h FROM logistics_couriercustodyhandoff
         WHERE id = NEW.handoff_id FOR UPDATE;
        IF NOT FOUND OR h.status <> 'PENDING' THEN
            RAISE EXCEPTION 'A new Transfer requires a pending Handoff'
                USING ERRCODE = 'check_violation';
        END IF;
        IF h.shipment_id <> NEW.shipment_id
           OR h.releasing_courier_principal_ref <> NEW.from_courier_principal_ref
           OR h.receiving_courier_principal_ref <> NEW.to_courier_principal_ref
           OR h.source_assignment_id <> NEW.releasing_assignment_id
           OR h.receiving_assignment_id <> NEW.receiving_assignment_id
           OR h.predecessor_transfer_id IS DISTINCT FROM NEW.prior_transfer_id THEN
            RAISE EXCEPTION 'Transfer identity does not match its immutable Handoff'
                USING ERRCODE = 'check_violation';
        END IF;

        SELECT courier_principal_ref INTO source_courier_ref
          FROM logistics_missionassignment WHERE id = NEW.releasing_assignment_id;
        SELECT courier_principal_ref INTO receiver_courier_ref
          FROM logistics_missionassignment WHERE id = NEW.receiving_assignment_id;
        IF source_courier_ref IS DISTINCT FROM NEW.from_courier_principal_ref
           OR receiver_courier_ref IS DISTINCT FROM NEW.to_courier_principal_ref THEN
            RAISE EXCEPTION 'Transfer Assignment principals do not match the named Couriers'
                USING ERRCODE = 'check_violation';
        END IF;

        SELECT count(*) INTO release_count
          FROM logistics_couriercustodyhandoffassertion
         WHERE handoff_id = h.id AND shipment_id = NEW.shipment_id
           AND kind = 'RELEASE'
           AND courier_principal_ref = h.releasing_courier_principal_ref
           AND asserted_by_id::text = h.releasing_courier_principal_ref;
        SELECT count(*) INTO receipt_count
          FROM logistics_couriercustodyhandoffassertion
         WHERE handoff_id = h.id AND shipment_id = NEW.shipment_id
           AND kind = 'RECEIPT'
           AND courier_principal_ref = h.receiving_courier_principal_ref
           AND asserted_by_id::text = h.receiving_courier_principal_ref;
        IF release_count <> 1 OR receipt_count <> 1 THEN
            RAISE EXCEPTION 'Transfer requires exactly one matching RELEASE and RECEIPT assertion'
                USING ERRCODE = 'check_violation';
        END IF;

        IF NEW.sequence = 1 THEN
            IF NEW.prior_custody_id IS DISTINCT FROM h.source_custody_id
               OR NEW.prior_transfer_id IS NOT NULL THEN
                RAISE EXCEPTION 'First Transfer must follow the Handoff root Custody'
                    USING ERRCODE = 'check_violation';
            END IF;
        ELSE
            IF NEW.prior_custody_id IS NOT NULL OR NEW.prior_transfer_id IS NULL THEN
                RAISE EXCEPTION 'Subsequent Transfer must follow its preceding Transfer'
                    USING ERRCODE = 'check_violation';
            END IF;
            SELECT * INTO predecessor FROM logistics_couriercustodytransfer
             WHERE id = NEW.prior_transfer_id;
            IF NOT FOUND OR predecessor.shipment_id <> NEW.shipment_id
               OR predecessor.sequence + 1 <> NEW.sequence
               OR predecessor.to_courier_principal_ref <> NEW.from_courier_principal_ref
               OR predecessor.receiving_assignment_id <> NEW.releasing_assignment_id THEN
                RAISE EXCEPTION 'Transfer predecessor does not establish the releasing Courier lineage'
                    USING ERRCODE = 'check_violation';
            END IF;
        END IF;
        IF NEW.from_courier_principal_ref = NEW.to_courier_principal_ref THEN
            RAISE EXCEPTION 'A Custody Transfer must change Courier holder'
                USING ERRCODE = 'check_violation';
        END IF;
        RETURN NEW;
    END;
    $$ LANGUAGE plpgsql;
    """,
    "CREATE TRIGGER logistics_custody_handoff_guard BEFORE INSERT OR UPDATE OR DELETE ON logistics_couriercustodyhandoff FOR EACH ROW EXECUTE FUNCTION logistics_guard_courier_custody_handoff();",
    "CREATE TRIGGER logistics_custody_assertion_guard BEFORE INSERT OR UPDATE OR DELETE ON logistics_couriercustodyhandoffassertion FOR EACH ROW EXECUTE FUNCTION logistics_guard_courier_custody_assertion();",
    "CREATE TRIGGER logistics_custody_transfer_guard BEFORE INSERT OR UPDATE OR DELETE ON logistics_couriercustodytransfer FOR EACH ROW EXECUTE FUNCTION logistics_guard_courier_custody_transfer();",
)

REVERSE_SQL = (
    "DROP TRIGGER IF EXISTS logistics_custody_transfer_guard ON logistics_couriercustodytransfer;",
    "DROP TRIGGER IF EXISTS logistics_custody_assertion_guard ON logistics_couriercustodyhandoffassertion;",
    "DROP TRIGGER IF EXISTS logistics_custody_handoff_guard ON logistics_couriercustodyhandoff;",
    "DROP FUNCTION IF EXISTS logistics_guard_courier_custody_transfer();",
    "DROP FUNCTION IF EXISTS logistics_guard_courier_custody_assertion();",
    "DROP FUNCTION IF EXISTS logistics_guard_courier_custody_handoff();",
)


def install_guards(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    with schema_editor.connection.cursor() as cursor:
        for statement in FORWARD_SQL:
            cursor.execute(statement)


def remove_guards(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    with schema_editor.connection.cursor() as cursor:
        for statement in REVERSE_SQL:
            cursor.execute(statement)


class Migration(migrations.Migration):
    dependencies = [
        ("logistics", "0014_courier_custody_handoff"),
    ]

    operations = [
        migrations.RunPython(install_guards, remove_guards),
    ]
