from flask import Blueprint, redirect, render_template, request, url_for
from config import limiter, context, COUNT
from tools import chk_expiry, chk_perms, parties, abbreviations
import sqlite3
import logging
from crypto import encrypt_vector
from flask_limiter.util import get_remote_address

logger = logging.getLogger(__name__)
voting_bp = Blueprint("Voting", __name__)

@voting_bp.get("/voting")
@limiter.limit("6 per minute")
def get_voting_sheet():
    token = request.cookies.get("session_token")

    if(token == None or chk_expiry(token) == True or not chk_perms(token,1)):
        return redirect(url_for("login.login", error="expired"))

    return render_template(
        "voting.html",
        parties = parties,
        abbreviations = abbreviations
        )

@voting_bp.post("/submit_vote")
def submit_vote():
    token = request.cookies.get("session_token")

    if(chk_expiry(token) == True):
        return redirect(url_for("login.login", error="expired"))

    if(not chk_perms(token,1)):
        return redirect(url_for("login.login", error="no_acess"))  

    vote = request.form.get("vote")

    vote_type, vote_value = vote.split(":", 1)

    with sqlite3.connect("voting.db",isolation_level=None) as conn:
        cursor = conn.cursor() 

    cursor.execute("""SELECT COUNT(*) FROM Parties""")
    parties_count = cursor.fetchone()[0]
    
    cursor.execute("""SELECT COUNT(*) FROM Candidates""")
    candidate_count = cursor.fetchone()[0]
    fullcount = parties_count + candidate_count
    vote_temp = [0] * fullcount

    try:
        cursor.execute("""BEGIN IMMEDIATE""")

        cursor.execute("""UPDATE Voters SET has_voted = 1 WHERE Voter_Id = (SELECT Voter_id from Sessions WHERE session_token = ?);""", (token,))
        cursor.execute("""SELECT Voter_ID From Session_view WHERE session_token = ?""",(token,))
        ID = cursor.fetchone()

        cursor.execute("""DELETE FROM Sessions WHERE session_token = ?""",(token,))

        cursor.execute("""SELECT COUNT(VoteID) FROM Votes_new""")
        vote_count = cursor.fetchone()

        if(vote_count[0]+1 > COUNT):
            logging.warning("VOTES EXCEEDED LIMIT: %s", vote_count[0])
        

        if vote_type == "candidate":
            cursor.execute("""SELECT Candidate_id FROM Candidates WHERE Candidate_name = ?""", (vote_value,))
            candidate = cursor.fetchone()
            vote = candidate[0] # for at sikre os det er en kandidat
            vote_temp[vote + parties_count - 1] = 1
            vote_enc = encrypt_vector(context, vote_temp)
            cursor.execute(
            "INSERT INTO Votes_new (Vote,Timestamp) VALUES (?,(strftime('%Y-%m-%d %H:%M:%f', 'now')))", (sqlite3.Binary(vote_enc.serialize()),)
            ) 

        elif vote_type == "party":
            print(vote_value)
            cursor.execute("""SELECT party_id FROM Parties WHERE Party_name = ?""", (vote_value,))
            party = cursor.fetchone()
            vote = party[0] # for at sikre os det er en kandidat
            vote_temp[vote - 1] = 1
            vote_enc = encrypt_vector(context, vote_temp)
            cursor.execute(
            "INSERT INTO votes_new (Vote,Timestamp) VALUES (?,(strftime('%Y-%m-%d %H:%M:%f', 'now')))", (sqlite3.Binary(vote_enc.serialize()),)
            ) 

        else:
            cursor.execute("""ROLLBACK""")
            logging.warning("VOTE_REJECTED voter_id=%s", ID)
            return {"status": "error"}     

        cursor.execute("""COMMIT""")

        response = render_template(
        "confirmation.html"
         )

    except:
        cursor.execute("""ROLLBACK""")
        logging.warning("VOTE_FAILED ip=%s", get_remote_address)
        response = {"status": "error"} 

    finally:
        conn.close()

    return response