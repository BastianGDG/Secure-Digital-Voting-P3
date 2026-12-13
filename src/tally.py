import sqlite3
from crypto import decrypt_vector
import tenseal as ts
import time
from config import fullcount, parties_count
import json
import math

def count():
    print("Performance mode")
    print("1: Light (≈500MB of ram)")
    print("2: Normal (≈1.5GB of ram)")
    print("3: Heavy (≈5GB of ram)")
    mode = input('Select mode:')

    # vpr = votes per round
    match mode:
        case 1:
            vpr = 2674
        case 2:
            vpr = 8021
        case _:
            vpr = 26738

    start = time.time()

    with sqlite3.connect("voting.db") as conn:
            cursor = conn.cursor()

    cursor.execute("""SELECT Vote_Id FROM votes limit 1""")       
    if(cursor.fetchone()):
        with open("context.tenseal", "rb") as file:
            context = ts.context_from(file.read())

        result = [0] * fullcount

        
        cursor.execute("""SELECT MAX(VOTE_ID) FROM Votes""")
        votecount = cursor.fetchone()[0]

        for round in range(math.ceil(votecount/vpr)):
            cursor.execute("""SELECT Vote_ID, Vote FROM Votes WHERE Vote_ID > ? AND Vote_ID <= ?""",(vpr*round, vpr*(round+1)))
            votes = cursor.fetchall()
            for (voteid, vote_raw,) in votes:
                if vote_raw is None:
                    continue

                vote_enc = ts.bfv_vector_from(context, vote_raw)
                result += vote_enc

                if voteid == votecount:
                    break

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
        
        print(f"Elapsed time: {end-start:.3f}")
        conn.close()      

        res_dicts = {
                "parties": parties,
                "result_member": result_member,
                "party_sum": party_sum
        
                    }

        print(f"The results are:\n {res_dicts}")
        choice = input("Do you wish to publish them? Y/N \n")

        if str(choice) == "Y":
            json_str = json.dumps(res_dicts, indent=4,ensure_ascii=False)
            with open("results.json","w",encoding="utf-8") as f:
                f.write(json_str)
            conn.close()
            print("Results have been published")
            return True 
        else:
            print("Results have been denied, nothing was published")

            return False
    else:
        return False

count()