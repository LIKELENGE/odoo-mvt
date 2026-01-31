from flask import Flask, session
from flask_login import LoginManager
from models import User
from views import bp as connect_bp

app = Flask(__name__)
app.secret_key = "SesameOuvresToi"

login_manager = LoginManager(app)
login_manager.login_view = "connect.index"

@login_manager.user_loader
def load_user(user_id):
    db = session.get('odoo_db')
    uid = session.get('odoo_uid')
    if not db or not uid:
        return None
    return User(uid=uid, username=user_id, database=db)

app.register_blueprint(connect_bp)

if __name__ == "__main__":
    app.run(debug=True)
