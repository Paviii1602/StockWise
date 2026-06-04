# app/routes/reports.py
# Replace your entire existing reports.py with this

from flask import Blueprint, render_template, make_response
from app.models import db, Product, Customer, Sale
from .auth import login_required
from datetime import datetime, timedelta
from sqlalchemy import func
import csv
import io

reports_bp = Blueprint('reports', __name__)


@reports_bp.route('/reports/')
@login_required
def index():
    today = datetime.utcnow().date()
    week_start = today - timedelta(days=today.weekday())
    month_start = today.replace(day=1)

    # Sales summaries
    def sales_sum(start_date):
        result = db.session.query(func.sum(Sale.total_amount)).filter(
            func.date(Sale.sale_date) >= start_date
        ).scalar()
        return float(result or 0)

    summary = {
        'today_sales':    sales_sum(today),
        'week_sales':     sales_sum(week_start),
        'month_sales':    sales_sum(month_start),
        'total_credit':   float(db.session.query(func.sum(Customer.current_balance)).scalar() or 0),
        'total_products': Product.query.count(),
        'low_stock':      Product.query.filter(Product.stock_quantity <= Product.min_stock_level).count(),
    }

    recent_sales = Sale.query.order_by(Sale.sale_date.desc()).limit(20).all()
    low_stock_products = Product.query.filter(
        Product.stock_quantity <= Product.min_stock_level
    ).order_by(Product.stock_quantity.asc()).all()

    top_debtors = Customer.query.filter(
        Customer.current_balance > 0
    ).order_by(Customer.current_balance.desc()).limit(10).all()

    return render_template('reports/index.html',
                           summary=summary,
                           recent_sales=recent_sales,
                           low_stock_products=low_stock_products,
                           top_debtors=top_debtors)


@reports_bp.route('/reports/export/sales')
@login_required
def export_sales():
    """Export recent sales as CSV download"""
    sales = Sale.query.order_by(Sale.sale_date.desc()).limit(500).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Sale ID', 'Customer', 'Total', 'Paid', 'Credit', 'Date'])
    for s in sales:
        writer.writerow([
            s.id,
            s.customer.name if s.customer else 'Walk-in',
            float(s.total_amount),
            float(s.paid_amount),
            float(s.credit_amount),
            s.sale_date.strftime('%Y-%m-%d %H:%M')
        ])

    response = make_response(output.getvalue())
    response.headers['Content-Disposition'] = 'attachment; filename=sales_report.csv'
    response.headers['Content-type'] = 'text/csv'
    return response