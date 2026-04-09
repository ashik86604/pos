import os
import sys
from flask import Flask, render_template, redirect, url_for, session

# Add root folder to sys.path to allow importing backend module
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.routes import register_routes
from backend.supabase_client import supabase

def create_app():
    # Configure Flask to use the frontend directory for templates and static files
    app = Flask(
        __name__,
        template_folder="../frontend/templates",
        static_folder="../frontend/static"
    )
    app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev")

    # Register all routing blueprints
    register_routes(app)

    @app.route("/")
    def index():
        if "user" in session:
            return redirect(url_for("auth.dashboard"))
        return redirect(url_for("auth.login"))

    # Global context processor to make session data available to all templates (e.g., for navbar)
    @app.context_processor
    def inject_user():
        return dict(user=session.get("user"))

    return app

if __name__ == "__main__":
    app = create_app()
    app.run(debug=True)
