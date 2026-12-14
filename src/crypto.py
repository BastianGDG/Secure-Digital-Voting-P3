import bcrypt
import hashlib
import tenseal as ts
import hmac
import os
from dotenv import load_dotenv

load_dotenv()

def hashBcr(password,salt):
    bytes = password.encode('utf-8')

    if not salt: 
        salt = bcrypt.gensalt()
    else:
        pass

    hash = bcrypt.hashpw(bytes, salt)

    return hash

def hashSha(password):
    password = str(password)

    hash_object = hashlib.sha256()

    hash_object.update(password.encode('utf-8'))

    hex_dig = hash_object.hexdigest()

    return hex_dig

def nullifierHash(id):
    id = str(id).encode('utf-8')
    
    secret = os.getenv("SECRET").encode('utf-8')
    
    sig = hmac.new(secret, id, hashlib.sha256).hexdigest()
    
    return sig

#   ↓↓      Homomorphic encryption      ↓↓     

def generate_context():
    context = ts.context(
        ts.SCHEME_TYPE.BFV,
        poly_modulus_degree=4096,
        plain_modulus=1032193
        )
    with open("context.tenseal", "wb") as file:
        file.write(context.serialize(save_secret_key=True))

def encrypt_vector(context, vector):
    encrypted_vector = ts.bfv_vector(context, vector)
    return encrypted_vector

def decrypt_vector(cipher):
    decrypted_vector = cipher.decrypt()
    return decrypted_vector
