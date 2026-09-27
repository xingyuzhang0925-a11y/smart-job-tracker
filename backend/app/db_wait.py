import time

from sqlalchemy.exc import OperationalError

from app.database import Base, engine
from app import models  # noqa: F401


def wait_for_db(retries: int = 40) -> None:
    last = None
    for _ in range(retries):
        try:
            Base.metadata.create_all(bind=engine)
            return
        except OperationalError as exc:
            last = exc
            time.sleep(2)
    raise last
