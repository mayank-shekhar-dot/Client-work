from pathlib import Path
from datetime import datetime


from flask import Flask, session
from dotenv import load_dotenv

from app.extensions import db, mail, migrate

def create_app():
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")

    # Import after loading .env because Config reads values from the environment.
    from app.config import Config

    app = Flask(
        __name__,
        template_folder="../templates",
        static_folder="../static"
    )
    app.config.from_object(Config)
    Config.validate()

    db.init_app(app)
    migrate.init_app(app, db)
    mail.init_app(app)

    @app.context_processor
    def inject_current_year():
        # The layout uses this to show the signed-in user's account menu.
        current_user = None
        user_id = session.get("user_id")
        if user_id:
            from app.auth.models import User

            current_user = db.session.get(User, user_id)
        return {
            "current_year": datetime.now().year,
            "current_user": current_user,
        }

    @app.context_processor
    def inject_gst_states():
        from app.tax import GST_STATES
        return {"gst_states": GST_STATES}

    # Import every model so Flask-Migrate can discover the complete schema.
    from app.auth import models as auth_models  # noqa: F401
    from app.invoices import models as invoice_models  # noqa: F401
    from app.products import models as product_models  # noqa: F401

    from app.home.routes import home
    app.register_blueprint(home)
    from app.dashboard.routes import dashboard
    app.register_blueprint(dashboard)
    from app.auth.routes import auth
    app.register_blueprint(auth)
    from app.invoices.routes import invoices
    app.register_blueprint(invoices)
    from app.products.routes import products
    app.register_blueprint(products)
    from app.analytics.routes import analytics
    app.register_blueprint(analytics)
    from app.blogs.routes import blogs
    app.register_blueprint(blogs)

    return app
