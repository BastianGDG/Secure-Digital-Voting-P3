import sqlite3
from crypto import decrypt_vector
import tenseal as ts

with open("context.tenseal", "rb") as file:
    context = ts.context_from(file.read())

with sqlite3.connect("voting.db") as conn:
        cursor = conn.cursor()

cursor.execute("""SELECT COUNT(*) FROM Parties""")
parties_count = cursor.fetchone()[0]
    
cursor.execute("""SELECT COUNT(*) FROM Candidates""")
candidate_count = cursor.fetchone()[0]
fullcount = parties_count + candidate_count
result = [0] * fullcount

cursor.execute("SELECT Vote FROM Votes_new")
votes = cursor.fetchall()

for (vote_raw,) in votes:
    vote_enc = ts.bfv_vector_from(context, vote_raw)

result_dec = result._decrypt()

print("result:", str(result_dec))

conn.commit()
conn.close()