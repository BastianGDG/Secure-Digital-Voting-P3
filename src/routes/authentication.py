from flask import request, redirect, render_template, url_for, Blueprint
from tools import chk_perms, chk_expiry, register, updateToken
from config import limiter
import logging
import sqlite3
import pyotp

logger = logging.getLogger(__name__)
auth_bp = Blueprint("Authentication", __name__)

@auth_bp.route("/register",methods=['GET','POST'])
@limiter.limit("10 per minute",methods=['POST'])
def handle_method_register():
    token = request.cookies.get("session_token")

    if chk_expiry(token):
        return redirect(url_for("login.handle_method_login", error="expired" if token else "login.handle_method_login"))

    if(not chk_perms(token,0)):
        return redirect(url_for("login.handle_method_login", error="no_access"))

    with sqlite3.connect("voting.db") as conn:
        cursor = conn.cursor()

    cursor.execute("""SELECT has_registered FROM voters_view WHERE Voter_ID = ((SELECT Voter_ID FROM Session_VIEW WHERE session_token = ?));""",(token,))
    if(cursor.fetchone()[0] == 1):
        return(redirect(url_for("Authentication.handle_method_twofac")))

    cursor.execute("""SELECT voter_id FROM session_view WHERE session_token = ? LIMIT 1;""",(token,))
    VoterId = cursor.fetchone()

    if(not VoterId):
        return redirect(url_for("login.handle_method_login", error="no_access"))

    VoterId = VoterId[0]

    cursor.execute("""SELECT OTP FROM Voters_view WHERE Voter_id = ?""",(VoterId,))
    totp = cursor.fetchone()[0]

    if totp is None:
        totp = pyotp.random_base32()
        cursor.execute("""UPDATE Voters SET OTP = ? WHERE voter_id = ?;""", (totp,VoterId))
        conn.commit()
    else:
        pass

    if request.method == 'GET':
        response = register(token,totp,error=None)
        return(response)
    
    elif request.method == 'POST':
        otp = request.form["OTP"]

        if(pyotp.TOTP(totp).verify(otp)):
            cursor.execute("""UPDATE Voters SET has_registered = 1 WHERE voter_id = ?""", (VoterId,))
            cursor.execute("""UPDATE Sessions SET mfa_verified = 1 WHERE voter_id = ?""", (VoterId,))
            
            conn.commit()
            conn.close()

            return(updateToken(VoterId,redirect(url_for("Voting.get_voting_sheet"))))
        else:
            conn.close()
            response = register(token,totp,error="Incorrect code. Please try again with the current code from your app.")
            return(response)
    else:
        conn.close()
        response = register(token,totp,error="Incorrect code. Please try again with the current code from your app.")
        return(response)

@auth_bp.route("/two_fac",methods=['GET','POST'])
@limiter.limit("10 per minute",methods=['POST'])
def handle_method_twofac():
    token = request.cookies.get("session_token")

    if(chk_expiry(token) == True):
        return redirect(url_for("login.handle_method_login", error="expired"))

    if(not chk_perms(token,0)):
        return(redirect(url_for("Authentication.handle_method_register")))

    with sqlite3.connect("voting.db") as conn:
            cursor = conn.cursor()

    cursor.execute("SELECT Voter_ID FROM Session_view WHERE (session_token = ?)",(token,))

    voterID = cursor.fetchone()

    if(not voterID):
        return redirect(url_for("login.handle_method_login", error="no_access"))

    voterID = voterID[0]
    
    if request.method == 'GET':
        conn.close()
        return render_template(
            "twofac.html"
        )
    
    elif request.method == 'POST':
        otp = request.form["OTP"]

        cursor.execute("""SELECT OTP From Voters_view WHERE((Voter_id = ?) AND (Has_voted = 0))""",(voterID,))
        totp = cursor.fetchone()[0]

        if(not totp):
            return(redirect(url_for("Authentication.handle_method_register")))
        
        logging.info("%s",pyotp.TOTP(totp).now())

        if(pyotp.TOTP(totp).verify(otp)):
            cursor.execute("""UPDATE Sessions SET mfa_verified = 1 WHERE voter_id = ?""", (voterID,))
            conn.commit()
            conn.close()

            response = redirect(url_for("Voting.get_voting_sheet")) 

            return(updateToken(voterID,response))

        else:
            return render_template(
                "twofac.html",
                error="Incorrect code. Codes change every 30 seconds, so make sure you use the current one."
            )
    else:
        return {"Status": "Not found", "Error": "404"}