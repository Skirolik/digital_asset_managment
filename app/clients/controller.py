import traceback
from flask import jsonify
from sqlalchemy import and_, exists, or_

from app import db
from app.assignment.models import Task, Assignment, Timeline
from app.clients.models import Client, ClientContact, ClientRequirement, ClientQuotation
from app.clients.socket import emit_create_lead_generated, emit_quotation_created
from app.functions.functions import create_task,  create_activity_log, create_notification
from app.functions.socket import emit_task, emit_activity_log_created
from app.notification.socket import emit_notification


def create_client(data):
    try:
        print('data ',data)
        client_data = data.get("client")
        contacts_data = data.get("contacts", [])
        requirement_data = data.get("requirement")
        current_user_id = data.get("user_id")

        if not client_data:
            raise ValueError("Client data required")

        if not contacts_data:
            raise ValueError("At least one contact required")

        # -------------------------
        # 1. Create Client
        # -------------------------

        client = Client(
            company_name=client_data.get("company_name"),
            location=client_data.get("location"),
            industry=client_data.get("industry"),
            client_type=client_data.get("client_type"),
            status="lead",
            is_active=True,

        )

        db.session.add(client)
        db.session.flush()  # get client.id

        # -------------------------
        # 2. Create Contacts
        # -------------------------
        contacts = []

        for c in contacts_data:
            contact = ClientContact(
                client_id=client.id,
                name=c.get("name"),
                email=c.get("email"),
                phone=c.get("phone"),
                designation=c.get("designation"),
                is_primary=c.get("is_primary", False)
            )
            contacts.append(contact)

        db.session.add_all(contacts)

        # -------------------------
        # 3. Optional Requirement
        # -------------------------
        requirement = None

        if requirement_data:
            requirement = ClientRequirement(
                client_id=client.id,
                title=requirement_data.get("title"),
                description=requirement_data.get("description"),
                version=1,
                created_by=current_user_id
            )

            db.session.add(requirement)


        #Create task
        task = create_task(
            entity_type="client",
            entity_id=client.id,
            title="Prepare Quotation",
            description="Create and send quotation for client requirement",
            created_by=current_user_id,
            priority="high",
            status="pending"
        )

        activity=create_activity_log(
            entity_type="task",
            entity_id=task.id,
            activity_type="task_created",
            description="Quotation task created (unassigned)",
            performed_by=current_user_id,
        )

        create_notification(
            title="New Task Created",
            message=f"Quotation task created for {client.company_name}",
            entity_type="task",
            entity_id=task.id,
            activity_log_id=activity.id,
            visibility_type=1,
        )


        db.session.commit()
        emit_create_lead_generated()
        emit_task()
        emit_activity_log_created()
        emit_notification()


        return jsonify({
            "client_id": str(client.id),
            "requirement_id": str(requirement.id) if requirement else None
        }),200

    except Exception as e:
        db.session.rollback()
        print(e)
        traceback.print_exc()
        return jsonify({"error": str(e)}),500


# get clietn for creating quotation:







def get_quotation_work_queue(data):
    try:
        user_id = data.get("user_id")
        hierarchy_level = data.get("hierarchy_level")

        # -------------------------
        # Subquery: quotation exists
        # -------------------------
        quotation_exists = db.session.query(ClientQuotation.id).filter(
            ClientQuotation.client_id == Task.entity_id
        ).exists()

        # -------------------------
        # Main Query
        # -------------------------
        query = db.session.query(
            Task,
            Assignment,
            Timeline,
            Client,
            ClientRequirement
        ).join(
            Assignment,
            and_(
                Assignment.entity_id == Task.id,
                Assignment.entity_type == "task",
                Assignment.is_active == True
            )
        ).join(
            Client,
            Task.entity_id == Client.id
        ).outerjoin(
            Timeline,
            and_(
                Timeline.entity_id == Task.id,
                Timeline.entity_type == "task"
            )
        ).outerjoin(
            ClientRequirement,
            ClientRequirement.client_id == Client.id
        ).filter(
            Task.is_active == True,
            Task.entity_type == "client",

            # only clients WITHOUT quotation
            ~quotation_exists
        )

        # -------------------------
        # Permission logic
        # -------------------------
        if hierarchy_level > 2:
            if not user_id:
                return jsonify({"message": "user_id required"}), 400

            query = query.filter(Assignment.user_id == user_id)

        # 🔥 IMPORTANT → latest requirement first
        query = query.order_by(ClientRequirement.created_at.desc())

        rows = query.all()

        result = []
        seen_tasks = set()

        for task, assignment, timeline, client, requirement in rows:
            tid = str(task.id)

            if tid in seen_tasks:
                continue

            seen_tasks.add(tid)

            result.append({
                "task_id": tid,

                "client": {
                    "client_id": str(client.id),
                    "company_name": client.company_name,
                    "industry": client.industry,
                    "location": client.location,
                },

                # 🔥 NEW BLOCK
                "requirement": {
                    "requirement_id": str(requirement.id) if requirement else None,
                    "title": requirement.title if requirement else None,
                    "description": requirement.description if requirement else None,
                } if requirement else None,

                "task": {
                    "title": task.title,
                    "description": task.description,
                    "status": task.status,
                    "priority": task.priority,
                },

                "timeline": {
                    "start_date": timeline.start_date if timeline else None,
                    "due_date": timeline.due_date if timeline else None,
                    "status": timeline.status if timeline else None,
                } if timeline else None,
            })

        return jsonify({"result": result}), 200

    except Exception as e:
        db.session.rollback()
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


def create_quotation(data):
    try:
        client_id=data.get("client_id")
        requirement_id= data.get("requirement_id")
        created_by=data.get("user_id")
        task_id=data.get("task_id")

        total_cost=data.get("total_cost")
        advance_percent=data.get("advance_percent")
        post_delivery_percent=data.get("post_delivery_percent")
        timeline_months=data.get("timeline_months")

        billing_type=data.get("billing_type")
        billing_cycle=data.get("billing_cycle")
        cycle_count=data.get("cycle_count")

        start_date=data.get("start_date")
        end_date=data.get("end_date")

        if not task_id or not client_id:
            return jsonify({"error":"task_id and client_id required"}), 400

        task= Task.query.get(task_id)

        if not task:
            return jsonify({"error":"task not found"}), 404

        if task.entity_type !="client":
            return jsonify({"error":"task type not supported"}), 400

        if str(task.entity_id) != str(client_id):
            return jsonify({"error":"Task does not belong to this client"}), 400

        existing = ClientQuotation.query.filter_by(
            client_id=client_id,
        ).first()

        if existing:
            return jsonify({"error":"Client with this id already exists"}), 400

        quotation= ClientQuotation(
            client_id=client_id,
            requirement_id=requirement_id,

            total_cost=total_cost,
            advance_percent=advance_percent,
            post_delivery_percent=post_delivery_percent,
            timeline_months=timeline_months,

            billing_type=billing_type,
            billing_cycle=billing_cycle,
            cycle_count=cycle_count,

            start_date=start_date,
            end_date=end_date,

            status="draft",
            internal_status="draft_internal",
            created_by=created_by
        )

        db.session.add(quotation)

        task.status = "in_progress"

        db.session.flush()

        activity=create_activity_log(
            entity_type="quotation",
            entity_id=quotation.id,
            activity_type="quotation_created",
            description="Quotation draft created from task",
            performed_by=created_by,
        )

        create_notification(
            title="Quotation draft created",
            message="Quotation created",
            entity_type="quotation",
            entity_id=quotation.id,
            activity_log_id=activity.id,
            visibility_type=1,
        )

        db.session.commit()

        emit_quotation_created()
        emit_notification()
        emit_task()

        return jsonify({"quotation_id":str(quotation.id)}), 200
    except Exception as e:
        db.session.rollback()
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500








