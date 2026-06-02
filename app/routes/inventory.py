from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from app.routes.auth import login_required
from app.models import db, Product
from decimal import Decimal

inventory_bp = Blueprint('inventory', __name__, url_prefix='/inventory')

@inventory_bp.route('/')
@login_required
def index():
    query = request.args.get('q', '').strip()
    category = request.args.get('category', '').strip()
    
    # Base query
    product_query = Product.query
    
    # Apply search filters
    if query:
        product_query = product_query.filter(
            (Product.name.ilike(f'%{query}%')) | 
            (Product.barcode.ilike(f'%{query}%'))
        )
    if category:
        product_query = product_query.filter(Product.category == category)
        
    products = product_query.order_by(Product.name).all()
    
    # Fetch all unique categories for the filter dropdown
    categories = db.session.query(Product.category).distinct().all()
    categories = [c[0] for c in categories if c[0]]

    # For API/AJAX requests (live search)
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify({
            'html': render_template('inventory/_table_rows.html', products=products)
        })

    return render_template(
        'inventory/list.html', 
        products=products, 
        categories=categories, 
        selected_category=category, 
        query=query
    )

@inventory_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        barcode = request.form.get('barcode', '').strip() or None
        category = request.form.get('category', '').strip()
        
        try:
            purchase_price = Decimal(request.form.get('purchase_price', '0.00'))
            selling_price = Decimal(request.form.get('selling_price', '0.00'))
            stock_quantity = int(request.form.get('stock_quantity', '0'))
            min_stock_level = int(request.form.get('min_stock_level', '5'))
            
            # Validations
            if not name or not category:
                flash("Product name and category are required.", "danger")
                return render_template('inventory/form.html', product=None)
                
            if purchase_price < 0 or selling_price < 0:
                flash("Prices must be positive numbers.", "danger")
                return render_template('inventory/form.html', product=None)
                
            if selling_price < purchase_price:
                flash("Selling price cannot be less than purchase price.", "warning")
                
            if stock_quantity < 0 or min_stock_level < 0:
                flash("Stock levels cannot be negative.", "danger")
                return render_template('inventory/form.html', product=None)
                
            # Check for barcode duplicate
            if barcode:
                existing = Product.query.filter_by(barcode=barcode).first()
                if existing:
                    flash(f"A product with barcode '{barcode}' already exists ({existing.name}).", "danger")
                    return render_template('inventory/form.html', product=None)

            new_product = Product(
                name=name,
                barcode=barcode,
                category=category,
                purchase_price=purchase_price,
                selling_price=selling_price,
                stock_quantity=stock_quantity,
                min_stock_level=min_stock_level
            )
            
            db.session.add(new_product)
            db.session.commit()
            flash(f"Product '{name}' added successfully!", "success")
            return redirect(url_for('inventory.index'))
            
        except ValueError:
            flash("Invalid input values. Please verify numeric fields.", "danger")
            
    return render_template('inventory/form.html', product=None)

@inventory_bp.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit(id):
    product = Product.query.get_or_450(id) if hasattr(Product.query, 'get_or_450') else Product.query.get_or_404(id)
    
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        barcode = request.form.get('barcode', '').strip() or None
        category = request.form.get('category', '').strip()
        
        try:
            purchase_price = Decimal(request.form.get('purchase_price', '0.00'))
            selling_price = Decimal(request.form.get('selling_price', '0.00'))
            stock_quantity = int(request.form.get('stock_quantity', '0'))
            min_stock_level = int(request.form.get('min_stock_level', '5'))
            
            if not name or not category:
                flash("Product name and category are required.", "danger")
                return render_template('inventory/form.html', product=product)
                
            if purchase_price < 0 or selling_price < 0 or stock_quantity < 0 or min_stock_level < 0:
                flash("Values cannot be negative.", "danger")
                return render_template('inventory/form.html', product=product)

            # Check barcode uniqueness
            if barcode:
                existing = Product.query.filter(Product.barcode == barcode, Product.id != id).first()
                if existing:
                    flash(f"Barcode '{barcode}' is already in use by {existing.name}.", "danger")
                    return render_template('inventory/form.html', product=product)

            product.name = name
            product.barcode = barcode
            product.category = category
            product.purchase_price = purchase_price
            product.selling_price = selling_price
            product.stock_quantity = stock_quantity
            product.min_stock_level = min_stock_level
            
            db.session.commit()
            flash(f"Product '{name}' updated successfully!", "success")
            return redirect(url_for('inventory.index'))
            
        except ValueError:
            flash("Invalid inputs. Check numeric fields.", "danger")
            
    return render_template('inventory/form.html', product=product)

@inventory_bp.route('/delete/<int:id>', methods=['POST'])
@login_required
def delete(id):
    product = Product.query.get_or_404(id)
    name = product.name
    db.session.delete(product)
    db.session.commit()
    flash(f"Product '{name}' has been deleted.", "info")
    return redirect(url_for('inventory.index'))

@inventory_bp.route('/update-stock/<int:id>', methods=['POST'])
@login_required
def update_stock(id):
    product = Product.query.get_or_404(id)
    try:
        data = request.get_json()
        change = int(data.get('change', 0))
        new_quantity = product.stock_quantity + change
        
        if new_quantity < 0:
            return jsonify({'success': False, 'message': 'Stock cannot fall below zero.'}), 400
            
        product.stock_quantity = new_quantity
        db.session.commit()
        
        return jsonify({
            'success': True,
            'new_quantity': product.stock_quantity,
            'is_low': product.is_low_stock
        })
    except (ValueError, TypeError):
        return jsonify({'success': False, 'message': 'Invalid transaction increment.'}), 400
