import secrets

from werkzeug.security import generate_password_hash, check_password_hash

plain_password= "Admin@123"

hashed_password = generate_password_hash(plain_password,method='pbkdf2:sha256',salt_length=16)

print(hashed_password)


# Generate a strong Flask SECRET_KEY
print("SECRET_KEY:", secrets.token_hex(32))

# Generate a strong JWT_SECRET_KEY
print("JWT_SECRET_KEY:", secrets.token_hex(64))