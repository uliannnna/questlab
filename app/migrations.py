"""Additive 1.0 -> 1.1 migration. Keeps existing quests, steps and runs.

Run once at startup (the supplied deployment uses one app process).
For further/multi-worker upgrades use a managed migration tool.
"""
from sqlalchemy import inspect, text
from .database import Base


def upgrade_schema(engine):
    Base.metadata.create_all(engine)
    additions={'quests':['prologue','epilogue'],'steps':['reveal']}
    with engine.begin() as connection:
        for table,columns in additions.items():
            existing={column['name'] for column in inspect(connection).get_columns(table)}
            for column in columns:
                if column not in existing:
                    # Identifiers come only from the fixed mapping above, never from input.
                    connection.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} TEXT NOT NULL DEFAULT ''"))
