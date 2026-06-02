from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from app.routes.auth import login_required
from app.models import db, Customer

customers_bp = Blueprint('customers', __name__, url_prefix='/customers')

@customers_bp.route('/')
@login_required
def index():
    query = request.args.get('q', '').strip()
    
    # Base query
    customer_query = Customer.query
    
    if query:
        customer_query = customer_query.filter(
            (Customer.name.ilike(f'%{query}%')) |
            (Customer.phone.ilike(f'%{query}%')) |
            (Customer.email.ilike(f'%{query}%'))
        )
        
    customers = customer_query.order_by(Customer.name).all()
    
    # If API/AJAX request (for live search during billing checkouts)
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify({
            'customers': [{
                'id': c.id,
                'name': c.name,
                'phone': c.phone,
                'current_balance': float(c.current_balance)
            } for c in customers]
        })

    return render_template('customers/list.html', customers=customers, query=query)

@customers_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        phone = request.form.get('phone', '').strip()
        email = request.form.get('email', '').strip() or None
        
        if not name or not phone:
            flash("Customer Name and Phone Number are required.", "danger")
            return render_template('customers/form.html', customer=None)
            
        # Optional validation: Phone format check (must be digits/spaces/dashes)
        clean_phone = "".join(c for c in phone if c.isdigit())
        if len(clean_phone) < 7:
            flash("Please enter a valid phone number.", "danger")
            return render_template('customers/form.html', customer=None)

        new_customer = Customer(
            name=name,
            phone=phone,
            email=email,
            current_balance=0.00
        )
        
        db.session.add(new_customer)
        db.session.commit()
        flash(f"Customer '{name}' added successfully!", "success")
        return redirect(url_for('customers.index'))
        
    return render_template('customers/form.html', customer=None)

@customers_bp.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit(id):
    customer = Customer.query.get_or_404(id)
    
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        phone = request.form.get('phone', '').strip()
        email = request.form.get('email', '').strip() or None
        
        if not name or not phone:
            flash("Customer Name and Phone Number are required.", "danger")
            return render_template('customers/form.html', customer=customer)
            
        customer.name = name
        customer.phone = phone
        customer.email = email
        
        db.session.commit()
        flash(f"Customer details for '{name}' updated successfully!", "success")
        return redirect(url_for('customers.index'))
        
    return render_template('customers/form.html', customer=customer)

@customers_bp.route('/delete/<int:id>', methods=['POST'])
@login_required
def delete(id):
    customer = Customer.query.get_or_404(id)
    name = customer.name
    
    # Check if they have an active outstanding debt before deleting
    if customer.current_balance > 0:
        flash(f"Cannot delete customer '{name}' who has an outstanding debt of {customer.current_balance}.", "danger")
        return redirect(url_for('customers.index'))
        
    db.session.delete(customer)
    db.session.commit()
    flash(f"Customer '{name}' profile removed from database.", "info")
    return redirect(url_for('customers.index'))
