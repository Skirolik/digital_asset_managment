import uuid
from datetime import datetime, timezone
from app import db
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy import Column, Text, Boolean, Integer, TIMESTAMP, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func


class Notification(db.Model):
    __tablename__ = "notifications"
    __table_args__ = {"schema": "notifications"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    entity_type = Column(Text, nullable=False)
    entity_id = Column(UUID(as_uuid=True), nullable=False)

    activity_log_id = Column(
        UUID(as_uuid=True),
        ForeignKey("assignments.activity_log.id", ondelete="SET NULL"),
        nullable=True
    )

    title = Column(Text, nullable=False)
    message = Column(Text)

    visibility_type = Column(Integer, nullable=False)
    # 0->All
    # 1->Higher_hierarchy
    # 2->Assigned_users
    # 3->Both

    created_by = Column(
        UUID(as_uuid=True),
        ForeignKey("users.users.id", ondelete="SET NULL"),
        nullable=True
    )
    is_active = Column(
        Boolean,
        server_default="true"
    )
    created_at = Column(
        TIMESTAMP(timezone=True),
        server_default=func.now(),
        nullable=False
    )
    #  Relationships
    activity = relationship("ActivityLog")
    creator = relationship("User", foreign_keys=[created_by])
    user_states = relationship(
        "NotificationUserState",
        back_populates="notification",
        cascade="all, delete-orphan"
    )


class NotificationUserState(db.Model):
    __tablename__ = "notification_user_state"
    __table_args__ = (
        UniqueConstraint("notification_id", "user_id"),
        {"schema": "notifications"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    notification_id = Column(
        UUID(as_uuid=True),
        ForeignKey("notifications.notifications.id", ondelete="CASCADE"),
        nullable=False
    )

    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.users.id", ondelete="CASCADE"),
        nullable=False
    )

    is_read = Column(Boolean, server_default="false")
    read_at = Column(TIMESTAMP(timezone=True))

    #  Relationships
    notification = relationship("Notification", back_populates="user_states")
    user = relationship("User")