from db_utils.lakebase_conn import get_connection_pool
from db_utils.initialize import load_rdm_ddl_files


def main():
    with get_connection_pool(autocommit=True) as pool:
        with pool.connection() as conn:
            base_path = "db_seed/models"
            load_rdm_ddl_files(conn, base_path)


if __name__ == "__main__":
    main()
