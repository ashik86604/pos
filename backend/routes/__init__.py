from .auth import auth_bp
from .inventory import inventory_bp
from .customers import customers_bp
from .billing import billing_bp
from .chatbot import chatbot_bp
from .suppliers import suppliers_bp
from .procurement import procurement_bp
from .staff import staff_bp

def register_routes(app):
    app.register_blueprint(auth_bp)
    app.register_blueprint(inventory_bp)
    app.register_blueprint(customers_bp)
    app.register_blueprint(billing_bp)
    app.register_blueprint(chatbot_bp)
    app.register_blueprint(suppliers_bp)
    app.register_blueprint(procurement_bp)
    app.register_blueprint(staff_bp)
