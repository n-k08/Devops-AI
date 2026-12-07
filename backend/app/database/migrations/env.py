from alembic import context

from app.database.models import Base
from app.database.session import get_engine

target_metadata = Base.metadata


def run_migrations():
    with get_engine().connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()


run_migrations()
