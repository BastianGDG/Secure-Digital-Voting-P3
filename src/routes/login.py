from flask import Blueprint, Flask, request, render_template, redirect, url_for
from config import LOGIN_MESSAGES, limiter
from tools import updateToken
from crypto import hashBcr, hashSha
import logging
import sqlite3

logger = logging.getLogger(__name__)
login_bp = Blueprint("login", __name__)

@login_bp.route("/login",methods=['GET','POST'])
@limiter.limit("10 per minute",methods=['POST'])
def handle_method_login():
    if request.method == 'GET':
        error = LOGIN_MESSAGES.get(request.args.get("error"))
        return render_template("login.html", error=error)

    elif request.method == 'POST':
        with sqlite3.connect("voting.db") as conn:
            cursor = conn.cursor()

            cpr_hash = hashSha(request.form["CPR"])
            password = request.form["Password"]

            cursor.execute("""SELECT password_hash FROM Voters_view WHERE (CPR_HASH = ? AND ELIGIBLE = TRUE) LIMIT 1;""",(cpr_hash,))
            password_user = cursor.fetchone()
            if(password_user):
                password_user = password_user[0]    
                salt = password_user[:29]
                password_input = (hashBcr(password,salt.encode('utf-8')))
                
            else:
                password_input = (hashBcr(password,None))

            password_input = password_input.decode()

            cursor.execute("""SELECT Voter_id FROM Voters_view WHERE (CPR_HASH = ? AND PASSWORD_HASH = ? AND ELIGIBLE = TRUE) LIMIT 1;""",(cpr_hash,password_input,))
            result = cursor.fetchone()

            if(result):
                result = result[0]
                
                cursor.execute("""SELECT Has_registered,Has_voted FROM VOTERS_VIEW WHERE Voter_id = ? LIMIT 1;""",(result,))
                row = cursor.fetchone()
                registered = row[0]
                voted = row[1]

                if voted:
                    return redirect(url_for("results_reciept.confirmation"))
                elif registered:
                    response = redirect(url_for("Authentication.handle_method_twofac"))
                else:
                    response = redirect(url_for("Authentication.handle_method_register"))

                logging.info("LOGIN_SUCCESS voter_id=%s ip=%s", result, request.remote_addr)
                response = updateToken(result,response)

                return response

            else:
                logging.info("LOGIN_FAIL ip=%s", request.remote_addr)
                return redirect(url_for("login.handle_method_login", error="no_access")) 

    else:
        return {"Status": "Not found", "Error": "404"}