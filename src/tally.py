import sqlite3
from crypto import decrypt_vector
import tenseal as ts
import time

def count():
    start = time.time()


    with sqlite3.connect("voting.db") as conn:
            cursor = conn.cursor()

    cursor.execute("""SELECT VoteId FROM votes_new limit 1""")       
    if(cursor.fetchone()):
        with open("context.tenseal", "rb") as file:
            context = ts.context_from(file.read())

        cursor.execute("""SELECT COUNT(party_id) FROM Parties""")
        parties_count = cursor.fetchone()[0]
            
        cursor.execute("""SELECT COUNT(candidate_id) FROM Candidates""")
        candidate_count = cursor.fetchone()[0]
        fullcount = parties_count + candidate_count
        result = [0] * fullcount

        cursor.execute("SELECT Vote FROM Votes_new")
        votes = cursor.fetchall()

        for (vote_raw,) in votes:
            vote_enc = ts.bfv_vector_from(context, vote_raw)
            result = result + vote_enc

        result = result._decrypt()

        parties = result[:parties_count]
        candidates = result[parties_count:]

        #print("result:", str(result))
        #print("parties:", str(parties))
        #print("candidates:", str(candidates))

        party_sum = []

        for i in range(parties_count):
            #print(i)
            cursor.execute("""SELECT candidate_id FROM CANDIDATES WHERE PARTY_ID = ?""",(i+1,))
            party_sum.append(0)
            party_sum[i] += parties[i]
            for (id,) in cursor.fetchall():
                #print(id)
                #print(party_sum)
                party_sum[i] += candidates[id-1]

        cursor.execute("SELECT candidate_id, candidate_name FROM Candidates")
        result_member = {name: candidates[cid - 1] for cid, name in cursor.fetchall()}

        conn.commit()
        conn.close()
        
        end = time.time()
        
        print(f"Elapsed time: {start-end}")
        
        return parties, result_member, party_sum
    else:
        return None, None

count()