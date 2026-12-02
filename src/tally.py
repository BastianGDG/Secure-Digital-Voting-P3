import sqlite3
from crypto import decrypt_vector
import tenseal as ts
import time


def tally():
    start = time.time()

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
        result = result + vote_enc

    result = result._decrypt()

    parties = result[:10]
    candidates = result[10:]

    print("result:", str(result))
    print("parties:", str(parties))
    print("candidates:", str(candidates))

    conn.commit()
    conn.close()

    end = time.time()
    print(f'Elapsed: {end - start:.2f} seconds')

    return parties,candidates