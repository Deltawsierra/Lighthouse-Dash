import pandas as pd
from dotenv import load_dotenv
from db_utils.lakebase_conn import get_connection_pool
from db_utils.load_tables import upload_source_reference_map, upload_lookup_table

load_dotenv()


# TODO: Update schema names
def main():
    with get_connection_pool(autocommit=True) as pool:
        with pool.connection() as conn:
            base_path = "db_seed/data"

            # Load mapping tables
            print("Uploading Source Reference Map data")
            csv_path = f"{base_path}/map_tables/srm_seed_data.csv"
            srm_df = pd.read_csv(csv_path)
            upload_source_reference_map(
                srm_df, conn, schema="reference", table="source_reference_map", truncate=True
            )

            # Load lookup tables
            print("Uploading source system lookup data")
            csv_path = f"{base_path}/lookup_tables/lkp_source_system_seed_data.csv"
            source_system_df = pd.read_csv(csv_path)
            upload_lookup_table(
                source_system_df,
                conn,
                schema="reference",
                table="lkp_source_system",
                primary_code="source_system_cd",
                primary_decode="source_system_name",
                truncate=True,
                load_history=True,
            )

            print("Uploading situs type lookup data")
            csv_path = f"{base_path}/lookup_tables/lkp_situs_type_seed_data.csv"
            situs_type_df = pd.read_csv(csv_path)
            upload_lookup_table(
                situs_type_df,
                conn,
                schema="reference",
                table="lkp_situs_type",
                primary_code="situs_type_cd",
                primary_decode="situs_type_name",
                truncate=True,
                load_history=True,
            )


if __name__ == "__main__":
    main()
