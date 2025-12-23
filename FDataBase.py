import sqlite3
import time
import math

class FDataBase:
    def __init__(self, db):
        self.__db = db
        self.__cur = db.cursor()

    # Users
    def add_user(self, username, password, email=None):
        try:
            self.__cur.execute("INSERT INTO users (username, password, email) VALUES (?, ?, ?)",
                               (username, password, email))
            self.__db.commit()
            return True
        except sqlite3.IntegrityError:
            return False
        except sqlite3.Error as e:
            print("DB error add_user:", e)
            return False

    def find_user(self, username):
        try:
            self.__cur.execute("SELECT id, username, password, email FROM users WHERE username = ? LIMIT 1", (username,))
            return self.__cur.fetchone()
        except sqlite3.Error as e:
            print("DB error find_user:", e)
            return None
