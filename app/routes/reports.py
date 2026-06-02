from flask import Blueprint, render_template, request, flash, redirect, url_for
from app.routes.auth import login_required

reports_bp = Blueprint('reports', __name__, url_prefix='/reports')

@reports_bp.route('/')
@login_required
def index():
    return render_template('reports/index.html')
