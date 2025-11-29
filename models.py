# models.py
from flask_login import UserMixin

class User(UserMixin):
    def __init__(self, uid, username, database):
        # Flask-Login utilise self.id en interne
        self.id = str(uid)
        self.uid = uid
        self.username = username
        self.database = database

    def __repr__(self):
        return f"<User {self.username} (db={self.database}, uid={self.uid})>"
