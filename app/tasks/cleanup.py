from sqlalchemy.orm import Session


def delete_old_location_updates(db: Session) -> int:
    """Delete location_updates older than HISTORY_RETENTION_DAYS. Return the number of rows deleted."""
    pass


async def run_cleanup_loop() -> None:
    """Background loop started in main.py lifespan: call the function above about once an hour."""
    pass
