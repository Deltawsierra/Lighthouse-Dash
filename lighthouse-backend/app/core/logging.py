import logging

# TODO: read logging setting from yaml config file.


def initilize_logging():
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s [%(name)s] %(levelname)s: %(message)s"
    )
