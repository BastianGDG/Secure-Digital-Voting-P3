import logging
from datetime import datetime
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from pathlib import Path
import tenseal as ts
from crypto import generate_context
import sqlite3

HOST = '127.0.0.1'
PORT = 443

LOGIN_MESSAGES = {
    "invalid":  "Wrong CPR number or password.",
    "expired":  "Your session has expired. Please log in again.",
    "no_access": "You don't have access to that page. Please log in.",
    "rate_limited": "Too many attempts. Please wait a minute and try again.",
}

CLOSE_TIME_STRING = "2026-11-13T00:00:00+01:00"
CLOSE_TIME = datetime.fromisoformat(CLOSE_TIME_STRING)

limiter = Limiter(key_func=get_remote_address)

logging.basicConfig(filename="voting.log",
                    format='%(asctime)s %(levelname)s %(name)s: %(message)s',
                    filemode='a')

logger = logging.getLogger()
logger.setLevel(logging.DEBUG)

# check if we have existing context for 
if Path("context.tenseal").exists() == False:
    generate_context()

# Open saved context
with open("context.tenseal", "rb") as file:
    context = ts.context_from(file.read())

with sqlite3.connect("voting.db") as conn:
    cursor = conn.cursor()
    
cursor.execute("""DELETE FROM SESSIONS""")
cursor.execute("""SELECT COUNT(ELIGIBLE) FROM Voters WHERE Eligible = 1;""")

COUNT = cursor.fetchone()[0]

cursor.execute("""SELECT COUNT(*) FROM Parties""")
parties_count = cursor.fetchone()[0]

cursor.execute("""SELECT COUNT(*) FROM Candidates""")
candidate_count = cursor.fetchone()[0]
fullcount = parties_count + candidate_count
vote_temp = [0] * fullcount

conn.commit()
conn.close()


