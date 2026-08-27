from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app import db
from app.models import Permission, Role, RolePermission

main_bp = Blueprint("main", __name__)


def user_has_permission(permission_code):
    if not current_user.is_authenticated:
        return False
    if current_user.role is None:
        return False
    return any(
        role_permission.permission.code == permission_code
        for role_permission in current_user.role.role_permissions
    )


@main_bp.route("/")
def index():
    return render_template("index.html")


@main_bp.route("/dashboard")
@login_required
def dashboard():
    business = current_user.business
    return render_template("dashboard.html", business=business)


@main_bp.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    if not user_has_permission("manage_business"):
        flash("You do not have access to business settings.", "danger")
        return redirect(url_for("main.dashboard"))

    business = current_user.business

    if request.method == "POST":
        business.name = request.form.get("name", business.name).strip() or business.name
        business.business_type = request.form.get("business_type", business.business_type).strip() or business.business_type
        business.phone = request.form.get("phone", business.phone or "").strip()
        business.email = request.form.get("email", business.email or "").strip()
        business.address = request.form.get("address", business.address or "").strip()
        business.currency = request.form.get("currency", business.currency or "PKR").strip() or "PKR"
        business.tax_rate = float(request.form.get("tax_rate", business.tax_rate or 0) or 0)
        db.session.commit()
        flash("Business settings updated successfully.", "success")
        return redirect(url_for("main.settings"))

    return render_template("settings.html", business=business)


@main_bp.route("/roles", methods=["GET", "POST"])
@login_required
def roles():
    if not user_has_permission("manage_users"):
        flash("You do not have access to role management.", "danger")
        return redirect(url_for("main.dashboard"))

    permissions = Permission.query.order_by(Permission.code).all()
    business_roles = current_user.business.roles

    if request.method == "POST":
        role_name = request.form.get("role_name", "").strip()
        selected_permissions = request.form.getlist("permissions")
        if not role_name:
            flash("Role name is required.", "danger")
            return render_template("roles.html", permissions=permissions, roles=business_roles)

        role = Role(business_id=current_user.business_id, name=role_name)
        db.session.add(role)
        db.session.flush()

        for permission_id in selected_permissions:
            db.session.add(RolePermission(role_id=role.id, permission_id=int(permission_id)))

        db.session.commit()
        flash(f"Role '{role_name}' created successfully.", "success")
        return redirect(url_for("main.roles"))

    return render_template("roles.html", permissions=permissions, roles=business_roles)
