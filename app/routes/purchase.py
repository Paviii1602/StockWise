from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from app.routes.auth import login_required
from app.models import db, Product, PurchaseItem
from datetime import datetime

purchase_bp = Blueprint('purchase', __name__, url_prefix='/purchase')

@purchase_bp.route('/planner')
@login_required
def planner():
    # 1. Identify low stock products (Module 3)
    # Products where stock_quantity is <= min_stock_level
    all_products = Product.query.all()
    low_stock_products = [p for p in all_products if p.is_low_stock]
    
    # Get products currently pending on the purchase list
    pending_items = PurchaseItem.query.filter_by(status='PENDING').all()
    pending_product_ids = {item.product_id for item in pending_items}
    
    # Generate automatic reorder recommendations (Module 3 & 4)
    # Recommend only if the product is low stock AND not already on the pending purchase list
    recommendations = []
    for prod in low_stock_products:
        if prod.id not in pending_product_ids:
            # Formula: Quantity needed is twice the minimum level minus what's currently in stock
            qty_recommended = (prod.min_stock_level * 2) - prod.stock_quantity
            if qty_recommended <= 0:
                qty_recommended = prod.min_stock_level
                
            recommendations.append({
                'product': prod,
                'recommended_qty': qty_recommended
            })
            
    # 2. Get past completed purchases (Purchase History - Module 4)
    completed_purchases = PurchaseItem.query.filter_by(status='PURCHASED')\
                                           .order_by(PurchaseItem.completed_date.desc())\
                                           .limit(100).all()

    return render_template(
        'purchase/planner.html',
        recommendations=recommendations,
        pending_items=pending_items,
        completed_purchases=completed_purchases,
        all_products=all_products  # For adding custom products manually
    )

@purchase_bp.route('/add-to-list', methods=['POST'])
@login_required
def add_to_list():
    product_id = request.form.get('product_id')
    qty = request.form.get('quantity')
    
    if not product_id or not qty:
        flash("Invalid product selection or quantity.", "danger")
        return redirect(url_for('purchase.planner'))
        
    try:
        product_id = int(product_id)
        qty = int(qty)
        
        if qty <= 0:
            flash("Purchase quantity must be greater than zero.", "danger")
            return redirect(url_for('purchase.planner'))
            
        product = Product.query.get_or_404(product_id)
        
        # Check if already pending
        existing = PurchaseItem.query.filter_by(product_id=product_id, status='PENDING').first()
        if existing:
            # Update quantity instead of duplicate rows
            existing.quantity_needed += qty
            db.session.commit()
            flash(f"Updated quantity for '{product.name}' on purchase list.", "success")
        else:
            new_item = PurchaseItem(
                product_id=product_id,
                quantity_needed=qty,
                status='PENDING'
            )
            db.session.add(new_item)
            db.session.commit()
            flash(f"Added '{product.name}' to purchase list.", "success")
            
    except ValueError:
        flash("Numeric values only.", "danger")
        
    return redirect(url_for('purchase.planner'))

@purchase_bp.route('/mark-completed/<int:item_id>', methods=['POST'])
@login_required
def mark_completed(item_id):
    purchase_item = PurchaseItem.query.get_or_404(item_id)
    
    if purchase_item.status == 'PURCHASED':
        flash("Item already marked as completed.", "warning")
        return redirect(url_for('purchase.planner'))
        
    # Transaction Safe Restocking
    try:
        product = purchase_item.product
        # 1. Update status
        purchase_item.status = 'PURCHASED'
        purchase_item.completed_date = datetime.utcnow()
        
        # 2. Increment stock quantity in inventory
        product.stock_quantity += purchase_item.quantity_needed
        
        # 3. Commit session atomically
        db.session.commit()
        
        flash(f"Restocked '{product.name}': Added {purchase_item.quantity_needed} units to inventory.", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Database error during restocking transaction: {str(e)}", "danger")
        
    return redirect(url_for('purchase.planner'))

@purchase_bp.route('/delete-item/<int:item_id>', methods=['POST'])
@login_required
def delete_item(item_id):
    purchase_item = PurchaseItem.query.get_or_404(item_id)
    product_name = purchase_item.product.name
    
    db.session.delete(purchase_item)
    db.session.commit()
    
    flash(f"Removed '{product_name}' from the purchase list.", "info")
    return redirect(url_for('purchase.planner'))
