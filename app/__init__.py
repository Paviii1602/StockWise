import os
from flask import Flask, send_from_directory
from config import Config
from app.models import db, User

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Initialize SQLAlchemy database extension
    db.init_app(app)

    # Register blueprints (routes controllers)
    from app.routes.auth import auth_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.inventory import inventory_bp
    from app.routes.customers import customers_bp
    from app.routes.credits import credits_bp
    from app.routes.sales import sales_bp
    from app.routes.purchase import purchase_bp
    from app.routes.reports import reports_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(inventory_bp)
    app.register_blueprint(customers_bp)
    app.register_blueprint(credits_bp)
    app.register_blueprint(sales_bp)
    app.register_blueprint(purchase_bp)
    app.register_blueprint(reports_bp)

    # PWA: Serve service-worker.js at root scope so it can control all pages
    # (Flask's /static/ path would limit its scope to /static/ only)
    @app.route('/service-worker.js')
    def service_worker():
        static_dir = os.path.join(app.root_path, 'static')
        response = send_from_directory(static_dir, 'service-worker.js')
        response.headers['Content-Type'] = 'application/javascript'
        response.headers['Service-Worker-Allowed'] = '/'
        response.headers['Cache-Control'] = 'no-cache'
        return response

    @app.route('/manifest.json')
    def pwa_manifest():
        static_dir = os.path.join(app.root_path, 'static')
        return send_from_directory(static_dir, 'manifest.json')

    # Custom Jinja2 Filters for rich frontend formatting
    @app.template_filter('currency')
    def currency_filter(value):
        try:
            return f"₹{float(value):,.2f}"
        except (ValueError, TypeError):
            return "₹0.00"

    @app.template_filter('datetime_format')
    def datetime_format_filter(value, format='%b %d, %Y %I:%M %p'):
        if value is None:
            return ""
        return value.strftime(format)

    # Create tables automatically (for SQLite/MySQL development convenience)
    with app.app_context():
        db.create_all()
        # Seed an admin user if none exists
        admin = User.query.filter_by(username='admin').first()
        if not admin:
            default_admin = User(username='admin', role='admin')
            default_admin.set_password('admin123')
            db.session.add(default_admin)
            db.session.commit()
            print("Default admin user created: admin / admin123")

    return app
