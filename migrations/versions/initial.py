from pathlib import Path

from alembic import op

revision = "v1"
down_revision = None


def upgrade():
    for stmt in Path("schema.sql").read_text(encoding="utf8").split(";"):
        if stmt.strip():
            op.execute(stmt)


def downgrade():
    op.execute("DROP TABLE decisions, runs, projects, users")
