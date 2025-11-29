from flask_login import LoginManager
from flask import session
from .models import User

login_manager = LoginManager()

@login_manager.user_loader
def load_user(user_id):
    db = session.get('odoo_db')
    uid = session.get('odoo_uid')

    if not db or not uid:
        return None

    # On reconstruit le même type de User
    # (ici on n’a plus le username : tu peux le stocker aussi dans la session)
    username = session.get('odoo_username', 'inconnu')
    return User(uid=uid, username=username, database=db)
