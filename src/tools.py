import sqlite3
import secrets
import logging
from config import logger
from datetime import datetime
import pyotp
from flask import render_template, redirect
from zoneinfo import ZoneInfo

def getCandidates():
    with sqlite3.connect("voting.db") as conn:
        cursor = conn.cursor()

    cursor.execute("""SELECT * FROM PARTIES_VIEW;""")

    temp = []

    for i in cursor:
        party = i[0]
        temp.append(party)

    parties={}

    for n in range(len(temp)):
        cand = []
        cursor.execute(f"""SELECT CANDIDATE_NAME FROM CANDIDATES_VIEW WHERE PARTY_ID = {n+1};""")
        for i in cursor:
            cand.append(i[0])
        parties[temp[n]] = cand

    cursor.execute("""SELECT ABBREVIATION FROM PARTIES_VIEW;""")
    abbreviations = []

    for i in cursor:
        abbreviations.append(i[0])

    return parties, abbreviations

def updateToken(result,response):

    with sqlite3.connect("voting.db") as conn:
        cursor = conn.cursor()

    token = secrets.token_urlsafe(32)

    cursor.execute("""SELECT * FROM session_view WHERE ((voter_id = ?) AND ((Select has_voted FROM Voters WHERE Voter_id = ?) = 0))""",(result,result,))

    if(cursor.fetchone()):
        cursor.execute("""UPDATE Sessions SET 
                session_token = ?, 
                created_at = datetime('now', '+1 hour'), 
                expires_at = datetime('now', '+1 hour', '+5 minute') 
        WHERE voter_id = ?;""", (token,result,))
    else:
        cursor.execute("""INSERT INTO Sessions 
            (voter_id,session_token,mfa_verified,created_at,expires_at) 
        VALUES 
            (?,?,0,datetime('now', '+1 hour'),datetime('now', '+1 hour', '+5 minute'))""",(result,token))

    conn.commit()
    conn.close()

    response = response

    response.set_cookie(
            "session_token",
            token,
             httponly=True,
            secure=True,
            samesite="Strict"
             )
    
    return response

def register(token,totp,error=None):
    print(f"Token: {token}")

    with sqlite3.connect("voting.db") as conn:
        cursor = conn.cursor()

    try:
        cursor.execute("""SELECT Voter_ID FROM Session_view WHERE (session_token = ?) LIMIT 1;""",(token,))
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

    totp = (pyotp.totp.TOTP(str(totp)).provisioning_uri(name=f'{first_name+last_name}123@google.com', issuer_name='MitID'))

    conn.commit()
    conn.close()
         
    logging.info("VOTER REGISTERED voter_id=%s", voterID)

    return render_template(
        "otp.html",
        onetimepass=totp,
        error=error
    )

def chk_perms(token,level):
    with sqlite3.connect("voting.db") as conn:
        cursor = conn.cursor()
    if level > 0:
        cursor.execute("""SELECT Voter_ID FROM Session_view WHERE session_token = ? AND MFA_VERIFIED = ? AND (
                    SELECT has_voted FROM Voters WHERE Voters.voter_id = Session_view.Voter_ID) = 0;""",(token,level))
    else:
        cursor.execute("""SELECT Voter_ID FROM Session_view WHERE session_token = ? AND (
                    SELECT has_voted FROM Voters WHERE Voters.voter_id = Session_view.Voter_ID) = 0;""",(token,))
    result = cursor.fetchone()
    conn.close()
    return result

def chk_expiry(token):
    with sqlite3.connect("voting.db") as conn:
        cursor = conn.cursor()

    cursor.execute("""SELECT expires_at,voter_id from SESSION_VIEW WHERE session_token = ? LIMIT 1""",(token,))
    row = cursor.fetchone()

    if(not row):
        # session doesnt exist
        
        conn.close()
        return True

    expiry = row[0]
    voter_id = row[1]

    expiry = datetime.strptime(expiry, "%Y-%m-%d %H:%M:%S")
    now = datetime.now(ZoneInfo("Europe/Copenhagen")).replace(tzinfo=None)

    if now >= expiry:
        logging.debug("COOKIE EXPIRED FOR SESSION: session_id=%s",voter_id)
        cursor.execute("""UPDATE Sessions SET MFA_VERIFIED = 0 WHERE session_token = ?;""", (token,))
        conn.commit()
        conn.close()
        return True
    else:
        # sesion not expired

        conn.close()
        return False

parties,abbreviations = getCandidates()