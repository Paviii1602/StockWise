# app/routes/sales.py
# Replace your entire existing sales.py with this

from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from app.models import db, Product, Customer, Sale, SaleItem, CreditTransaction
from .auth import login_required
import json

sales_bp = Blueprint('sales', __name__)


@sales_bp.route('/sales/new', methods=['GET', 'POST'])
@login_required
def new_sale():
    if request.method == 'POST':
        cart_data = request.form.get('cart_data', '[]')
        customer_id = request.form.get('customer_id') or None
        total_amount = float(request.form.get('total_amount', 0))
        paid_amount = float(request.form.get('paid_amount', 0))
        credit_amount = float(request.form.get('credit_amount', 0))

        try:
            cart = json.loads(cart_data)
            if not cart:
                flash('Cart is empty.', 'warning')
                return redirect(url_for('sales.new_sale'))

            # Create Sale record
            sale = Sale(
                customer_id=customer_id,
                total_amount=total_amount,
                paid_amount=paid_amount,
                credit_amount=credit_amount
            )
            db.session.add(sale)
            db.session.flush()  # get sale.id before commit

            # Add sale items & reduce stock
            for item in cart:
                product = Product.query.get(item['id'])
                if not product:
                    continue
                if product.stock_quantity < item['qty']:
                    flash(f'Not enough stock for {product.name}.', 'danger')
                    db.session.rollback()
                    return redirect(url_for('sales.new_sale'))

                product.stock_quantity -= item['qty']

                sale_item = SaleItem(
                    sale_id=sale.id,
                    product_id=product.id,
                    quantity=item['qty'],
                    unit_price=item['price'],
                    subtotal=item['subtotal']
                )
                db.session.add(sale_item)

            # If credit amount > 0, add to customer's credit balance
            if credit_amount > 0 and customer_id:
                customer = Customer.query.get(customer_id)
                if customer:
                    balance_before = float(customer.current_balance)
                    customer.current_balance = balance_before + credit_amount

                    txn = CreditTransaction(
                        customer_id=customer.id,
                        transaction_type='CREDIT',
                        amount=credit_amount,
                        balance_before=balance_before,
                        balance_after=float(customer.current_balance),
                        notes=f'Credit from Sale #{sale.id}'
                    )
                    db.session.add(txn)

            db.session.commit()
            flash(f'Sale completed! Total: ₹{total_amount:.2f}', 'success')
            return redirect(url_for('sales.new_sale'))

        except Exception as e:
            db.session.rollback()
            flash(f'Error processing sale: {str(e)}', 'danger')
            return redirect(url_for('sales.new_sale'))

    # GET — load products for JS
    products = Product.query.filter(Product.stock_quantity > 0).all()
    customers = Customer.query.order_by(Customer.name).all()

    products_json = [
        {
            'id': p.id,
            'name': p.name,
            'barcode': p.barcode or '',
            'price': float(p.selling_price),
            'stock': p.stock_quantity
        }
        for p in products
    ]

    return render_template('sales/new.html',
                           products_json=products_json,
                           customers=customers)