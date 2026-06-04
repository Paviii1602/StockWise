from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from app.routes.auth import login_required
from app.models import db, Customer, CreditTransaction
from decimal import Decimal
from datetime import datetime

credits_bp = Blueprint('credits', __name__, url_prefix='/credits')

@credits_bp.route('/')
@login_required
def index():
    # Fetch customers with an outstanding debt
    debtors = Customer.query.filter(Customer.current_balance > 0).order_by(Customer.current_balance.desc()).all()
    # Fetch all customers to populate the dropdown for recording payments
    all_customers = Customer.query.order_by(Customer.name).all()
    
    return render_template('credits/list.html', debtors=debtors, all_customers=all_customers)

@credits_bp.route('/payment', methods=['POST'])
@login_required
def record_payment():
    customer_id = request.form.get('customer_id')
    amount_str = request.form.get('amount')
    notes = request.form.get('notes', '').strip()
    
    if not customer_id or not amount_str:
        flash("Customer selection and payment amount are required.", "danger")
        return redirect(url_for('credits.index'))
        
    try:
        customer_id = int(customer_id)
        payment_amount = Decimal(amount_str)
        
        if payment_amount <= 0:
            flash("Payment amount must be greater than zero.", "danger")
            return redirect(url_for('credits.index'))
            
        customer = Customer.query.get_or_404(customer_id)
        
        if customer.current_balance <= 0:
            flash(f"Customer '{customer.name}' has no pending credits to pay off.", "warning")
            return redirect(url_for('credits.index'))
            
        if payment_amount > customer.current_balance:
            flash(f"Payment amount ({payment_amount}) exceeds the customer's outstanding balance of {customer.current_balance}.", "warning")
            # We can either block this, or allow it. Let's cap it or let the user decide. Usually, we cap payments to balance.
            return redirect(url_for('credits.index'))

        # ACID Transaction block
        try:
            balance_before = customer.current_balance
            customer.current_balance -= payment_amount
            balance_after = customer.current_balance
            
            # Log credit transaction
            txn = CreditTransaction(
                customer_id=customer.id,
                transaction_type='PAYMENT',
                amount=payment_amount,
                balance_before=balance_before,
                balance_after=balance_after,
                notes=notes or f"Cash payment received of {payment_amount}"
            )
            
            db.session.add(txn)
            db.session.commit()
            flash(f"Recorded payment of {payment_amount} for customer '{customer.name}'. New Balance: {balance_after | currency_helper_raw}.", "success")
        except Exception as e:
            db.session.rollback()
            flash(f"Transaction failed: {str(e)}", "danger")
            
    except (ValueError, TypeError):
        flash("Invalid numeric value for payment.", "danger")
        
    return redirect(url_for('credits.index'))

@credits_bp.route('/ledger/<int:customer_id>')
@login_required
def ledger(customer_id):
    customer = Customer.query.get_or_404(customer_id)
    # Transactions are ordered by date descending (defined in relations)
    transactions = customer.transactions
    
    return render_template('credits/ledger.html', customer=customer, transactions=transactions)

# Helper function inside module since filters are registered in __init__.py
def currency_helper_raw(value):
    return f"₹{float(value):,.2f}"

# ADD THIS to your existing app/routes/credits.py
# This adds the "Add Credit" feature for customers

@credits_bp.route('/credits/add', methods=['GET', 'POST'])
@login_required
def add_credit():
    """Manually add credit to a customer (e.g. when they buy on credit without POS)"""
    customers = Customer.query.order_by(Customer.name).all()

    if request.method == 'POST':
        customer_id = request.form.get('customer_id')
        amount = float(request.form.get('amount', 0))
        notes = request.form.get('notes', '')

        if not customer_id or amount <= 0:
            flash('Please select a customer and enter a valid amount.', 'danger')
            return redirect(url_for('credits.add_credit'))

        customer = Customer.query.get_or_404(customer_id)
        balance_before = float(customer.current_balance)
        customer.current_balance = balance_before + amount

        txn = CreditTransaction(
            customer_id=customer.id,
            transaction_type='CREDIT',
            amount=amount,
            balance_before=balance_before,
            balance_after=float(customer.current_balance),
            notes=notes or 'Manual credit entry'
        )
        db.session.add(txn)
        db.session.commit()

        flash(f'Credit of ₹{amount:.2f} added to {customer.name}.', 'success')
        return redirect(url_for('credits.index'))

    return render_template('credits/add_credit.html', customers=customers)