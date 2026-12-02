from db_utils.lakebase_conn import get_connection_pool


def main():
    with get_connection_pool(autocommit=True) as pool:
        with pool.connection() as conn:
            with conn.transaction(), conn.cursor() as cur:
                cur.execute("DROP TABLE IF EXISTS registry.codeset CASCADE;")
                cur.execute("DROP TABLE IF EXISTS registry.relationship CASCADE;")
                cur.execute("DROP TABLE IF EXISTS registry.lookup_table CASCADE;")
                cur.execute("DROP TABLE IF EXISTS registry.lookup_schema CASCADE;")
                cur.execute("DROP TABLE IF EXISTS reference.lkp_source_system CASCADE;")
                cur.execute("DROP TABLE IF EXISTS reference.hist_lkp_source_system CASCADE;")
                cur.execute("DROP TABLE IF EXISTS reference.lkp_situs_type CASCADE;")
                cur.execute("DROP TABLE IF EXISTS reference.hist_lkp_situs_type CASCADE;")
                cur.execute("DROP TABLE IF EXISTS reference.source_reference_map CASCADE;")
                print("Dropped all relations")


if __name__ == "__main__":
    main()
