from flask import Blueprint, render_template, redirect, url_for
from app.routes.auth import login_required
from app.models import Product, Customer, Sale, CreditTransaction
from datetime import datetime, date
from sqlalchemy import func

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/')
@login_required
def index():
    # Simple dashboard query placeholders (will extend later in Dashboard Module)
    total_products = Product.query.count()
    low_stock_products = Product.query.filter(Product.stock_quantity <= Product.min_stock_level).count()
    total_customers = Customer.query.count()
    
    # Calculate sum of current_balance for pending credits
    total_pending_credit = db_sum_balance = db_sum_credit()
    
    # Simple placeholders for sales
    today_sales = 0.00
    weekly_sales = 0.00

    return render_template(
        'dashboard.html',
        total_products=total_products,
        low_stock_products=low_stock_products,
        total_customers=total_customers,
        total_pending_credit=total_pending_credit,
        today_sales=today_sales,
        weekly_sales=weekly_sales
    )

def db_sum_credit():
    # Helper to sum balance securely
    from app.models import Customer
    from sqlalchemy import func
    res = Customer.query.with_entities(func.sum(Customer.current_balance)).scalar()
    return float(res) if res else 0.00
