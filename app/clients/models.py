import uuid

from app import db
from datetime import datetime, timezone
from sqlalchemy.dialects.postgresql import UUID,JSONB
from sqlalchemy import Column, Text, Boolean, Integer, TIMESTAMP, ForeignKey, Numeric, BigInteger
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship



# =========================
# =========================
class Client(db.Model):
    __tablename__ = "clients"
    __table_args__ = {"schema": "clients"}

    id = Column(UUID(as_uuid=True), primary_key=True,default=uuid.uuid4)

    company_name = Column(Text, nullable=False)
    industry = Column(Text, nullable=True)
    location = Column(Text, nullable=True)

    client_type = Column(Text, nullable=False) #one_time,retianer
    status = Column(Text, nullable=False) # lead, active,inActive

    is_active = Column(Boolean, nullable=False,server_default="true")

    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    contacts = relationship("ClientContact", back_populates="client", cascade="all, delete-orphan")
    requirements = relationship("ClientRequirement", back_populates="client", cascade="all, delete-orphan")
    quotations = relationship("ClientQuotation", back_populates="client", cascade="all, delete-orphan")
    deals = relationship("Deal", back_populates="client", cascade="all, delete-orphan")
    jobs = relationship("Job", back_populates="client", cascade="all, delete-orphan")
    invoices = relationship("Invoice", back_populates="client", cascade="all, delete-orphan")
    comments = relationship("Comment", back_populates="client")
    files = relationship("File", back_populates="client")



# =========================
# CLIENT CONTACT
# =========================
class ClientContact(db.Model):
    __tablename__ = "client_contacts"
    __table_args__ = {"schema": "clients"}

    id = Column(UUID(as_uuid=True), primary_key=True,default=uuid.uuid4)

    client_id = Column(
        UUID(as_uuid=True),
        ForeignKey("clients.clients.id", ondelete="CASCADE"),
        nullable=False
    )

    name = Column(Text, nullable=False)
    email = Column(Text, nullable=True)
    phone = Column(Text, nullable=True)
    designation = Column(Text, nullable=True)

    is_primary = Column(Boolean, nullable=False,server_default="false")

    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)

    client = relationship("Client", back_populates="contacts")


# =========================
#  CLIENT REQUIREMENT
# =========================
class ClientRequirement(db.Model):

    __tablename__ = "client_requirements"

    __table_args__ = {"schema": "clients"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    client_id = Column(UUID(as_uuid=True), ForeignKey("clients.clients.id", ondelete="CASCADE"), nullable=False)
    title = Column(Text)
    description = Column(Text)
    version = Column(Integer, server_default="1")

    is_active = Column(Boolean, nullable=False, server_default="true")

    created_by = Column(UUID(as_uuid=True))

    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())

    client = relationship("Client", back_populates="requirements")
    quotations = relationship("ClientQuotation", back_populates="requirement")


# =========================
# 💰 CLIENT QUOTATION
# =========================
class ClientQuotation(db.Model):

    __tablename__ = "client_quotations"

    __table_args__ = {"schema": "clients"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    client_id = Column(UUID(as_uuid=True), ForeignKey("clients.clients.id", ondelete="CASCADE"), nullable=False)
    requirement_id = Column(UUID(as_uuid=True), ForeignKey("clients.client_requirements.id", ondelete="SET NULL"))
    total_cost = Column(Numeric(12, 2))
    advance_percent = Column(Numeric(5, 2))
    post_delivery_percent = Column(Numeric(5, 2))
    timeline_months = Column(Integer)

    #check:['draft','sent','negotiated','approved','rejected']
    status = Column(Text, nullable=False, server_default="draft")

    #check:['draft_internal','pending_internal_approval','approved_internal','rejected_internal']
    internal_status=Column(Text,nullable=False,server_default="draft_internal")

    # CHECK: ['one_time', 'retainer']
    billing_type = Column(Text, nullable=False, server_default="one_time")

    # CHECK: ['monthly', 'quarterly', 'yearly'] OR NULL
    billing_cycle = Column(Text)

    # CHECK: > 0 OR NULL
    cycle_count = Column(Integer)

    start_date = Column(TIMESTAMP(timezone=True))
    end_date = Column(TIMESTAMP(timezone=True))

    is_finalized = Column(Boolean, nullable=False, server_default="false")
    total_contract_value = Column(Numeric(12, 2))
    created_by = Column(UUID(as_uuid=True))
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    client = relationship("Client", back_populates="quotations")
    requirement = relationship("ClientRequirement", back_populates="quotations")
    history = relationship("QuotationHistory", back_populates="quotation", cascade="all, delete-orphan")
    jobs = relationship("Job", back_populates="quotation")


# =========================
# QUOTATION HISTORY
# =========================
class QuotationHistory(db.Model):
    __tablename__ = "quotation_history"
    __table_args__ = {"schema": "clients"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    quotation_id = Column(UUID(as_uuid=True), ForeignKey("clients.client_quotations.id", ondelete="CASCADE"), nullable=False)

    # CHECK: ['price_change', 'timeline_change', 'status_change', 'full_update']

    change_type = Column(Text)
    old_total_cost = Column(Numeric(12, 2))
    new_total_cost = Column(Numeric(12, 2))
    old_timeline = Column(Integer)
    new_timeline = Column(Integer)
    old_status = Column(Text)
    new_status = Column(Text)
    changed_by = Column(UUID(as_uuid=True))
    changed_at = Column(TIMESTAMP(timezone=True), server_default=func.now())

    quotation = relationship("ClientQuotation", back_populates="history")

class DealStage(db.Model):
    __tablename__ = "deal_stages"
    __table_args__ = {"schema": "clients"}

    id =Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    name=Column(Text, nullable=False)
    description = Column(Text, nullable=False)

    is_terminal=Column(Boolean,nullable=False,server_default="false")
    sequence_order= Column(Integer,nullable=False)

    is_active=Column(Boolean,nullable=False,server_default="true")
    created_at=Column(TIMESTAMP(timezone=True), server_default=func.now())

    deals = relationship("Deal", back_populates="stage")
    history = relationship("DealStageHistory", back_populates="stage")

class Deal(db.Model):

    __tablename__ = "deals"

    __table_args__ = {"schema": "clients"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    client_id = Column(
        UUID(as_uuid=True),
        ForeignKey("clients.clients.id", ondelete="CASCADE"),
        nullable=False
    )

    quotation_id = Column(
        UUID(as_uuid=True),
        ForeignKey("clients.client_quotations.id", ondelete="CASCADE"),
        nullable=False
    )

    name = Column(Text)
    current_stage_id = Column(
        UUID(as_uuid=True),
        ForeignKey("clients.deal_stages.id"),
        nullable=False
    )

    # NEGOTIATED VALUES (CURRENT TRUTH)
    total_cost = Column(Numeric(12, 2))
    advance_percent = Column(Numeric(5, 2))
    post_delivery_percent = Column(Numeric(5, 2))
    timeline_months = Column(Integer)

    # BILLING

    # CHECK: ['one_time', 'retainer']
    billing_type = Column(Text)

    # CHECK: ['monthly', 'quarterly', 'yearly'] OR NULL
    billing_cycle = Column(Text)

    # CHECK: > 0 OR NULL
    cycle_count = Column(Integer)

    # FLEXIBLE TERMS
    extra_terms = Column(JSONB)
    is_active = Column(Boolean, nullable=False, server_default="true")
    created_by = Column(UUID(as_uuid=True))
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now())

    # RELATIONSHIPS

    client = relationship("Client", back_populates="deals")
    stage = relationship("DealStage", back_populates="deals")
    history = relationship("DealStageHistory", back_populates="deal", cascade="all, delete-orphan")
    jobs = relationship("Job", back_populates="deal")

class DealStageHistory(db.Model):
    __tablename__ = "deal_stage_history"
    __table_args__ = {"schema": "clients"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    deal_id = Column(
        UUID(as_uuid=True),
        ForeignKey("clients.deals.id", ondelete="CASCADE"),
        nullable=False
    )

    stage_id = Column(
        UUID(as_uuid=True),
        ForeignKey("clients.deal_stages.id"),
        nullable=False
    )

    #  NEW: full negotiation snapshot
    negotiated_terms = Column(JSONB)

    notes = Column(Text)

    created_by = Column(
        UUID(as_uuid=True),
        ForeignKey("users.users.id", ondelete="SET NULL"),
        nullable=True
    )

    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())

    # RELATIONSHIPS
    deal = relationship("Deal", back_populates="history")
    stage = relationship("DealStage", back_populates="history")

class Job(db.Model):
    __tablename__ = "jobs"
    __table_args__ = {"schema": "clients"}

    id =Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    client_id=Column(UUID(as_uuid=True), ForeignKey("clients.clients.id", ondelete="CASCADE"), nullable=False)

    deal_id=Column(UUID(as_uuid=True),ForeignKey("clients.deals.id", ondelete="SET NULL"))
    quotation_id=Column(UUID(as_uuid=True),ForeignKey("clients.client_quotations.id", ondelete="SET NULL"))

    title=Column(Text,nullable=False)
    description=Column(Text)

    status=Column(Text, nullable=False, server_default="not_started")
    iteration_limit= Column(Integer,server_default="3")

    start_date=Column(TIMESTAMP(timezone=True))
    due_date=Column(TIMESTAMP(timezone=True))
    completed_at=Column(TIMESTAMP(timezone=True))

    is_iteration_limit_exceeded=Column(Boolean,server_default="false")

    is_active=Column(Boolean,nullable=False,server_default="true")

    created_by=Column(UUID(as_uuid=True),ForeignKey("users.users.id", ondelete="SET NULL"))

    created_at=Column(TIMESTAMP(timezone=True), server_default=func.now())
    updated_at=Column(TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now())

    client = relationship("Client", back_populates="jobs")
    deal = relationship("Deal", back_populates="jobs")
    quotation = relationship("ClientQuotation", back_populates="jobs")
    iterations = relationship("JobIteration", back_populates="job", cascade="all, delete-orphan")
    invoices = relationship("Invoice", back_populates="job")

class JobIteration(db.Model):
    __tablename__ = "job_iterations"
    __table_args__ = {"schema": "clients"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    job_id=Column(UUID(as_uuid=True), ForeignKey("clients.jobs.id", ondelete="CASCADE"), nullable=False)

    iteration_number=Column(Integer,nullable=False)

    notes=Column(Text)

    status=Column(Text,nullable=False,server_default="pending")

    is_active=Column(Boolean,nullable=False,server_default="true")

    created_by=Column(UUID(as_uuid=True),ForeignKey("users.users.id", ondelete="SET NULL"), nullable=False)

    created_at=Column(TIMESTAMP(timezone=True), server_default=func.now())

    job = relationship("Job", back_populates="iterations")

class Comment(db.Model):
    __tablename__ = "comments"
    __table_args__ = {"schema": "clients"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    client_id=Column(UUID(as_uuid=True),ForeignKey("clients.clients.id", ondelete="SET NULL"), nullable=True)

    entity_type=Column(Text, nullable=False)

    entity_id=Column(UUID(as_uuid=True),nullable=False)

    comment=Column(Text,nullable=False)

    created_by=Column(UUID(as_uuid=True),ForeignKey("users.users.id", ondelete="SET NULL"))
    created_at=Column(TIMESTAMP(timezone=True), server_default=func.now())
    is_active=Column(Boolean,server_default="true")

    deleted_at=Column(TIMESTAMP(timezone=True), server_default=func.now())
    deleted_by=Column(UUID(as_uuid=True),ForeignKey("users.users.id", ondelete="SET NULL"))

    client = relationship("Client", back_populates="comments")
    attachments = relationship("CommentAttachment", back_populates="comment", cascade="all, delete-orphan")

class CommentAttachment(db.Model):
    __tablename__ = "comment_attachments"
    __table_args__ = {"schema": "clients"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    comment_id=Column(UUID(as_uuid=True),ForeignKey("clients.comments.id", ondelete="CASCADE"), nullable=False)

    file_url=Column(Text,nullable=False)
    file_type=Column(Text)
    file_name=Column(Text)

    created_at=Column(TIMESTAMP(timezone=True), server_default=func.now())

    comment = relationship("Comment", back_populates="attachments")

class File(db.Model):
    __tablename__ = "files"
    __table_args__ = {"schema": "clients"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    client_id=Column(UUID(as_uuid=True),ForeignKey("clients.clients.id", ondelete="CASCADE"), nullable=False)

    entity_type=Column(Text, nullable=False)
    entity_id=Column(UUID(as_uuid=True),nullable=False)

    file_type=Column(Text,nullable=False)

    file_url=Column(Text,nullable=False)
    file_name=Column(Text)

    file_size=Column(BigInteger)
    mime_type=Column(Text)

    uploaded_at=Column(TIMESTAMP(timezone=True), server_default=func.now())

    is_active=Column(Boolean,server_default="true")

    visibility=Column(Text,server_default="internal")

    title=Column(Text)
    description=Column(Text)

    parent_file_id=Column(UUID(as_uuid=True),ForeignKey("clients.files.id", ondelete="CASCADE"), nullable=False)

    client = relationship("Client", back_populates="files")
    parent = relationship("File", remote_side=[id])


class Invoice(db.Model):
    __tablename__ = "invoices"
    __table_args__ = {"schema": "clients"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    client_id=Column(UUID(as_uuid=True),ForeignKey("clients.clients.id", ondelete="CASCADE"), nullable=False)

    job_id=Column(UUID(as_uuid=True),ForeignKey("clients.jobs.id", ondelete="SET NULL"), nullable=True)

    invoice_number=Column(Text)

    total_amount=Column(Numeric(12,2),nullable=False)

    issued_date=Column(TIMESTAMP(timezone=True), server_default=func.now())
    due_date=Column(TIMESTAMP(timezone=True))

    status=Column(Text,nullable=False,server_default="draft")

    notes=Column(Text)

    created_by=Column(UUID(as_uuid=True),ForeignKey("users.users.id", ondelete="SET NULL"))
    created_at=Column(TIMESTAMP(timezone=True), server_default=func.now())
    updated_at=Column(TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now())

    is_active=Column(Boolean,server_default="true")

    client = relationship("Client", back_populates="invoices")
    job = relationship(  # ✅ THIS WAS MISSING

        "Job",

        back_populates="invoices"

    )

    payments = relationship(
        "InvoicePayment",
        back_populates="invoice",
        cascade="all, delete-orphan"
    )

class InvoicePayment(db.Model):
    __tablename__ = "invoice_payments"
    __table_args__ = {"schema": "clients"}

    id =Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    invoice_id=Column(UUID(as_uuid=True),ForeignKey("clients.invoices.id", ondelete="CASCADE"), nullable=False)

    amount=Column(Numeric(12,2),nullable=False)

    payment_date=Column(TIMESTAMP(timezone=True), server_default=func.now())
    payment_mode=Column(Text)

    reference_number=Column(Text)

    notes=Column(Text)

    created_by=Column(UUID(as_uuid=True),ForeignKey("users.users.id", ondelete="SET NULL"))
    created_at=Column(TIMESTAMP(timezone=True), server_default=func.now())

    invoice = relationship(
        "Invoice",
        back_populates="payments"
    )


