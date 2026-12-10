import sqlite3
from crypto import decrypt_vector
import tenseal as ts
import time
from config import fullcount, parties_count
import json

def count():
    start = time.time()

    with sqlite3.connect("voting.db") as conn:
            cursor = conn.cursor()

    cursor.execute("""SELECT VoteId FROM votes_new limit 1""")       
    if(cursor.fetchone()):
        with open("context.tenseal", "rb") as file:
            context = ts.context_from(file.read())

        result = [0] * fullcount

        
        cursor.execute("SELECT Vote FROM Votes_new")
        votes = cursor.fetchall()

        for (vote_raw,) in votes:
            vote_enc = ts.bfv_vector_from(context, vote_raw)

            result += vote_enc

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
    
        
        end = time.time()
        
        print(f"Elapsed time: {end-start}")

        print(result_member)

        res_dicts = {
                "parties": parties,
                "result_member": result_member,
                "party_sum": party_sum
        
                    }

        print(f"The results are:\n {res_dicts}")
        choice = input("Do you wish to publish them? Y/N \n")

        if str(choice) == "Y":
            cursor.execute("""select vote from votes_new limit 1""")
            vote = cursor.fetchone()[0]
            vote_enc = ts.bfv_vector_from(context, vote)
            dec = decrypt_vector(vote_enc)
            print(dec)
            print("Results have been published")
            
            json_str = json.dumps(res_dicts, indent=4,ensure_ascii=False)
            with open("results.json","w",encoding="utf-8") as f:
                f.write(json_str)
            conn.close()
            return True 
        else:
            print("Results have been denied, nothing was published")

            return False
    else:
        return False

count()