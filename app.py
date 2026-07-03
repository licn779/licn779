from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
import datetime
import os

app = Flask(__name__)
app.secret_key = "testvul123456"

# 数据库连接
def get_conn():
    conn = sqlite3.connect("user.db", check_same_thread=False)
    return conn

# 初始化数据表
def init_db():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute('DROP TABLE IF EXISTS user;')
    cur.execute('''
    CREATE TABLE user(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT
    )
    ''')
    # Administrator 超级管理员
    user_data = [
        ("Administrator", "admin123"),
        ("Admin", "123456"),
        ("user", "123456"),
        ("licn", "123456"),
        ("123", "123456")
    ]
    cur.executemany("INSERT INTO user(username,password) VALUES (?, ?)", user_data)
    conn.commit()
    conn.close()

with app.app_context():
    init_db()

# 登录页面（存在SQL注入漏洞）
@app.route('/', methods=["GET","POST"])
def login():
    err_msg = request.args.get("msg", "")
    if request.method == "POST":
        uname = request.form["username"]
        pwd = request.form["password"]
        # 高危漏洞：直接拼接用户输入
        sql = f"SELECT * FROM user WHERE username = '{uname}' AND password = '{pwd}'"
        conn = get_conn()
        res = conn.execute(sql).fetchone()
        conn.close()
        if res:
            session["login_user"] = res[1]
            return redirect(url_for("admin"))
        else:
            return redirect(url_for("login", msg="账号或密码错误"))
    return render_template("login.html", msg=err_msg)

# 后台首页
@app.route("/admin")
def admin():
    if "login_user" not in session:
        return redirect(url_for("login"))
    username = session["login_user"]
    is_admin = (username == "Administrator")
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    sys_info = {
        "当前用户": username,
        "用户身份": "超级管理员" if is_admin else "普通操作员",
        "登录时间": now,
        "项目路径": os.getcwd()
    }
    return render_template("index.html", user=username, sys_info=sys_info, is_admin=is_admin)

# 查看全部用户
@app.route("/userlist")
def userlist():
    if "login_user" not in session:
        return redirect(url_for("login"))
    username = session["login_user"]
    is_admin = (username == "Administrator")
    conn = get_conn()
    all_user = conn.execute("SELECT * FROM user").fetchall()
    conn.close()
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    sys_info = {
        "当前用户": username,
        "用户身份": "超级管理员" if is_admin else "普通操作员",
        "登录时间": now,
        "项目路径": os.getcwd()
    }
    return render_template("index.html", user=username, sys_info=sys_info, user_list=all_user, is_admin=is_admin)

# ========== 管理员功能1：删除用户 ==========
@app.route("/deluser/<int:uid>")
def deluser(uid):
    if "login_user" not in session:
        return redirect(url_for("login"))
    if session["login_user"] != "Administrator":
        return "权限不足，仅超级管理员可操作", 403
    conn = get_conn()
    conn.execute("DELETE FROM user WHERE id = ?", (uid,))
    conn.commit()
    conn.close()
    return redirect(url_for("userlist"))

# ========== 管理员功能2：新增用户 ==========
@app.route("/adduser", methods=["POST"])
def adduser():
    if "login_user" not in session:
        return redirect(url_for("login"))
    if session["login_user"] != "Administrator":
        return "权限不足，仅超级管理员可操作", 403
    new_user = request.form["new_username"]
    new_pwd = request.form["new_password"]
    try:
        conn = get_conn()
        conn.execute("INSERT INTO user(username,password) VALUES (?, ?)", (new_user, new_pwd))
        conn.commit()
    except:
        pass
    conn.close()
    return redirect(url_for("userlist"))

# ========== 管理员功能3：修改任意用户密码 ==========
@app.route("/editpwd", methods=["POST"])
def editpwd():
    if "login_user" not in session:
        return redirect(url_for("login"))
    if session["login_user"] != "Administrator":
        return "权限不足，仅超级管理员可操作", 403
    target_id = request.form["target_uid"]
    new_pwd = request.form["edit_pwd"]
    conn = get_conn()
    conn.execute("UPDATE user SET password = ? WHERE id = ?", (new_pwd, target_id))
    conn.commit()
    conn.close()
    return redirect(url_for("userlist"))

# 普通用户修改自己密码
@app.route("/changepwd", methods=["POST"])
def changepwd():
    if "login_user" not in session:
        return redirect(url_for("login"))
    new_pwd = request.form["newpwd"]
    username = session["login_user"]
    conn = get_conn()
    conn.execute("UPDATE user SET password = ? WHERE username = ?", (new_pwd, username))
    conn.commit()
    conn.close()
    return redirect(url_for("admin"))

# 计算器模块
@app.route("/calc", methods=["POST"])
def calc():
    if "login_user" not in session:
        return redirect(url_for("login"))
    a = request.form.get("num1", "0")
    b = request.form.get("num2", "0")
    op = request.form.get("op", "+")
    res = "计算失败"
    try:
        na = float(a)
        nb = float(b)
        if op == "+":
            res = na + nb
        elif op == "-":
            res = na - nb
        elif op == "*":
            res = na * nb
        elif op == "/":
            res = na / nb
    except Exception:
        res = "输入非法数字"
    username = session["login_user"]
    is_admin = (username == "Administrator")
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    sys_info = {
        "当前用户": username,
        "用户身份": "超级管理员" if is_admin else "普通操作员",
        "登录时间": now,
        "项目路径": os.getcwd()
    }
    return render_template("index.html", user=username, sys_info=sys_info, calc_res=res, is_admin=is_admin)

# 退出登录
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

if __name__ == '__main__':
    from waitress import serve
    print("==================== 网站服务器已启动 ====================")
    print("访问地址：http://127.0.0.1:5000")
    print("超级管理员账号：Administrator 密码：admin123")
    print("普通账号：Admin / user / licn / 123 密码统一123456")
    serve(app, host="0.0.0.0", port=5000, threads=8)
