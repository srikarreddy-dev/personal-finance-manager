"""Initial PostgreSQL schema and append-only savings ledger."""
from alembic import op
from app.models import Base

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    Base.metadata.create_all(bind=op.get_bind())
    op.execute("""
        CREATE OR REPLACE FUNCTION prevent_goal_entry_mutation()
        RETURNS trigger AS $$
        BEGIN
            RAISE EXCEPTION 'goal_entries is append-only; UPDATE and DELETE are forbidden';
        END;
        $$ LANGUAGE plpgsql;
    """)
    op.execute("""
        CREATE TRIGGER trg_goal_entries_append_only
        BEFORE UPDATE OR DELETE ON goal_entries
        FOR EACH ROW EXECUTE FUNCTION prevent_goal_entry_mutation();
    """)


def downgrade():
    op.execute("DROP TRIGGER IF EXISTS trg_goal_entries_append_only ON goal_entries")
    op.execute("DROP FUNCTION IF EXISTS prevent_goal_entry_mutation()")
    Base.metadata.drop_all(bind=op.get_bind())
