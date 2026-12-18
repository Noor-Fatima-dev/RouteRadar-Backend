"""Run once: python -m app.seed   (creates demo data so the frontend has something to show)."""


def seed_users() -> None:
    """1 admin, 2 drivers (Ali, Sara), 2 students. Print the demo passwords once, do not hard-code real ones."""
    pass


def seed_stops_and_routes() -> None:
    """The sample stops and 3 routes used in the frontend mock (Route A, B, C)."""
    pass


def seed_buses() -> None:
    """Bus 03, 07, 09 assigned to routes."""
    pass


def main() -> None:
    seed_users()
    seed_stops_and_routes()
    seed_buses()


if __name__ == "__main__":
    main()
