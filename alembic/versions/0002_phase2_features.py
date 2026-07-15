"""Phase 2 reservations, notifications, recommendations."""

from alembic import op
import sqlalchemy as sa


revision = "0002_phase2_features"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("book_copies", recreate="always") as batch_op:
        batch_op.alter_column(
            "status",
            existing_type=sa.Enum("AVAILABLE", "BORROWED", "DAMAGED", name="bookcopystatus"),
            type_=sa.Enum("AVAILABLE", "BORROWED", "ON_HOLD", "DAMAGED", name="bookcopystatus"),
            existing_nullable=False,
        )

    op.create_table(
        "reservations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("member_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("book_id", sa.Integer(), sa.ForeignKey("books.id"), nullable=False),
        sa.Column("status", sa.Enum("PENDING", "FULFILLED", "EXPIRED", "CANCELLED", name="reservationstatus"), nullable=False),
        sa.Column("queue_position", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fulfilled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("hold_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("notified_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_reservations_member_id", "reservations", ["member_id"], unique=False)
    op.create_index("ix_reservations_book_id", "reservations", ["book_id"], unique=False)

    op.create_table(
        "notifications",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("member_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("type", sa.Enum("DUE_SOON", "OVERDUE", "RESERVATION_READY", name="notificationtype"), nullable=False),
        sa.Column("reference_id", sa.Integer(), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("read", sa.Boolean(), nullable=False),
    )
    op.create_index("ix_notifications_member_id", "notifications", ["member_id"], unique=False)
    op.execute(
        "CREATE UNIQUE INDEX uq_notifications_member_type_reference_day "
        "ON notifications (member_id, type, reference_id, date(sent_at))"
    )

    op.create_table(
        "book_ratings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("book_id", sa.Integer(), sa.ForeignKey("books.id"), nullable=False),
        sa.Column("member_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("rating", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_book_ratings_book_id", "book_ratings", ["book_id"], unique=False)
    op.create_index("ix_book_ratings_member_id", "book_ratings", ["member_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_book_ratings_member_id", table_name="book_ratings")
    op.drop_index("ix_book_ratings_book_id", table_name="book_ratings")
    op.drop_table("book_ratings")
    op.drop_index("uq_notifications_member_type_reference_day", table_name="notifications")
    op.drop_index("ix_notifications_member_id", table_name="notifications")
    op.drop_table("notifications")
    op.drop_index("ix_reservations_book_id", table_name="reservations")
    op.drop_index("ix_reservations_member_id", table_name="reservations")
    op.drop_table("reservations")
    with op.batch_alter_table("book_copies", recreate="always") as batch_op:
        batch_op.alter_column(
            "status",
            existing_type=sa.Enum("AVAILABLE", "BORROWED", "ON_HOLD", "DAMAGED", name="bookcopystatus"),
            type_=sa.Enum("AVAILABLE", "BORROWED", "DAMAGED", name="bookcopystatus"),
            existing_nullable=False,
        )
