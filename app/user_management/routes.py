from flask import Blueprint,request,jsonify

from app.user_management.controller import login_users, create_new_role, get_all_roles, assign_permissions_to_role, \
    delete_role, get_permissions_for_role, get_all_role_permissions, create_new_module, get_all_modules, delete_module, \
    create_new_action, get_all_actions, delete_action, create_user, get_all_users, delete_user, create_user_designation, \
    get_all_designations, edit_user, get_users_for_document_task, set_user_permission_override, get_user_overrides, \
    delete_user_override

user_bp=Blueprint("user_bp",__name__,url_prefix='/api/user')

@user_bp.route('/login',methods=['POST'])
def login():
    data=request.get_json()

    return login_users(data)

@user_bp.route("/create_roles",methods=['POST'])
def create_roles():
    data=request.get_json()
    return create_new_role(data)

@user_bp.route("/role_data",methods=['POST'])
def role_data():
    return get_all_roles()

@user_bp.route("/role_permission",methods=["POST"])
def role_permission():
    data=request.get_json()
    print('data in role_permission;',data)
    return assign_permissions_to_role(data)

@user_bp.route("/delete_role",methods=["POST"])
def delete_role_route():
    data=request.get_json()
    return delete_role(data)

@user_bp.route('/permission_role',methods=["POST"])
def permission_role_route():
    data=request.get_json()
    return get_permissions_for_role(data)

@user_bp.route("/all_role_permissions",methods=["POST"])
def all_role_permissions_route():
    return get_all_role_permissions()

@user_bp.route("/create_module",methods=["POST"])
def create_module():
    data=request.get_json()
    return create_new_module(data)

@user_bp.route("/module_data",methods=["POST"])
def module_data():
    return get_all_modules()

@user_bp.route("/module_delete",methods=["POST"])
def module_delete():
    data=request.get_json()
    return delete_module(data)

#actions
@user_bp.route("/create_actions",methods=["POST"])
def create_actions():
    data=request.get_json()
    return create_new_action(data)

@user_bp.route("/action_data",methods=["POST"])
def action_data():
    return get_all_actions()

@user_bp.route('/action_delete',methods=["POST"])
def action_delete():
    data=request.get_json()
    return delete_action(data)

## users
@user_bp.route("/create_user",methods=["POST"])
def user():
    data=request.get_json()
    return create_user(data)

@user_bp.route("get_users",methods=["POST"])
def user_data():
    return get_all_users()

@user_bp.route("/delete_user",methods=["POST"])
def delete_user_route():
    data=request.get_json()
    return delete_user(data)

@user_bp.route("/create_designation",methods=["POST"])
def create_designation():
    data=request.get_json()
    return create_user_designation(data)

@user_bp.route("/get_designations",methods=["POST"])
def get_designations():
    return get_all_designations()

@user_bp.route("/edit_user", methods=["POST"])
def edit_existing_user():
    data = request.get_json()

    user_id = data.get("user_id")

    if not user_id:
        return jsonify({"message": "User ID is required"}), 400

    return edit_user(user_id, data)

@user_bp.route("/user_filter",methods=["POST"])
def user_filter():
    data=request.get_json()
    print('data in user_filter;',data)
    return get_users_for_document_task(data)


@user_bp.route("/set_user_permission_override", methods=["POST"])
def set_user_permission_override_route():
    data = request.get_json()
    print('data in set_user_permission_override;',data)
    return set_user_permission_override(data)


@user_bp.route("/get_user_overrides", methods=["POST"])
def get_user_overrides_route():
    data = request.get_json()
    return get_user_overrides(data)

@user_bp.route("/delete_user_override", methods=["POST"])
def delete_user_override_route():
    data = request.get_json()
    return delete_user_override(data)



