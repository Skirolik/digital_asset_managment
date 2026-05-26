import traceback
from flask import jsonify
from flask_jwt_extended import create_access_token
from werkzeug.security import generate_password_hash,check_password_hash
from datetime import timedelta
from app import db
from sqlalchemy import func
from app.user_management.models import User, Role, Module, Action, RolePermission, UserRole, Designation, \
    UserPermissionOverride, System, SystemModule
from app.user_management.socket import emit_create_role, emit_create_role_structure, emit_create_module, \
    emit_create_action, emit_delete_action, emit_create_user, emit_designation, emit_update_user


def login_users(data):
    try:
        email=data.get("email")
        password=data.get("password")


        if not email or not password:
            return jsonify({"message":"Email or password is incorrect"}),400

        user= User.query.filter_by(email=email,is_active=True).first()

        if not user:
            return jsonify({"message":"User does not exist"}),400

        if not check_password_hash(user.password_hash, password):
            return jsonify({"message":"Incorrect Password"}),401

        if not user.is_active:
            return jsonify({"message":"User is not active"}),401



        user_role = UserRole.query.filter_by(user_id=user.id).first()

        if not user_role:
            return jsonify({"message":"User role not found "}),400
        role= Role.query.get(user_role.role_id)
        permission_map={}

        role_permission=(
            db.session.query(RolePermission)
            .filter_by(role_id=role.id)
            .all()
        )

        for rp in role_permission:
            module = Module.query.get(rp.module_id)
            action=Action.query.get(rp.action_id)

            permission_map.setdefault(module.name,set()).add(action.name)

        overrides= UserPermissionOverride.query.filter_by(user_id=user.id).all()

        for override in overrides:
            module=Module.query.get(override.module_id)
            action=Action.query.get(override.action_id)

            permission_map.setdefault(module.name,set())

            if override.is_allowed:
                permission_map[module.name].add(action.name)
            else:
                permission_map[module.name].discard(action.name)

        final_permissions={}

        for module_name,actions in permission_map.items():
            if actions:
                final_permissions[module_name]=list(actions)

        module_names=list(final_permissions.keys())
        user_systems=[]

        if module_names:
            modules=Module.query.filter(Module.name.in_(module_names)).all()
            module_ids=[m.id for m in modules]

            system_modules=(
                db.session.query(SystemModule)
                .filter(SystemModule.module_id.in_(module_ids))
                .all()
            )

            system_ids=list(set([sm.system_id for sm in system_modules]))

            systems= System.query.filter(System.id.in_(system_ids)).all()

            user_systems=[
                {
                    "id":str(s.id),
                    "name":s.name,
                    "description":s.description,
                }
                for s in systems
            ]

        access_token= create_access_token(
            identity=str(user.id),
            additional_claims={"is_system_admin":user.is_system_admin},
            expires_delta=timedelta(days=1)
        )

        return jsonify({
            "access_token":access_token,
            "user":{
                "id":str(user.id),
                "name":user.name,
                "email":user.email,
                "phone_number":user.phone_number,
                "location":user.location,
                "designation":{
                    "id":str(user.designation_id) if user.designation else None,
                    "name":user.designation.name if user.designation else None,
                    "hierarchy_level":user.designation.hierarchy_level if user.designation else None,
                },
                "reporting_to_id":str(user.reporting_to_id) if user.reporting_to_id else None,
                "can_delegate":user.can_delegate,
                "required_delegate_approval":user.requires_delegate_approval,
                "is_system_admin":user.is_system_admin,

                "role":{
                    "id":str(role.id),
                    "name":role.name,
                },
                "permissions":final_permissions,
                "systems":user_systems,

            }
        }),200

    except Exception as e:
        db.session.rollback()
        print(e)
        traceback.print_exc()
        return jsonify({"message":str(e)}), 500

## Roles

def create_new_role(data):
    try:
        name= data.get("name")
        description= data.get("description")
        print('data',data)

        if not name:
            return jsonify({"message": "Name is required"}), 400

        existing= Role.query.filter(func.lower(Role.name)==func.lower(name)).first()

        if existing:
            return jsonify({"message": "Role already exists"}), 409

        role = Role(name=name,description=description)
        db.session.add(role)
        db.session.commit()
        emit_create_role()

        return jsonify({"id":str(role.id),"name":role.name,"description":role.description,"is_active":role.is_active}), 201
    except Exception as e:
        db.session.rollback()
        print(e)
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500

def get_all_roles():
    try:
        roles=Role.query.filter_by(is_active=True).all()
        data=[]
        for r in roles:
            data.append({
                "id": str(r.id),
                "name": r.name,
                "description": r.description,
                "is_active": r.is_active,
                "created_at": r.created_at,
            })
        return jsonify({"role":data}), 200
    except Exception as e:
        db.session.rollback()
        print(e)
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500

def assign_permissions_to_role(data):
    try:
        role_id = data.get("role_id")
        permissions = data.get("permissions")

        if not role_id or not permissions:
            return jsonify({
                "message": "role_id and permissions are required"
            }), 400

        if not isinstance(permissions, dict):
            return jsonify({
                "message": "permissions must be an object {module_id: [action_ids]}"
            }), 400

        role = Role.query.get(role_id)
        if not role:
            return jsonify({"message": "Role does not exist"}), 404

        created = []
        skipped = []

        for module_id, action_ids in permissions.items():

            module = Module.query.get(module_id)
            if not module:
                skipped.append({
                    "module_id": module_id,
                    "reason": "Module does not exist"
                })
                continue

            if not isinstance(action_ids, list) or len(action_ids) == 0:
                skipped.append({
                    "module_id": module_id,
                    "reason": "Invalid or empty action list"
                })
                continue

            for action_id in action_ids:
                action = Action.query.get(action_id)
                if not action:
                    skipped.append({
                        "module_id": module_id,
                        "action_id": action_id,
                        "reason": "Action does not exist"
                    })
                    continue

                existing = RolePermission.query.filter_by(
                    role_id=role_id,
                    module_id=module_id,
                    action_id=action_id
                ).first()

                if existing:
                    skipped.append({
                        "module_id": module_id,
                        "action_id": action_id,
                        "reason": "Permission already exists"
                    })
                    continue

                rp = RolePermission(
                    role_id=role_id,
                    module_id=module_id,
                    action_id=action_id
                )

                db.session.add(rp)
                created.append({
                    "module_id": module_id,
                    "action_id": action_id
                })

        db.session.commit()
        emit_create_role_structure()

        return jsonify({
            "role_id": str(role_id),
            "created": created,
            "skipped": skipped
        }), 201

    except Exception as e:
        db.session.rollback()
        print(e)
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500

def delete_role(data):
    try:
        role_id = data.get("role_id")
        role = Role.query.get(role_id)

        if not role:
            return jsonify({"message": "Role does not exist"}), 404
        assigned_users=UserRole.query.filter_by(role_id=role_id).first()

        if assigned_users:
            return jsonify({"message": "Cannot delete role. It is assigned to users"}), 400

        db.session.delete(role)
        db.session.commit()

        return jsonify({"message": "Role deleted successfully","role_id":str(role_id)}), 200
    except Exception as e:
        db.session.rollback()
        print(e)
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500

def get_permissions_for_role(data):
    try:
        role_id = data.get("role_id")

        if not role_id:
            return jsonify({"message": "Role id is required"}), 400
        role = Role.query.get(role_id)

        if not role:
            return jsonify({"message":"Role does not exist"}),404

        permissions = (
            db.session.query(Module.name, Action.name)
            .join(RolePermission, RolePermission.module_id == Module.id)
            .join(Action, RolePermission.action_id == Action.id)
            .filter(RolePermission.role_id == role_id)
            .all()
        )
        result={}

        for module_name, action_name in permissions:
            if module_name not in result:
                result[module_name] = []
            result[module_name].append(action_name)

        return jsonify({
            "role_id": str(role_id),
            "role_name": role.name,
            "permissions": result
        }),200
    except Exception as e:
        db.session.rollback()
        print(e)
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500

def get_all_role_permissions():
    try:
        rows=(
            db.session.query(
                Role.id,
                Role.name,
                Module.name,
                Action.name,
            )
            .join(RolePermission,RolePermission.role_id == Role.id)
            .join(Module,RolePermission.module_id == Module.id)
            .join(Action,RolePermission.action_id == Action.id)
            .all()
        )
        result={}

        for role_id,role_name,module_name,action_name in rows:
            rid=str(role_id)
            if rid not in result:
                result[rid]={
                    "role_id":rid,
                    "role_name":role_name,
                    "permissions":{}
                }
            if module_name not in result[rid]["permissions"]:
                result[rid]["permissions"][module_name] = []

            result[rid]["permissions"][module_name].append(action_name)
        return jsonify(list(result.values())),200

    except Exception as e:
        db.session.rollback()
        print(e)
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500


### Modules ###

def create_new_module(data):
    try:
        name=data.get("name")
        description=data.get("description")

        if not name:
            return jsonify({"message": "Name is required"}), 400

        existing= Module.query.filter(
            func.lower(Module.name) == func.lower(name)
        ).first()

        if existing:
            return jsonify({"message":"Module already exists"}), 400

        module= Module(name=name,description=description)
        db.session.add(module)
        db.session.commit()
        emit_create_module()
        return jsonify({
            "id":str(module.id),
            "name":module.name,
            "description":module.description,
            "is_active":module.is_active,
        }), 201
    except Exception as e:
        db.session.rollback()
        print(e)
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500

def get_all_modules():
    try:
        rows = (
            db.session.query(
                System.name.label("system_name"),
                System.id.label("system_id"),
                Module.id.label("module_id"),
                Module.name.label("module_name"),
                Module.description,
                Module.is_active,
                Module.created_at
            )
            .join(SystemModule, SystemModule.system_id == System.id)
            .join(Module, Module.id == SystemModule.module_id)
            .filter(System.is_active == True)
            .filter(Module.is_active == True)
            .order_by(System.name, Module.name)
            .all()
        )

        data = []

        system_map = {}

        for r in rows:
            sys_name = r.system_name

            if sys_name not in system_map:
                system_map[sys_name] = {
                    "system": sys_name,
                    "system_id": str(r.system_id),
                    "modules": []
                }

            system_map[sys_name]["modules"].append({
                "id": str(r.module_id),
                "name": r.module_name,
                "description": r.description,
                "is_active": r.is_active,
                "created_at": r.created_at
            })

        data = list(system_map.values())

        return jsonify({"data": data}), 200

    except Exception as e:
        db.session.rollback()
        print(e)
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500

def delete_module(data):
    try:
        module_id = data.get("module_id")

        if not module_id:
            return jsonify({"message": "module_id is required"}), 400

        module = Module.query.get(module_id)

        if not module:
            return jsonify({"message": "Module does not exist"}), 404

        # Check ACTIVE usage via roles assigned to users
        active_role_usage = (
            db.session.query(UserRole)
            .join(RolePermission, RolePermission.role_id == UserRole.role_id)
            .filter(RolePermission.module_id == module_id)
            .first()
        )

        #  Check ACTIVE usage via overrides
        active_override_usage = UserPermissionOverride.query.filter_by(
            module_id=module_id,
            is_allowed=True
        ).first()

        if active_role_usage or active_override_usage:
            return jsonify({
                "message": "Cannot delete module. It is actively assigned to users."
            }), 400

        # Safe to delete → clean all dependencies

        RolePermission.query.filter_by(module_id=module_id).delete()
        UserPermissionOverride.query.filter_by(module_id=module_id).delete()
        SystemModule.query.filter_by(module_id=module_id).delete()

        db.session.delete(module)
        db.session.commit()
        emit_create_module()

        return jsonify({
            "message": "Module deleted successfully",
            "module_id": str(module_id)
        }), 200

    except Exception as e:
        db.session.rollback()
        print(e)
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500


### Actions:

def create_new_action(data):
    try:
        name=data.get("name")
        description=data.get("description")

        if not name:
            return jsonify({"message": "Name is required"}), 400

        existing= Action.query.filter(
            func.lower(Action.name) == func.lower(name)
        ).first()

        if existing:
            return jsonify({"message":"Action already exists"}),409

        action = Action(name=name,description=description)
        db.session.add(action)
        db.session.commit()
        emit_create_action()
        return jsonify({
            "id":str(action.id),
            "name":action.name,
            "description":action.description,
            "is_active":action.is_active,
        }),201
    except Exception as e:
        db.session.rollback()
        print(e)
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500

def get_all_actions():
    try:
        actions=Action.query.filter_by(is_active=True).all()

        data=[]

        for m in actions:
            data.append({
                "id":str(m.id),
                "name":m.name,
                "description":m.description,
                "is_active":m.is_active,
                "created_at":m.created_at
            }
            )
        return jsonify({"actions":data}), 200
    except Exception as e:
        db.session.rollback()
        print(e)
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500

def delete_action(data):
    try:
        action_id = data.get("action_id")

        if not action_id:
            return jsonify({"message": "action_id is required"}), 400

        action = Action.query.get(action_id)

        if not action:
            return jsonify({"message": "Action does not exist"}), 404

        # Check active usage via roles
        active_role_usage = (
            db.session.query(UserRole)
            .join(RolePermission, RolePermission.role_id == UserRole.role_id)
            .join(User, User.id == UserRole.user_id)
            .filter(
                RolePermission.action_id == action_id,
                User.is_active == True
            )
            .first()
        )

        #  Check overrides
        active_override_usage = UserPermissionOverride.query.filter_by(
            action_id=action_id,
            is_allowed=True
        ).first()

        if active_role_usage or active_override_usage:
            return jsonify({
                "message": "Cannot delete action. It is actively assigned to users."
            }), 400

        #  Clean dependencies
        RolePermission.query.filter_by(action_id=action_id).delete()
        UserPermissionOverride.query.filter_by(action_id=action_id).delete()

        db.session.delete(action)
        db.session.commit()

        emit_delete_action()

        return jsonify({
            "message": "Action deleted successfully",
            "action_id": str(action_id)
        }), 200

    except Exception as e:
        db.session.rollback()
        print(e)
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500


## create user:

def create_user(data):
    try:
        print('data in create user',data)
        name=data.get("name")
        email=data.get("email")
        phone_number=data.get("phone_number")
        password_hash=data.get("password_hash")
        designation_id=data.get("designation_id")
        reporting_to_id=data.get("reporting_to_id")
        location=data.get("location")
        is_system_admin=data.get("is_system_admin")
        role_id = data.get("role_id")
        can_delegate=data.get("can_delegate",False)
        requires_delegate_approval=data.get("requires_delegate_approval",False)

        if not name or not email or not password_hash or not role_id:
            return jsonify({"message": "Name is required"}), 400

        existing_user = User.query.filter(func.lower(User.email) == func.lower(email)).first()
        if existing_user:
            return jsonify({"message": "Email already exists"}), 400

        role=Role.query.get(role_id)
        if not role:
            return jsonify({"message": "Role does not exist"}), 404

        if designation_id:
            designation=Designation.query.get(designation_id)
            if not designation:
                return jsonify({"message": "Designation does not exist"}), 404

        if reporting_to_id:
            manager=User.query.get(reporting_to_id)
            if not manager:
                return jsonify({"message": "Manager does not exist"}), 404
        hashed_password=generate_password_hash(password_hash)

        new_user=User(
            name=name,
            email=email,
            phone_number=phone_number,
            password_hash=hashed_password,
            designation_id=designation_id,
            reporting_to_id=reporting_to_id,
            location=location,
            is_system_admin=is_system_admin,
            is_active=True,
            can_delegate=can_delegate,
            requires_delegate_approval=requires_delegate_approval,
        )
        db.session.add(new_user)
        db.session.commit()

        user_role=UserRole(user_id=new_user.id,role_id=role_id)
        db.session.add(user_role)
        db.session.commit()
        emit_create_user()

        return jsonify({
            "id":str(new_user.id),
            "name":new_user.name,
            "email":new_user.email,
            "role_id":str(role_id),
            "is_active":new_user.is_active,
        }),201
    except Exception as e:
        db.session.rollback()
        print(e)
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500

# Get all usesrs

def get_all_users():
    try:
        users = (
            db.session.query(User)
            .outerjoin(UserRole, User.id == UserRole.user_id)
            .outerjoin(Role, Role.id == UserRole.role_id)
            .outerjoin(Designation, Designation.id == User.designation_id)
            .all()
        )

        result = []

        for user in users:

            role_name = user.role.role.name if user.role and user.role.role else None
            designation_name = user.designation.name if user.designation else None
            reporting_to_name = user.reporting_to.name if user.reporting_to else None

            result.append({
                "id": str(user.id),
                "name": user.name,
                "email": user.email,
                "phone_number": user.phone_number,
                "designation_id": str(user.designation_id) if user.designation_id else None,
                "designation_name": designation_name,
                "reporting_to_id": str(user.reporting_to_id) if user.reporting_to_id else None,
                "reporting_to_name": reporting_to_name,
                "location": user.location,
                "is_system_admin": user.is_system_admin,
                "is_active": user.is_active,
                "can_delegate": user.can_delegate,
                "requires_delegate_approval": user.requires_delegate_approval,
                "created_at": user.created_at,
                "role_id": str(user.role.role_id) if user.role else None,
                "role_name": role_name,
            })

        return jsonify({"users": result}), 200

    except Exception as e:
        db.session.rollback()
        print(e)
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500

def delete_user(data):
    try:
        user_id=data.get("user_id")

        if not user_id:
            return jsonify({"message": "User does not exist"}), 404
        user=User.query.get(user_id)

        if not user:
            return jsonify({"message": "User does not exist"}), 404

        if user.is_system_admin:
            return jsonify({
                "message":"Cannot deactive system admin"
            }),400

        subordinates= User.query.filter_by(reporting_to_id=user_id).first()

        if subordinates:
            return jsonify({
                "message":"Cannot deactive user. They have subordinates"
            }),400

        user.is_active=False

        db.session.commit()
        return jsonify({
            "message":"User deactivated successfully",
            "user_id":str(user.id),
        }),200
    except Exception as e:
        db.session.rollback()
        print(e)
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500


### Designation

def create_user_designation(data):
    try:
        name=data.get("name")
        hierarchy_level=data.get("hierarchy_level")

        if not name or hierarchy_level is None:
            return jsonify({"message":"Name is required"}), 400

        existing = Designation.query.filter(func.lower(Designation.name) == func.lower(name)).first()

        if existing:
            return jsonify({"message":"Designation already exists"}),400

        designation=Designation(
            name=name,
            hierarchy_level=hierarchy_level,
            is_active=True,
        )
        db.session.add(designation)
        db.session.commit()
        emit_designation()
        return jsonify({
            "id":str(designation.id),
            "name":designation.name,
            "hierarchy_level":designation.hierarchy_level,
            "is_active":designation.is_active,

        }),201
    except Exception as e:
        db.session.rollback()
        print(e)
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500

def get_all_designations():
    try:
        designations = Designation.query.filter_by(is_active=True) \
            .order_by(Designation.hierarchy_level.asc()) \
            .all()

        result=[]
        for d in designations:
            result.append({
                "id": str(d.id),
                "name": d.name,
                "hierarchy_level": d.hierarchy_level,
            })
        return jsonify({"designations": result}), 200
    except Exception as e:
        db.session.rollback()
        print(e)
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500


def edit_user(user_id, data):
    try:
        user = User.query.get(user_id)

        if not user:
            return jsonify({"message": "User not found"}), 404

        # -------------------------
        # BASIC FIELDS (SAFE PATCH)
        # -------------------------

        if "name" in data and data["name"] is not None:
            user.name = data["name"]

        if "email" in data and data["email"] is not None:
            existing = User.query.filter(
                func.lower(User.email) == func.lower(data["email"]),
                User.id != user_id
            ).first()

            if existing:
                return jsonify({"message": "Email already exists"}), 400

            user.email = data["email"]

        if "phone_number" in data and data["phone_number"] is not None:
            user.phone_number = data["phone_number"]

        if "location" in data and data["location"] is not None:
            user.location = data["location"]

        if "is_system_admin" in data:
            user.is_system_admin = bool(data["is_system_admin"])

        if "is_active" in data:
            user.is_active = bool(data["is_active"])

        # -------------------------
        # DESIGNATION UPDATE
        # -------------------------
        if "designation_id" in data and data["designation_id"] is not None:
            designation = Designation.query.get(data["designation_id"])
            if not designation:
                return jsonify({"message": "Designation does not exist"}), 404
            user.designation_id = data["designation_id"]

        # -------------------------
        # REPORTING MANAGER UPDATE
        # -------------------------

        # Update only if provided AND not None
        if "reporting_to_id" in data:
            if data["reporting_to_id"] is not None:

                if str(data["reporting_to_id"]) == str(user.id):
                    return jsonify({"message": "User cannot report to themselves"}), 400

                reporting_user = User.query.get(data["reporting_to_id"])
                if not reporting_user:
                    return jsonify({"message": "Reporting user not found"}), 404

                user.reporting_to_id = data["reporting_to_id"]

            # Explicit clear
            if data.get("clear_reporting_to") is True:
                user.reporting_to_id = None

        # -------------------------
        # DELEGATION FLAGS
        # -------------------------

        if "can_delegate" in data:
            user.can_delegate = bool(data["can_delegate"])

        if "requires_delegate_approval" in data:
            user.requires_delegate_approval = bool(data["requires_delegate_approval"])

        # -------------------------
        # ROLE UPDATE (ONE ROLE ONLY)
        # -------------------------

        if "role_id" in data and data["role_id"] is not None:

            role = Role.query.get(data["role_id"])
            if not role:
                return jsonify({"message": "Role does not exist"}), 404

            # Delete existing role assignment
            existing_role = UserRole.query.filter_by(user_id=user.id).first()
            if existing_role:
                db.session.delete(existing_role)
                db.session.flush()

            # Assign new role
            new_user_role = UserRole(
                user_id=user.id,
                role_id=data["role_id"]
            )
            db.session.add(new_user_role)

        db.session.commit()
        emit_update_user()

        return jsonify({
            "message": "User updated successfully",
            "user_id": str(user.id)
        }), 200

    except Exception as e:
        db.session.rollback()
        print(e)
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500


def get_users_for_document_task(data):
    try:
        module_name=data.get("module_name")
        action_name=data.get("action_name")

        if not module_name or not action_name:
            return jsonify({"message":"module_name and action_name required"}), 400

        users = (
            db.session.query(User.id, User.name)
            .join(UserRole, UserRole.user_id == User.id)
            .join(RolePermission, RolePermission.role_id == UserRole.role_id)
            .join(Module, Module.id == RolePermission.module_id)
            .join(Action, Action.id == RolePermission.action_id)
            .filter(
                Module.name == module_name,
                Action.name == action_name,
                User.is_active == True
            )
            .distinct()
            .all()
        )

        response= [
            {
                "user_id":str(user.id),
                "user_name":user.name,
            }
            for user in users
        ]
        return jsonify({"users":response}), 200
    except Exception as e:
        db.session.rollback()
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500


## Permission overrides:

def set_user_permission_override(data):
    try:
        user_id = data.get("user_id")
        module_name = data.get("module_name")
        action_name = data.get("action_name")
        is_allowed = data.get("is_allowed")

        if not user_id or not module_name or not action_name or is_allowed is None:
            return jsonify({
                "message": "user_id, module_name, action_name, is_allowed required"
            }), 400

        # -------------------------
        # FETCH ENTITIES
        # -------------------------
        user = User.query.get(user_id)
        if not user:
            return jsonify({"message": "User not found"}), 404

        module = Module.query.filter(
            func.lower(Module.name) == module_name.lower()
        ).first()
        if not module:
            return jsonify({"message": "Module not found"}), 404

        action = Action.query.filter(
            func.lower(Action.name) == action_name.lower()
        ).first()
        if not action:
            return jsonify({"message": "Action not found"}), 404

        # -------------------------
        # CHECK ROLE PERMISSION
        # -------------------------
        role_id = user.role.role_id if user.role else None

        role_permission = None
        if role_id:
            role_permission = RolePermission.query.filter_by(
                role_id=role_id,
                module_id=module.id,
                action_id=action.id
            ).first()

        role_allows = True if role_permission else False

        # -------------------------
        # FIND EXISTING OVERRIDE
        # -------------------------
        existing = UserPermissionOverride.query.filter_by(
            user_id=user_id,
            module_id=module.id,
            action_id=action.id
        ).first()

        # -------------------------
        # 🔥 CORE LOGIC
        # -------------------------

        # Case 1: SAME as role → REMOVE override
        if role_allows == is_allowed:
            if existing:
                db.session.delete(existing)
                db.session.commit()

            return jsonify({
                "message": "Override removed (same as role)"
            }), 200

        # Case 2: DIFFERENT → CREATE / UPDATE override
        if existing:
            existing.is_allowed = is_allowed
        else:
            override = UserPermissionOverride(
                user_id=user_id,
                module_id=module.id,
                action_id=action.id,
                is_allowed=is_allowed
            )
            db.session.add(override)

        db.session.commit()

        return jsonify({
            "message": "Override applied"
        }), 200

    except Exception as e:
        db.session.rollback()
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500

def get_user_overrides(data):
    try:
        user_id = data.get("user_id")

        if not user_id:
            return jsonify({"message": "user_id required"}), 400

        overrides = (
            db.session.query(
                Module.name,
                Action.name,
                UserPermissionOverride.is_allowed
            )
            .join(Module, Module.id == UserPermissionOverride.module_id)
            .join(Action, Action.id == UserPermissionOverride.action_id)
            .filter(UserPermissionOverride.user_id == user_id)
            .all()
        )

        result = {}

        for module_name, action_name, is_allowed in overrides:
            result.setdefault(module_name, [])
            result[module_name].append({
                "action": action_name,
                "is_allowed": is_allowed
            })

        return jsonify({
            "user_id": str(user_id),
            "overrides": result
        }), 200

    except Exception as e:
        db.session.rollback()
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500

def delete_user_override(data):
    try:
        user_id = data.get("user_id")
        module_name = data.get("module_name")
        action_name = data.get("action_name")

        if not user_id or not module_name or not action_name:
            return jsonify({
                "message": "user_id, module_name, action_name required"
            }), 400

        module = Module.query.filter(func.lower(Module.name) == module_name.lower()).first()
        if not module:
            return jsonify({"message": "Module not found"}), 404

        action = Action.query.filter(func.lower(Action.name) == action_name.lower()).first()
        if not action:
            return jsonify({"message": "Action not found"}), 404

        override = UserPermissionOverride.query.filter_by(
            user_id=user_id,
            module_id=module.id,
            action_id=action.id
        ).first()

        if not override:
            return jsonify({"message": "Override not found"}), 404

        db.session.delete(override)
        db.session.commit()

        return jsonify({
            "message": "Override removed (role permissions apply)"
        }), 200

    except Exception as e:
        db.session.rollback()
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500


