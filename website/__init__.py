from flask import Flask, url_for
from flask_login import LoginManager
from .views import (
    home_bp,
    user_logout_bp,
    user_home_bp,
    user_buy_voucher_bp,
    user_voucher_history_bp,
    user_rentpayments_bp,
    user_login_bp

)
from .user import User
from .session_store import session_users

# ✅ Flask-Login setup is defined ONCE here:
login_manager = LoginManager()
login_manager.login_view = "user_login.user_login"

# ✅ User loader uses the GLOBAL session_users:
@login_manager.user_loader
def load_user(user_id):
    return session_users.get(str(user_id), User(-1, "Guest", "Guest", "Guest", "Guest", "Guest"))

    
def create_app():
    app = Flask(__name__)
    app.secret_key = "supersecret"

    login_manager.init_app(app)

    app.add_url_rule(
        "/favicon.ico",
        endpoint="favicon",
        redirect_to="/static/favicon.ico"
    )

    # Default registered blueprints
    app.register_blueprint(home_bp)
    app.register_blueprint(user_logout_bp, url_prefix="/")
    app.register_blueprint(user_home_bp, url_prefix="/user")
    app.register_blueprint(user_login_bp, url_prefix="/user")


    
    # user logged in registered blueprints
    app.register_blueprint(user_buy_voucher_bp, url_prefix="/user")
    app.register_blueprint(user_voucher_history_bp, url_prefix="/user")
    app.register_blueprint(user_rentpayments_bp, url_prefix="/user")
    
    return app
