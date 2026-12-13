-- LOG-915 deployment template; run as the event-table owner after migration.
-- Create the role separately. It must be a non-owner, non-superuser runtime login.
-- This script deliberately does not create credentials or grant role membership.
DO $$
DECLARE
    runtime_role_oid oid;
    table_owner_oid oid;
    schema_owner_oid oid;
    col record;
BEGIN
    SELECT oid INTO runtime_role_oid FROM pg_roles WHERE rolname = 'pinmarket_runtime';
    IF runtime_role_oid IS NULL THEN
        RAISE EXCEPTION 'Required role pinmarket_runtime does not exist';
    END IF;
    SELECT relowner INTO table_owner_oid
      FROM pg_class
     WHERE oid = 'public.stores_storelifecycleevent'::regclass;
    IF runtime_role_oid = table_owner_oid THEN
        RAISE EXCEPTION 'pinmarket_runtime must not own StoreLifecycleEvent';
    END IF;
    IF pg_has_role(runtime_role_oid, table_owner_oid, 'MEMBER') THEN
        RAISE EXCEPTION 'pinmarket_runtime must not be a member of the StoreLifecycleEvent table-owner role';
    END IF;
    IF EXISTS (
        SELECT 1 FROM pg_roles
         WHERE oid = runtime_role_oid
           AND (rolsuper OR rolcreaterole OR rolcreatedb OR rolreplication OR rolbypassrls)
    ) THEN
        RAISE EXCEPTION 'pinmarket_runtime has prohibited elevated role attributes';
    END IF;
    SELECT nspowner INTO schema_owner_oid FROM pg_namespace WHERE nspname = 'public';
    IF pg_has_role(runtime_role_oid, schema_owner_oid, 'MEMBER') THEN
        RAISE EXCEPTION 'pinmarket_runtime must not be a member of the public schema owner role';
    END IF;
    IF has_schema_privilege('pinmarket_runtime', 'public', 'CREATE') THEN
        RAISE EXCEPTION 'pinmarket_runtime must not have CREATE privilege on public schema';
    END IF;
END;
$$;

REVOKE ALL ON TABLE public.stores_storelifecycleevent FROM PUBLIC;
REVOKE ALL ON SEQUENCE public.stores_storelifecycleevent_id_seq FROM PUBLIC;
REVOKE ALL ON TABLE public.stores_storelifecycleevent FROM pinmarket_runtime;
REVOKE ALL ON SEQUENCE public.stores_storelifecycleevent_id_seq FROM pinmarket_runtime;

DO $$
DECLARE
    col record;
BEGIN
    FOR col IN
        SELECT attname
          FROM pg_attribute
         WHERE attrelid = 'public.stores_storelifecycleevent'::regclass
           AND attnum > 0
           AND NOT attisdropped
    LOOP
        EXECUTE format(
            'REVOKE UPDATE (%I) ON TABLE public.stores_storelifecycleevent FROM PUBLIC, pinmarket_runtime',
            col.attname
        );
    END LOOP;
END;
$$;

GRANT SELECT, INSERT ON TABLE public.stores_storelifecycleevent TO pinmarket_runtime;
GRANT UPDATE (store_id, actor_id)
    ON TABLE public.stores_storelifecycleevent TO pinmarket_runtime;
GRANT USAGE, SELECT ON SEQUENCE public.stores_storelifecycleevent_id_seq
    TO pinmarket_runtime;

DO $$
DECLARE
    forbidden_column_update boolean;
BEGIN
    SELECT EXISTS (
        SELECT 1
          FROM pg_attribute
         WHERE attrelid = 'public.stores_storelifecycleevent'::regclass
           AND attnum > 0
           AND NOT attisdropped
           AND attname NOT IN ('store_id', 'actor_id')
           AND has_column_privilege(
               'pinmarket_runtime',
               'public.stores_storelifecycleevent',
               attname,
               'UPDATE'
           )
    ) INTO forbidden_column_update;

    IF has_table_privilege('pinmarket_runtime', 'public.stores_storelifecycleevent', 'UPDATE')
       OR has_table_privilege('pinmarket_runtime', 'public.stores_storelifecycleevent', 'DELETE')
       OR has_table_privilege('pinmarket_runtime', 'public.stores_storelifecycleevent', 'TRUNCATE')
       OR has_table_privilege('pinmarket_runtime', 'public.stores_storelifecycleevent', 'TRIGGER')
       OR has_sequence_privilege('pinmarket_runtime', 'public.stores_storelifecycleevent_id_seq', 'UPDATE')
       OR forbidden_column_update
       OR NOT has_column_privilege('pinmarket_runtime', 'public.stores_storelifecycleevent', 'store_id', 'UPDATE')
       OR NOT has_column_privilege('pinmarket_runtime', 'public.stores_storelifecycleevent', 'actor_id', 'UPDATE') THEN
        RAISE EXCEPTION 'pinmarket_runtime still has a prohibited or missing event-table privilege';
    END IF;
END;
$$;
