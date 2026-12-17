"""Run the local API using validated loopback settings."""

from .core.config import load_dotenv
from .core.settings import get_settings


def main() -> None:
    import uvicorn

    load_dotenv()
    settings = get_settings()
    uvicorn.run("main:app", host=settings.host, port=settings.port)


if __name__ == "__main__":
    main()
