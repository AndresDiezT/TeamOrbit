import logging
from pathlib import Path

LOGGER_FOLDER = Path("/app/logs")
LOGGER_FOLDER.mkdir(parents=True, exist_ok=True)

# Configure the logger
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.FileHandler(f"{LOGGER_FOLDER}/app.log"),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger("teamorbit")

def get_logger(name: str = None):
    """Get a logger instance by name"""
    return logging.getLogger(name or "teamorbit")