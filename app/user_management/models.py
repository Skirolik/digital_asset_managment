import uuid
from app import db
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy import Column, String, ForeignKey, TIMESTAMP, Text, Boolean, Integer
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func


# -------------------------
# ACTIONS
# -------------------------
class Action(db.Model):
    __tablename__ = 'actions'
    __table_args__ = {'schema': 'users'}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(50), nullable=False, unique=True)
    description = Column(Text)

    is_active = Column(Boolean, default=True)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())


# -------------------------
# DESIGNATIONS
# -------------------------
class Designation(db.Model):
    __tablename__ = 'designations'
    __table_args__ = {'schema': 'users'}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(Text, nullable=False, unique=True)
    hierarchy_level = Column(Integer, nullable=False)

    is_active = Column(Boolean, default=True)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())

    users = relationship("User", back_populates="designation")


# -------------------------
# SYSTEMS
# -------------------------
class System(db.Model):
    __tablename__ = 'systems'
    __table_args__ = {'schema': 'users'}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), nullable=False, unique=True)
    description = Column(Text)

    is_active = Column(Boolean, default=True)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())

    system_modules = relationship(
        "SystemModule",
        back_populates="system",
        cascade="all, delete-orphan"
    )


# -------------------------
# MODULES
# -------------------------
class Module(db.Model):
    __tablename__ = 'modules'
    __table_args__ = {'schema': 'users'}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(50), nullable=False, unique=True)
    description = Column(Text)

    is_active = Column(Boolean, default=True)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())

    system_links = relationship("SystemModule", back_populates="module")
    permissions = relationship("RolePermission", back_populates="module")


# -------------------------
# SYSTEM MODULE MAPPING
# -------------------------
class SystemModule(db.Model):
    __tablename__ = 'system_modules'
    __table_args__ = (
        db.UniqueConstraint('system_id', 'module_id', name='uq_system_module'),
        {'schema': 'users'}
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    system_id = Column(UUID(as_uuid=True), ForeignKey('users.systems.id', ondelete='CASCADE'))
    module_id = Column(UUID(as_uuid=True), ForeignKey('users.modules.id', ondelete='CASCADE'))

    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())

    system = relationship("System", back_populates="system_modules")
    module = relationship("Module", back_populates="system_links")


# -------------------------
# ROLES
# -------------------------
class Role(db.Model):
    __tablename__ = 'roles'
    __table_args__ = {'schema': 'users'}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    name = Column(String(50), nullable=False, unique=True)
    description = Column(Text)

    is_active = Column(Boolean, default=True)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())

    user_roles = relationship(
        "UserRole",
        back_populates="role",
        cascade="all, delete-orphan"
    )

    permissions = relationship(
        "RolePermission",
        back_populates="role",
        cascade="all, delete-orphan"
    )


# -------------------------
# USERS
# -------------------------
class User(db.Model):
    __tablename__ = 'users'
    __table_args__ = {'schema': 'users'}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    name = Column(String(100), nullable=False)
    email = Column(String(255), nullable=False, unique=True)
    phone_number = Column(String(20))

    password_hash = Column(Text, nullable=False)

    designation_id = Column(UUID(as_uuid=True), ForeignKey('users.designations.id', ondelete='RESTRICT'))
    reporting_to_id = Column(UUID(as_uuid=True), ForeignKey('users.users.id', ondelete="SET NULL"))

    can_delegate = Column(Boolean, default=False)
    requires_delegate_approval = Column(Boolean, default=False)

    location = Column(String(100))

    is_system_admin = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)

    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())

    # relationships
    role = relationship(
        "UserRole",
        back_populates="user",
        cascade="all, delete-orphan",
        uselist=False
    )

    designation = relationship("Designation", back_populates="users")

    reporting_to = relationship(
        "User",
        remote_side=[id],
        backref="subordinates"
    )

    overrides = relationship(
        "UserPermissionOverride",
        back_populates="user",
        foreign_keys="UserPermissionOverride.user_id",
        cascade="all, delete-orphan"
    )

    # helper
    @property
    def role_id(self):
        return self.role.role_id if self.role else None


# -------------------------
# USER ROLE
# -------------------------
class UserRole(db.Model):
    __tablename__ = 'user_roles'
    __table_args__ = {'schema': 'users'}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    user_id = Column(UUID(as_uuid=True), ForeignKey('users.users.id', ondelete='CASCADE'), unique=True)
    role_id = Column(UUID(as_uuid=True), ForeignKey('users.roles.id', ondelete='CASCADE'))

    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())

    user = relationship("User", back_populates="role")
    role = relationship("Role", back_populates="user_roles")


# -------------------------
# ROLE PERMISSIONS
# -------------------------
class RolePermission(db.Model):
    __tablename__ = 'role_permissions'
    __table_args__ = (
        db.UniqueConstraint('role_id', 'module_id', 'action_id', name='uq_role_perm'),
        {'schema': 'users'}
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    role_id = Column(UUID(as_uuid=True), ForeignKey('users.roles.id', ondelete='CASCADE'))
    module_id = Column(UUID(as_uuid=True), ForeignKey('users.modules.id', ondelete='CASCADE'))
    action_id = Column(UUID(as_uuid=True), ForeignKey('users.actions.id', ondelete='CASCADE'))

    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())

    role = relationship("Role", back_populates="permissions")
    module = relationship("Module", back_populates="permissions")
    action = relationship("Action")


# -------------------------
# USER PERMISSION OVERRIDES
# -------------------------
class UserPermissionOverride(db.Model):
    __tablename__ = 'user_permission_overrides'
    __table_args__ = (
        db.UniqueConstraint('user_id', 'module_id', 'action_id', name='uq_user_override'),
        {'schema': 'users'}
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    user_id = Column(UUID(as_uuid=True), ForeignKey('users.users.id', ondelete='CASCADE'))
    module_id = Column(UUID(as_uuid=True), ForeignKey('users.modules.id', ondelete='CASCADE'))
    action_id = Column(UUID(as_uuid=True), ForeignKey('users.actions.id', ondelete='CASCADE'))

    is_allowed = Column(Boolean, nullable=False)

    granted_by = Column(UUID(as_uuid=True), ForeignKey('users.users.id', ondelete='CASCADE'))

    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())

    user = relationship(
        "User",
        back_populates="overrides",
        foreign_keys=[user_id]
    )
    module = relationship("Module")
    action = relationship("Action")
    granted_by_user = relationship("User", foreign_keys=[granted_by])