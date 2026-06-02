from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from app.routes.auth import login_required
from app.models import db, Product, Customer, Sale, SaleItem

sales_bp = Blueprint('sales', __name__, url_prefix='/sales')

@sales_bp.route('/new')
@login_required
def new_sale():
    products = Product.query.filter(Product.stock_quantity > 0).order_by(Product.name).all()
    customers = Customer.query.order_by(Customer.name).all()
    return render_template('sales/new.html', products=products, customers=customers)
