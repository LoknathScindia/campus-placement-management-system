from flask import Flask, render_template

from .config import Config
from .extensions import csrf, db, limiter, login_manager, migrate


def create_app(config_object=Config):
    """Create the CPMS application without binding global request state."""
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_object)

    from .timezone import KOLKATA

    @app.template_filter("kolkata")
    def format_kolkata(value, pattern="%d %b %Y, %I:%M %p"):
        if value is None:
            return "-"
        return value.astimezone(KOLKATA).strftime(pattern)

    db.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)
    login_manager.init_app(app)
    limiter.init_app(app)

    from .models import User

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    @login_manager.unauthorized_handler
    def unauthenticated():
        from flask import flash, redirect, request, url_for
        flash("Please sign in to continue.", "warning")
        return redirect(url_for("auth.login", next=request.path))

    @app.after_request
    def add_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "geolocation=(), microphone=(), camera=()")
        response.headers.setdefault("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'; img-src 'self' data:")
        return response

    @app.get("/health")
    def health():
        return {"status": "ok"}, 200

    @app.errorhandler(403)
    def forbidden(_error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def internal_error(_error):
        db.session.rollback()
        return render_template("errors/500.html"), 500

    from .blueprints.auth import bp as auth_bp
    from .blueprints.main import bp as main_bp
    from .blueprints.officer import bp as officer_bp
    from .blueprints.recruiter import bp as recruiter_bp
    from .blueprints.student import bp as student_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(student_bp)
    app.register_blueprint(officer_bp)
    app.register_blueprint(recruiter_bp)

    from .commands import seed_demo
    app.cli.add_command(seed_demo)
    return app
