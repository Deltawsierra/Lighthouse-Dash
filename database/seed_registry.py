from db_utils.registry import apply_registry_docs


def main():
    seed_data_registry_files = "db_seed/registry/lookup_tables.rdm.yaml"
    apply_registry_docs(seed_data_registry_files)


if __name__ == "__main__":
    main()
