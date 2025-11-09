import random
import pymongo
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash
import config

# Initialize MongoDB client and collections
_client = pymongo.MongoClient(config.MONGO_URI, serverSelectionTimeoutMS=5000)
_db = _client[config.MONGO_DB_NAME]
_users = _db.users
_otps = _db.otps


def create_user(email: str, password: str, name: str = None) -> dict:
    """Create a new user. Password will be hashed."""
    if _users.find_one({'email': email}):
        raise ValueError('User already exists')
    password_hash = generate_password_hash(password)
    user = {
        'email': email,
        'password_hash': password_hash,
        'name': name or '',
        'created_at': datetime.utcnow(),
        'verified': False
    }
    _users.insert_one(user)
    return user


def find_user_by_email(email: str):
    return _users.find_one({'email': email})


def verify_password(email: str, password: str) -> bool:
    user = find_user_by_email(email)
    if not user:
        return False
    return check_password_hash(user.get('password_hash',''), password)


def _generate_otp_code() -> str:
    return f"{random.randint(0,999999):06d}"


def set_otp_for_email(email: str, ttl_minutes: int = 5) -> str:
    otp = _generate_otp_code()
    expires_at = datetime.utcnow() + timedelta(minutes=ttl_minutes)
    _otps.update_one({'email': email}, {'$set': {'otp': otp, 'expires_at': expires_at}}, upsert=True)
    return otp


def verify_otp_for_email(email: str, code: str) -> bool:
    now = datetime.utcnow()
    row = _otps.find_one({'email': email, 'otp': code})
    if not row:
        return False
    if row.get('expires_at') < now:
        return False
    # OTP valid; remove it and mark user verified
    _otps.delete_one({'_id': row['_id']})
    _users.update_one({'email': email}, {'$set': {'verified': True}})
    return True
