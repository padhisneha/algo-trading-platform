"""
Firebase Admin SDK initialization
"""
import firebase_admin
from firebase_admin import credentials, firestore, auth
from common.config import get_settings  # Remove 'backend.' prefix
import os

_db = None
_app = None


def initialize_firebase():
    """Initialize Firebase Admin SDK"""
    global _app, _db
    
    if _app is not None:
        return _app
    
    settings = get_settings()
    
    # Check if credentials file exists
    cred_path = settings.FIREBASE_CREDENTIALS_PATH
    if not os.path.exists(cred_path):
        raise FileNotFoundError(
            f"Firebase credentials not found at: {cred_path}\n"
            f"Please download service account key from Firebase Console"
        )
    
    # Initialize Firebase
    cred = credentials.Certificate(cred_path)
    _app = firebase_admin.initialize_app(cred)
    _db = firestore.client()
    
    print("✅ Firebase initialized successfully")
    return _app


def get_firestore():
    """Get Firestore client"""
    global _db
    
    if _db is None:
        initialize_firebase()
    
    return _db


def get_auth():
    """Get Firebase Auth"""
    if _app is None:
        initialize_firebase()
    
    return auth