import uvicorn
from loguru import logger


def main():
    logger.info("Starting unified app...")
    import src.app  # noqa: F401

    from src.core.argparser import argparser

    args = argparser.parse_args()

    uvicorn.run(
        "src.app:app",
        host=args.host,
        port=args.port,
        log_level="info",
        access_log=False,
    )
    return


if __name__ == "__main__":
    main()
