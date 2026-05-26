import uuid
from app import db

from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy import Column, Text, Boolean, TIMESTAMP, ForeignKey, CheckConstraint
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship, backref


# =========================
# ASSIGNMENTS
# =========================
class Assignment(db.Model):
    __tablename__ = "assignments"
    __table_args__ = {"schema": "assignments"},


    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.users.id", ondelete="CASCADE"),
        nullable=True
    )

    entity_type = Column(Text, nullable=False)
    entity_id = Column(UUID(as_uuid=True), nullable=False)

    role = Column(Text, nullable=True) ## owner, contributor and reviewer

    is_active = Column(Boolean, default=True, nullable=False)

    assigned_at = Column(
        TIMESTAMP(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    assigned_by = Column(
        UUID(as_uuid=True),
        ForeignKey("users.users.id", ondelete="SET NULL"),
        nullable=True
    )

    user = relationship(
        "User",
        foreign_keys=[user_id],
        backref="assignments"
    )

    assigned_by_user = relationship(
        "User",
        foreign_keys=[assigned_by]
    )

    history = relationship(
        "AssignmentHistory",
        back_populates="assignment",
        cascade="all, delete-orphan"
    )


# =========================
# ASSIGNMENT HISTORY
# =========================
class AssignmentHistory(db.Model):
    __tablename__ = "assignment_history"
    __table_args__ = (
        CheckConstraint(
            "action_type IN ('assigned','unassigned','reassigned')"
        ),
        {"schema": "assignments"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    assignment_id = Column(
        UUID(as_uuid=True),
        ForeignKey("assignments.assignments.id", ondelete="CASCADE"),
        nullable=False
    )

    action_type = Column(Text, nullable=False)

    old_user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.users.id", ondelete="SET NULL"),
        nullable=True
    )

    new_user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.users.id", ondelete="SET NULL"),
        nullable=True
    )

    changed_by = Column(
        UUID(as_uuid=True),
        ForeignKey("users.users.id", ondelete="SET NULL"),
        nullable=True
    )

    changed_at = Column(
        TIMESTAMP(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    assignment = relationship(
        "Assignment",
        back_populates="history"
    )

    old_user = relationship("User", foreign_keys=[old_user_id])
    new_user = relationship("User", foreign_keys=[new_user_id])
    changed_by_user = relationship("User", foreign_keys=[changed_by])


# =========================
# ACTIVITY LOG
# =========================
class ActivityLog(db.Model):
    __tablename__ = "activity_log"
    __table_args__ = {"schema": "assignments"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    entity_type = Column(Text, nullable=False)
    entity_id = Column(UUID(as_uuid=True), nullable=False)

    # ✅ FIXED: matches DB
    activity_type = Column(Text, nullable=False) ## task,job,iteration, deal

    description = Column(Text, nullable=True)

    performed_by = Column(
        UUID(as_uuid=True),
        ForeignKey("users.users.id", ondelete="SET NULL"),
        nullable=True
    )

    created_at = Column(
        TIMESTAMP(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    performer = relationship("User", foreign_keys=[performed_by])


class Task(db.Model):
    __tablename__ = "tasks"
    __table_args__ = {"schema": "assignments"}

    id =Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    entity_type=Column(Text, nullable=False)
    entity_id = Column(UUID(as_uuid=True), nullable=False)

    title=Column(Text,nullable=False)
    description = Column(Text)

    status= Column(Text,nullable=False,server_default="pending")
    priority= Column(Text,nullable=False,server_default="medium")

    start_date=Column(TIMESTAMP(timezone=True))
    due_date=Column(TIMESTAMP(timezone=True))

    completed_at=Column(TIMESTAMP(timezone=True),nullable=True)

    is_active=Column(Boolean,server_default="true")

    created_by=Column(UUID(as_uuid=True),ForeignKey("users.users.id", ondelete="SET NULL"),nullable=True)

    created_at=Column(TIMESTAMP(timezone=True),server_default=func.now())

    updated_at=Column(TIMESTAMP(timezone=True),server_default=func.now(),onupdate=func.now())

    parent_task_id=Column(UUID(as_uuid=True),ForeignKey("assignments.tasks.id", ondelete="CASCADE"))

    creator = relationship("User", foreign_keys=[created_by])

    assignments = relationship(
        "Assignment",
        primaryjoin="and_(Task.id==foreign(Assignment.entity_id), "
                    "Assignment.entity_type=='task')",
        viewonly=True
    )

    children = relationship(
        "Task",
        backref=backref("parent", remote_side=[id]),
        cascade="all, delete-orphan",
        single_parent=True
    )

    timeline = relationship(
        "Timeline",
        primaryjoin="and_(Task.id==foreign(Timeline.entity_id), "

                    "Timeline.entity_type=='task')",
        viewonly=True,
        uselist=False
    )



# =========================
# TIMELINE
# =========================
class Timeline(db.Model):
    __tablename__ = "timeline"
    __table_args__ = {"schema": "assignments"}


    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    entity_type = Column(Text, nullable=False)
    entity_id = Column(UUID(as_uuid=True), nullable=False)

    title = Column(Text, nullable=True)
    description = Column(Text, nullable=True)

    start_date = Column(TIMESTAMP(timezone=True), nullable=True)

    due_date = Column(
        TIMESTAMP(timezone=True),
        nullable=False
    )

    priority = Column(Text, default="medium", nullable=False)
    status = Column(Text, default="pending", nullable=False)

    created_by = Column(
        UUID(as_uuid=True),
        ForeignKey("users.users.id", ondelete="SET NULL"),
        nullable=True
    )

    created_at = Column(
        TIMESTAMP(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    completed_at = Column(TIMESTAMP(timezone=True), nullable=True)

    creator = relationship("User", foreign_keys=[created_by])