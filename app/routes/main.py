from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app import db
from app.models import (
    Category,
    Customer,
    Inventory,
    Permission,
    Product,
    Role,
    RolePermission,
    Sale,
    SaleItem,
    StockMovement,
    Supplier,
    Unit,
)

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


@main_bp.route("/products", methods=["GET", "POST"])
@login_required
def products():
    if not user_has_permission("manage_products"):
        flash("You do not have access to products.", "danger")
        return redirect(url_for("main.dashboard"))

    business = current_user.business
    categories = Category.query.filter_by(business_id=business.id).order_by(Category.name).all()
    units = Unit.query.filter_by(business_id=business.id).order_by(Unit.name).all()

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        sku = request.form.get("sku", "").strip()
        product_type = request.form.get("product_type", "product")
        purchase_price = float(request.form.get("purchase_price") or 0)
        sale_price = float(request.form.get("sale_price") or 0)
        tax_rate = float(request.form.get("tax_rate") or 0)
        min_stock = float(request.form.get("min_stock") or 0)
        category_name = request.form.get("category_name", "").strip()
        unit_name = request.form.get("unit_name", "").strip()

        if not name or not sku:
            flash("Product name and SKU are required.", "danger")
            return render_template("products.html", products=business.products, categories=categories, units=units, selected=None)

        category = None
        if category_name:
            category = Category.query.filter_by(business_id=business.id, name=category_name).first()
            if category is None:
                category = Category(business_id=business.id, name=category_name)
                db.session.add(category)
                db.session.flush()

        category_id = request.form.get("category_id")
        if category_id and category_id != "":
            category = Category.query.filter_by(id=int(category_id), business_id=business.id).first()

        unit = None
        if unit_name:
            unit = Unit.query.filter_by(business_id=business.id, name=unit_name).first()
            if unit is None:
                unit = Unit(business_id=business.id, name=unit_name)
                db.session.add(unit)
                db.session.flush()

        unit_id = request.form.get("unit_id")
        if unit_id and unit_id != "":
            unit = Unit.query.filter_by(id=int(unit_id), business_id=business.id).first()

        if Product.query.filter_by(business_id=business.id, sku=sku).first():
            flash("A product with this SKU already exists in this business.", "warning")
            return render_template("products.html", products=business.products, categories=categories, units=units, selected=None)

        product = Product(
            business_id=business.id,
            category_id=category.id if category else None,
            unit_id=unit.id if unit else None,
            name=name,
            sku=sku,
            product_type=product_type,
            purchase_price=purchase_price,
            sale_price=sale_price,
            tax_rate=tax_rate,
            min_stock=min_stock,
        )
        db.session.add(product)
        db.session.flush()

        inventory = Inventory.query.filter_by(business_id=business.id, product_id=product.id).first()
        if inventory is None:
            db.session.add(Inventory(business_id=business.id, product_id=product.id, quantity=0))

        db.session.commit()
        flash("Product created successfully.", "success")
        return redirect(url_for("main.products"))

    return render_template("products.html", products=business.products, categories=categories, units=units, selected=None)


@main_bp.route("/products/<int:product_id>/edit", methods=["GET", "POST"])
@login_required
def edit_product(product_id):
    if not user_has_permission("manage_products"):
        flash("You do not have access to products.", "danger")
        return redirect(url_for("main.dashboard"))

    product = Product.query.filter_by(id=product_id, business_id=current_user.business_id).first_or_404()
    categories = Category.query.filter_by(business_id=current_user.business_id).order_by(Category.name).all()
    units = Unit.query.filter_by(business_id=current_user.business_id).order_by(Unit.name).all()

    if request.method == "POST":
        product.name = request.form.get("name", product.name).strip() or product.name
        product.sku = request.form.get("sku", product.sku).strip() or product.sku
        product.product_type = request.form.get("product_type", product.product_type)
        product.purchase_price = float(request.form.get("purchase_price") or product.purchase_price)
        product.sale_price = float(request.form.get("sale_price") or product.sale_price)
        product.tax_rate = float(request.form.get("tax_rate") or product.tax_rate)
        product.min_stock = float(request.form.get("min_stock") or product.min_stock)

        category_id = request.form.get("category_id")
        if category_id:
            product.category_id = int(category_id)
        unit_id = request.form.get("unit_id")
        if unit_id:
            product.unit_id = int(unit_id)

        db.session.commit()
        flash("Product updated successfully.", "success")
        return redirect(url_for("main.products"))

    return render_template("products.html", products=current_user.business.products, categories=categories, units=units, selected=product)


@main_bp.route("/inventory")
@login_required
def inventory():
    if not user_has_permission("manage_inventory"):
        flash("You do not have access to inventory.", "danger")
        return redirect(url_for("main.dashboard"))

    inventory_items = Inventory.query.filter_by(business_id=current_user.business_id).all()
    movement_logs = StockMovement.query.filter_by(business_id=current_user.business_id).order_by(StockMovement.created_at.desc()).limit(20).all()
    return render_template("inventory.html", inventory_items=inventory_items, movement_logs=movement_logs)


@main_bp.route("/inventory/adjust", methods=["GET", "POST"])
@login_required
def adjust_inventory():
    if not user_has_permission("manage_inventory"):
        flash("You do not have access to inventory.", "danger")
        return redirect(url_for("main.dashboard"))

    products = Product.query.filter_by(business_id=current_user.business_id).all()

    if request.method == "POST":
        product_id = request.form.get("product_id")
        quantity = float(request.form.get("quantity") or 0)
        movement_type = request.form.get("movement_type", "adjustment")
        reference_type = request.form.get("reference_type", "manual")
        if not product_id or quantity <= 0:
            flash("Please select a product and enter a positive quantity.", "danger")
            return render_template("inventory_adjust.html", products=products)

        product = Product.query.filter_by(id=int(product_id), business_id=current_user.business_id).first_or_404()
        inventory = Inventory.query.filter_by(business_id=current_user.business_id, product_id=product.id).first()
        if inventory is None:
            inventory = Inventory(business_id=current_user.business_id, product_id=product.id, quantity=0)
            db.session.add(inventory)
        if movement_type == "stock_in":
            inventory.quantity += quantity
        else:
            inventory.quantity -= quantity

        stock_move = StockMovement(
            business_id=current_user.business_id,
            product_id=product.id,
            movement_type=movement_type,
            quantity=quantity if movement_type == "stock_in" else -quantity,
            reference_type=reference_type,
            reference_id=None,
            created_by=current_user.id,
        )
        db.session.add(stock_move)
        db.session.commit()
        flash("Inventory updated successfully.", "success")
        return redirect(url_for("main.inventory"))

    return render_template("inventory_adjust.html", products=products)


@main_bp.route("/customers", methods=["GET", "POST"])
@login_required
def customers():
    if not user_has_permission("manage_sales"):
        flash("You do not have access to customer records.", "danger")
        return redirect(url_for("main.dashboard"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        phone = request.form.get("phone", "").strip()
        email = request.form.get("email", "").strip()
        address = request.form.get("address", "").strip()
        opening_balance = float(request.form.get("opening_balance") or 0)

        if not name:
            flash("Customer name is required.", "danger")
            return render_template("customers.html", customers=Customer.query.filter_by(business_id=current_user.business_id).all())

        db.session.add(
            Customer(
                business_id=current_user.business_id,
                name=name,
                phone=phone,
                email=email,
                address=address,
                opening_balance=opening_balance,
            )
        )
        db.session.commit()
        flash("Customer added successfully.", "success")
        return redirect(url_for("main.customers"))

    return render_template("customers.html", customers=Customer.query.filter_by(business_id=current_user.business_id).all())


@main_bp.route("/suppliers", methods=["GET", "POST"])
@login_required
def suppliers():
    if not user_has_permission("manage_sales"):
        flash("You do not have access to supplier records.", "danger")
        return redirect(url_for("main.dashboard"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        phone = request.form.get("phone", "").strip()
        email = request.form.get("email", "").strip()
        address = request.form.get("address", "").strip()
        opening_balance = float(request.form.get("opening_balance") or 0)

        if not name:
            flash("Supplier name is required.", "danger")
            return render_template("suppliers.html", suppliers=Supplier.query.filter_by(business_id=current_user.business_id).all())

        db.session.add(
            Supplier(
                business_id=current_user.business_id,
                name=name,
                phone=phone,
                email=email,
                address=address,
                opening_balance=opening_balance,
            )
        )
        db.session.commit()
        flash("Supplier added successfully.", "success")
        return redirect(url_for("main.suppliers"))

    return render_template("suppliers.html", suppliers=Supplier.query.filter_by(business_id=current_user.business_id).all())


@main_bp.route("/sales", methods=["GET", "POST"])
@login_required
def sales():
    if not user_has_permission("manage_sales"):
        flash("You do not have access to sales.", "danger")
        return redirect(url_for("main.dashboard"))

    business = current_user.business
    customers = Customer.query.filter_by(business_id=business.id).all()
    products = Product.query.filter_by(business_id=business.id).all()

    if request.method == "POST":
        customer_id = request.form.get("customer_id")
        product_id = request.form.get("product_id")
        quantity = float(request.form.get("quantity") or 0)
        unit_price = float(request.form.get("unit_price") or 0)

        if not customer_id or not product_id or quantity <= 0:
            flash("Customer, product and quantity are required.", "danger")
            return render_template("sales.html", sales=Sale.query.filter_by(business_id=business.id).all(), customers=customers, products=products)

        customer = Customer.query.filter_by(id=int(customer_id), business_id=business.id).first_or_404()
        product = Product.query.filter_by(id=int(product_id), business_id=business.id).first_or_404()

        if product.product_type != "service":
            inventory = Inventory.query.filter_by(business_id=business.id, product_id=product.id).first()
            if inventory is None or inventory.quantity < quantity:
                flash("Insufficient stock for this product.", "danger")
                return render_template("sales.html", sales=Sale.query.filter_by(business_id=business.id).all(), customers=customers, products=products)

        subtotal = quantity * unit_price
        tax = subtotal * (product.tax_rate / 100 if product.tax_rate else 0)
        total = subtotal + tax

        sale = Sale(
            business_id=business.id,
            customer_id=customer.id,
            invoice_no=f"INV-{business.id}-{Sale.query.filter_by(business_id=business.id).count() + 1:04d}",
            subtotal=subtotal,
            discount=0,
            tax=tax,
            total=total,
            paid=0,
            due=total,
            status="unpaid",
            created_by=current_user.id,
        )
        db.session.add(sale)
        db.session.flush()

        sale_item = SaleItem(
            sale_id=sale.id,
            product_id=product.id,
            description=product.name,
            quantity=quantity,
            unit_price=unit_price,
            discount=0,
            tax=tax,
            line_total=total,
        )
        db.session.add(sale_item)

        if product.product_type != "service":
            inventory = Inventory.query.filter_by(business_id=business.id, product_id=product.id).first()
            inventory.quantity -= quantity
            db.session.add(
                StockMovement(
                    business_id=business.id,
                    product_id=product.id,
                    movement_type="stock_out",
                    quantity=-quantity,
                    reference_type="sale",
                    reference_id=sale.id,
                    created_by=current_user.id,
                )
            )

        db.session.commit()
        flash("Sale created successfully.", "success")
        return redirect(url_for("main.sale_invoice", sale_id=sale.id))

    return render_template("sales.html", sales=Sale.query.filter_by(business_id=business.id).all(), customers=customers, products=products)


@main_bp.route("/sales/<int:sale_id>/invoice")
@login_required
def sale_invoice(sale_id):
    sale = Sale.query.filter_by(id=sale_id, business_id=current_user.business_id).first_or_404()
    return render_template("invoice.html", sale=sale)
