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
        else:
            status = "Login to view candidates"
        return render_template(
            "index.html",
            closetime=CLOSE_TIME_STRING,
            status = status
        )

    app.register_blueprint(login_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(results_reciept_bp)
    app.register_blueprint(voting_bp)

    print(app.url_map)
    
    return app


# ----- Setup ------

<<<<<<< HEAD
def getCandidates():
    with sqlite3.connect("voting.db") as conn:
        cursor = conn.cursor()

    cursor.execute("""SELECT * FROM PARTIES_VIEW;""")

    temp = []

    for i in cursor:
        party = i[0] + " (" + i[1] + ")"
        temp.append(party)

    parties={}

    cursor.execute("""SELECT * FROM CANDIDATES_VIEW;""")

    for n in range(len(temp)):
        cand = []
        cursor.execute(f"""SELECT CANDIDATE_NAME FROM CANDIDATES_VIEW WHERE PARTY_ID = {n+1};""")
        for i in cursor:
            cand.append(i[0])
        parties[temp[n]] = cand

    return parties

def updateToken(result,response):

    with sqlite3.connect("voting.db") as conn:
        cursor = conn.cursor()
    token = secrets.token_urlsafe(32)

    cursor.execute("""SELECT * FROM session_view WHERE voter_id = ?""",(result,))

    if(cursor.fetchone()):
        cursor.execute("""UPDATE Sessions SET session_token = ?, created_at = datetime('now'), expires_at = datetime('now', '+1 hour') WHERE voter_id = ?;""", (token,result,))
    else:
        cursor.execute("""INSERT INTO Sessions (voter_id,session_token,has_voted,mfa_verified) VALUES (?,?,0,0)""",(result,token))

    conn.commit()

    response = response

    response.set_cookie(
            "session_token",
            token,
             httponly=True,
            #secure=True,
            samesite="Strict"
             )
    
    return response

def register(token,otp):
    print(f"Token: {token}")

    with sqlite3.connect("voting.db") as conn:
        cursor = conn.cursor()

    try:
        cursor.execute("""SELECT Voter_ID FROM Session_view WHERE ((session_token = ?) AND (has_voted = 0)) LIMIT 1;""",(token,))
        voterID = cursor.fetchone()
    except:
        voterID = None
    
    if (token is None) or (voterID is None):
        return redirect("/login")

    print(f"Voter ID: {voterID}")
    voterID = voterID[0]

    cursor.execute("""SELECT First_name, Last_name FROM Voters WHERE Voter_ID = ? LIMIT 1""",(voterID,))
    names = cursor.fetchone()

    first_name = names[0]
    last_name = names[1]

    otp = (pyotp.totp.TOTP(otp).provisioning_uri(name=f'{first_name+last_name}123@google.com', issuer_name='MitID'))

    conn.commit()
    conn.close()
    
    return render_template(
        "otp.html",
        onetimepass = otp
    )

def chk_perms(token,level):
    with sqlite3.connect("voting.db") as conn:
        cursor = conn.cursor()
    if level > 0:
        cursor.execute("SELECT Voter_ID FROM Session_view WHERE ((session_token = ?) AND (has_voted = 0) AND (MFA_VERIFIED = ?))",(token,level))
    else:
        cursor.execute("SELECT Voter_ID FROM Session_view WHERE ((session_token = ?) AND (has_voted = 0))",(token,))
    result = cursor.fetchone()
    conn.close()
    return result

def chk_expiry(token):
    with sqlite3.connect("voting.db") as conn:
        cursor = conn.cursor()

    cursor.execute("""SELECT expires_at from SESSION_VIEW WHERE session_token = ?""",(token,))
    expires_at = cursor.fetchone()

    if(not expires_at):
        # session doesnt exist
        return True

    expires_at = expires_at[0]

    expiry = datetime.strptime(expires_at, "%Y-%m-%d %H:%M:%S")
    now = datetime.now(timezone.utc).replace(tzinfo=None)

    if now >= expiry:
        cursor.execute("""UPDATE Voters SET MFA_VERIFIED = 0 WHERE voter_id = (SELECT Voter_ID from Session_view WHERE session_token = ?);""", (token,))
        return True
    else:
        # sesion not expired
        return False

def chk_mfa(token):
    with sqlite3.connect("voting.db") as conn:
        cursor = conn.cursor()
    cursor.execute("""SELECT voter_Id FROM SESSION_VIEW WHERE ((MFA_VERIFIED = 1) AND (sesion_token = ?));""", (token,))
    result = cursor.fetchone()

    if(result):
        # User has verified
        return True
    else:
        # User has not verifeid
        return False
    

@app.route("/",methods=['GET'])
def main():
    return render_template(
            "index.html"
            )

@app.route("/login",methods=['GET','POST'])
def handle_method_login():
    if request.method == 'GET': 
        return render_template(
        "login.html"
        )

    elif request.method == 'POST':
        with sqlite3.connect("voting.db") as conn:
            cursor = conn.cursor()

            cpr_hash = request.form["CPR"]
            password = request.form["Password"]

            cpr_hash = hashSha(cpr_hash)

            cursor.execute("""SELECT password_hash FROM Voters_view WHERE (CPR_HASH = ? AND ELIGIBLE = TRUE) LIMIT 1;""",(cpr_hash,))
            password_user = cursor.fetchone()

            if password_user == None:
                return {"Status": "Acess denied"}

            password_user = password_user[0]    

            salt = password_user[:29]

            password_input = (hashBcr(password,salt.encode('utf-8')))
            password_input = password_input.decode()

            cursor.execute("""SELECT Voter_id FROM Voters_view WHERE (CPR_HASH = ? AND PASSWORD_HASH = ? AND ELIGIBLE = TRUE) LIMIT 1;""",(cpr_hash,password_input,))
            result = cursor.fetchone()

            if(result):
                result = result[0]
                
                cursor.execute("""SELECT Has_registered FROM VOTERS_VIEW WHERE Voter_id = ? LIMIT 1;""",(result,))
                registered = cursor.fetchone()[0]

                if(registered == True):
                    response = make_response(redirect("/two_fac"))
                else:
                    response = make_response(redirect("/register"))

                response = updateToken(result,response)

                return response

            else:
                return {"Status": "Acess denied"}

    else:
        return {"Status": "Not found", "Error": "404"}

@app.route("/register",methods=['GET','POST'])
def handle_method_register():
    token = request.cookies.get("session_token")

    if(chk_expiry(token) == True):
        return(make_response(redirect("/login")))

    if(not chk_perms(token,0)):
        print("no perms")
        return(make_response(redirect("/")))

    otp = pyotp.random_base32()

    if request.method == 'GET':
        response = register(token,otp)
        return(response)
    
    elif request.method == 'POST':
        totp = request.form["TOTP"]

        if(otp.verify(totp)):
            with sqlite3.connect("voting.db") as conn:
                cursor = conn.cursor()
            cursor.execute("""SELECT voter_id FROM session_view WHERE session_token = ? LIMIT 1;""",(token,))
            VoterId = cursor.fetchone()

            if(not VoterId):
                return(make_response(redirect("/register")))

            VoterId = VoterId[0]

            cursor.execute("""UPDATE Voters SET OTP = ?, MFA_VERIFIED = 1 WHERE voter_id = ?;""", (otp,VoterId))
        else:
            return{"Error": "Wrong OTP"}
    else:
        return {"Status": "Not found", "Error": "404"}

@app.route("/two_fac",methods=['GET','POST'])
def handle_method_twofac():
    token = request.cookies.get("session_token")

    if(chk_expiry(token) == True):
        return(make_response(redirect("/login")))

    cursor.execute("SELECT Voter_ID WHERE ((session_token = ?) AND (has_voted = 0))",(token,))
        
    if(cursor.fetchone() == None):
            return(make_response(redirect("/")))

    if request.method == 'GET':
        return render_template(
            "twofac.html"
        )
    
    elif request.method == 'POST':
        token = request.cookies.get("session_token")
        hotp = request.form["HOTP"]

    else:
        return {"Status": "Not found", "Error": "404"}
    
@app.get("/voting")
def get_voting_sheet():
    token = request.cookies.get("session_token")

    if(chk_expiry(token) == True):
        return(make_response(redirect("/login")))

    parties = getCandidates()

    return render_template(
        "voting.html",
        parties = parties
        )

@app.post("/submit_vote")
def submit_vote():
        with sqlite3.connect("voting.db") as conn:
            cursor = conn.cursor() 

        token = request.cookies.get("session_token")

        if(chk_expiry(token) == True):
            return(make_response(redirect("/login")))
         
        if(cursor.fetchone() == None):
            return(make_response(redirect("/")))
        
        try:
<<<<<<< HEAD
            candidate = request.form.get("candidate")
            party = request.form.get("party")
            blank_vote = request.form.get("blank_vote")
            vote_choice = request.form.get("vote_choice")

            if (candidate and party) or (candidate and blank_vote) or (party and blank_vote):
                return {"status": "error", "message": "You can only select one option"}, 400

            if not candidate and not party and not blank_vote:
                return {"status": "error", "message": "No vote selected"}, 400
            
            if candidate:
                cursor.execute("""SELECT Candidate_id FROM Candidates WHERE Candidate_name = ?""", (candidate,))
                candidate = cursor.fetchone()
                if candidate is None:
                    return {"status": "error", "message": "Candidate not found"}, 400

                vote = candidate[0] # for at sikre os det er en kandidat
            
                cursor.execute(
                "INSERT INTO votes (candidate_id,party_id) VALUES (?,(SELECT party_id FROM Candidates WHERE Candidate_id = ?))",
                (vote,vote,)
                )  
                conn.commit() 

            elif party:
                party = request.form["party"]
                cursor.execute("""SELECT Party_id FROM Parties WHERE Party_name = ?""", (party,))
                party = cursor.fetchone() # fetchone() kalder funktionen og henter resultatet fra SQL.
                if party is None:
                    return {"status": "error", "message": "party not found"}, 400
                vote = party[0]
                cursor.execute(
                "INSERT INTO votes (party_id) VALUES (?)",
                    (vote,)
                    )
                conn.commit()

            else:
                if blank_vote != "true":
                    return {"status": "error", "message": "Invalid blank vote"}, 400
                 
                cursor.execute("INSERT INTO Votes DEFAULT VALUES")
                conn.commit()

        except Exception:
                conn.rollback()
                return {"status": "error"}, 500

        finally:
            conn.close()
            
        return render_template("confirmation.html")
            
@app.get("/register")
=======
            candidate = request.form["candidate"]
            cursor.execute("""SELECT Candidate_id FROM Candidates WHERE Candidate_name = ?""", (candidate,))
            candidate = cursor.fetchone()
            vote = candidate[0] # for at sikre os det er en kandidat
            
            cursor.execute(
            "INSERT INTO votes (candidate_id,party_id) VALUES (?,(SELECT party_id FROM Candidates WHERE Candidate_id = ?))",
            (vote,vote,)
            ) 

            cursor.execute("""UPDATE Sessions SET has_voted = 1 WHERE session_token = ?;""", (token))

        except:
            party = request.form["party"]
            cursor.execute("""SELECT Party_id FROM Parties WHERE Party_name = ?""", (party,))
            party = cursor.fetchone() # fetchone() kalder funktionen og henter resultatet fra SQL.
            vote = party[0]
            cursor.execute(
            "INSERT INTO votes (party_id) VALUES (?)",
                (vote,)
                )
            
        finally:
            conn.commit()
            conn.close()

        if vote is None:
            return{"status": "error"} # her ser vi lige om de har gemt
        
        else:
            return render_template(
            "confirmation.html",
                vote = vote
                )
        
@app.get("/reciept")
def confirmation():
    token = request.form["session_token"]
>>>>>>> 5c8574e3bf48f02fe3cc88d300bb32afa0899bfc

    if(chk_expiry(token) == True):
        return(make_response(redirect("/login")))

    return render_template(
        "confirmation.html"
    )

app.run(
    host="127.0.0.1",
    port=80,
    debug=True
=======
if __name__ == "__main__":
    create_app().run(
    host=HOST,
    port=PORT,
    ssl_context=("cert.pem", "key.pem"),
>>>>>>> c0619ddfdbe3bcd48b72a99b639599e73d5ae161
)
    