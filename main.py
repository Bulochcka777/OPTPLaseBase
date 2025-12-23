import os
import sqlite3
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session,
    g,
    abort,
)
from forms import RegisterForm, LoginForm, ContactForm
from FDataBase import FDataBase
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps

app = Flask(__name__)
app.config.update(
    DATABASE=os.path.join(app.root_path, "flsite.db"),
    DEBUG=True,
    SECRET_KEY="change_this_to_env_secret_in_prod",
)


def connect_db():
    conn = sqlite3.connect(app.config["DATABASE"])
    conn.row_factory = sqlite3.Row
    return conn


def get_db():
    if not hasattr(g, "link_db"):
        g.link_db = connect_db()
    return g.link_db


@app.teardown_appcontext
def close_db(error):
    if hasattr(g, "link_db"):
        g.link_db.close()


def create_db():
    db = connect_db()
    with app.open_resource("sq_db.sql", mode="r") as f:
        db.cursor().executescript(f.read())
    db.commit()
    db.close()


@app.before_request
def load_db_object():
    g.dbase = FDataBase(get_db())


# Декоратор для проверки авторизации
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Для доступа к этой странице требуется авторизация', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


# ---- Routes ----
@app.route("/")
def index():
    # Главная страница
    return render_template("index.html")


@app.route("/home")
def home():
    # Редирект на главную
    return redirect(url_for("index"))


@app.route("/about")
def about():
    # Страница "О программе" - доступна всем
    return render_template("about.html")


@app.route("/analytics")
@login_required  # Требуется авторизация
def analytics():
    # Аналитика - только для авторизованных
    return render_template("analytics.html", result=None)


@app.route("/register", methods=["GET", "POST"])
def register():
    # Если уже авторизован, редирект на главную
    if 'user_id' in session:
        flash('Вы уже вошли в систему', 'info')
        return redirect(url_for('index'))
    
    form = RegisterForm()
    if form.validate_on_submit():
        username = form.username.data
        email = form.email.data
        pwd_hash = generate_password_hash(form.password.data)
        
        # Проверка на существующего пользователя
        existing_user = g.dbase.find_user(username)
        if existing_user:
            flash('Пользователь с таким именем уже существует', 'error')
            return render_template("register.html", form=form)
        
        ok = g.dbase.add_user(username, pwd_hash, email)
        if ok:
            flash('Регистрация успешна. Теперь вы можете войти в систему.', 'success')
            return redirect(url_for('login'))
        else:
            flash('Ошибка при регистрации. Попробуйте снова.', 'error')
    
    return render_template("register.html", form=form)


@app.route("/login", methods=["GET", "POST"])
def login():
    # Если уже авторизован, редирект на главную
    if 'user_id' in session:
        flash('Вы уже вошли в систему', 'info')
        return redirect(url_for('index'))
    
    form = LoginForm()
    if form.validate_on_submit():
        username = form.username.data
        password = form.password.data
        
        row = g.dbase.find_user(username)
        if row and check_password_hash(row["password"], password):
            session["user_id"] = row["id"]
            session["username"] = row["username"]
            flash('Вход выполнен успешно!', 'success')
            return redirect(url_for('analytics'))  # После входа - в аналитику
        else:
            flash('Неверный логин или пароль', 'error')
    
    return render_template("login.html", form=form)


@app.route("/logout")
def logout():
    if 'user_id' in session:
        username = session.get('username', '')
        session.clear()
        flash(f'Вы вышли из системы, {username}', 'info')
    else:
        flash('Вы не были авторизованы', 'info')
    
    return redirect(url_for('index'))


@app.route("/contact", methods=["GET", "POST"])
def contact():
    form = ContactForm()
    if form.validate_on_submit():
        # Сохраняем обращение в БД
        name = form.name.data
        email = form.email.data
        message = form.message.data
        
        # Добавьте в FDataBase метод add_contact_message если нужно
        # ok = g.dbase.add_contact_message(name, email, message)
        
        flash('Сообщение отправлено. Спасибо за обратную связь!', 'success')
        return redirect(url_for('contact'))
    
    return render_template("contact.html", form=form)


# Маршрут для просмотра профиля (только для авторизованных)
@app.route("/profile")
@login_required
def profile():
    user_id = session['user_id']
    user_data = g.dbase.get_user_by_id(user_id)
    
    if not user_data:
        flash('Пользователь не найден', 'error')
        session.clear()
        return redirect(url_for('login'))
    
    return render_template("profile.html", user=user_data)


# API эндпоинт для проверки статуса (для JavaScript)
@app.route("/api/check_auth")
def check_auth():
    return {
        'authenticated': 'user_id' in session,
        'username': session.get('username', '')
    }


# Обработчик 404
@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404


# Обработчик 500
@app.errorhandler(500)
def internal_server_error(e):
    return render_template('500.html'), 500


if __name__ == "__main__":
    # Если БД ещё не создавалась — создаём
    if not os.path.exists(app.config["DATABASE"]):
        create_db()
    
    # Дополнительно: создаем таблицу для контактов если нужно
    # db = connect_db()
    # db.execute('''CREATE TABLE IF NOT EXISTS contacts 
    #              (id INTEGER PRIMARY KEY AUTOINCREMENT,
    #               name TEXT NOT NULL,
    #               email TEXT NOT NULL,
    #               message TEXT NOT NULL,
    #               created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    # db.commit()
    # db.close()
    
    app.run(debug=True, port=5000)