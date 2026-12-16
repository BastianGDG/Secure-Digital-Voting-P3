from datetime import datetime
from zoneinfo import ZoneInfo
import tenseal as ts

from routes.login import login_bp
from routes.authentication import auth_bp
from routes.voting import voting_bp
from routes.results_reciept import results_reciept_bp
from config import PORT, HOST, CLOSE_TIME, CLOSE_TIME_STRING, limiter
from flask import Flask, request, render_template, redirect, url_for, make_response

# ---- Setup ------

def create_app():
    app = Flask(__name__)

    limiter.init_app(app)
    
    @app.before_request
    def block_after_close():
        allowed_after_close = {"index", "results_reciept.results", "static"}

        if datetime.now().astimezone() >= CLOSE_TIME:
            if request.endpoint not in allowed_after_close:
                return redirect(url_for("results_reciept.results"))
        else:
            if request.endpoint == "results_reciept.results":
                return redirect(url_for("index"))
            
    @app.errorhandler(429)
    def ratelimit_handler(e):
        return redirect(url_for("login.handle_method_login", error="rate_limited"))

    @app.errorhandler(404)
    def notfound_handler(e):
        return redirect(url_for("index"))

    @app.route("/")
    def index():
        if datetime.now().astimezone() >= CLOSE_TIME:
            status = "View results"
            election_closed = True
        else:
            status = "Login to view candidates"
            election_closed = False

        return render_template(
            "index.html",
            closetime=CLOSE_TIME_STRING,
            status = status,
            election_closed = election_closed
        )

    app.register_blueprint(login_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(results_reciept_bp)
    app.register_blueprint(voting_bp)

    print(app.url_map)
    
    return app


# ----- Setup ------

if __name__ == "__main__":
    create_app().run(
    host=HOST,
    port=PORT,
    ssl_context=("cert.pem", "key.pem"),
)
    