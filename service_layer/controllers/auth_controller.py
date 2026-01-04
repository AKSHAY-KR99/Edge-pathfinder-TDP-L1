# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

import os
# import hashlib
# import bcrypt
import binascii
# from flask_api import status
from functools import wraps
from datetime import timedelta
from flask import request
from flask_bcrypt import Bcrypt
from service_layer.controllers.sso_controller import validate_sso_token
from cryptography.fernet import Fernet

bcrypt = Bcrypt()


# def hash_password(password):
#     salt = bcrypt.gensalt()
#     #password is hashed using bcrypt
#     pwdhash = bcrypt.hashpw(password, salt)
#     pwdhash = binascii.hexlify(pwdhash)
#     return pwdhash.decode('ascii')
#
#
# def verify_password(stored_password, provided_password):
#     salt = bcrypt.gensalt()
#     #password decryption using bcrypt
#     hashed = bcrypt.hashpw(provided_password, salt)
#     return bcrypt.checkpw(stored_password, hashed)


def encrypt_user_password(password):
    # fernet = Fernet(key)
    # encMessage = fernet.encrypt(password.encode())
    # return encMessage.decode()
    return bcrypt.generate_password_hash(password).decode()


# def decrypt_user_password(encode_password, key):
#     fernet = Fernet(key)
#     decMessage = fernet.decrypt(encode_password.encode()).decode()
#     return decMessage


def verify_first_time_password(stored_password, provided_password):
    # key = app.config['ENCRYPT_KEY']
    # key = eval(f"b'{key}'")
    # db_password = decrypt_user_password(stored_password, key.encode())
    # return provided_password == db_password
    return bcrypt.check_password_hash(stored_password, provided_password)  # here stored_password:= hashed password


def login_required(func):
    @wraps(func)
    def verification_wrapper(*args, **kwargs):
        token = request.headers.get('USER-ACCESS-TOKEN', '')
        candidate_id = request.headers.get('CLIENT-ID','')
        token_length = len(token.split())
        if token_length == 1:
            # check_token = app.config['KV_STORE'].exists('pathfinder' + token)
            check_token = kwargs['kv_store'].exists('pathfinder' + token)
            if check_token:
                # Reset expiry time of token everytime api is called.
                kwargs['kv_store'].expire(
                    'pathfinder' + token,
                    timedelta(minutes=int(kwargs['kv_expiry']))
                )
                # get_token_info = app.config['KV_STORE'].get('pathfinder' + token)
                get_token_info = kwargs['kv_store'].get('pathfinder' + token)
                if get_token_info.decode('utf-8') == candidate_id.strip():
                    return func(*args, **kwargs)
                else:
                    return {'response': False, 'message': 'Token is not matched with candidate id'}, 401
            else:
                return {'response': False, 'message': 'Token is no longer valid'}, 401
        # Handling SSO tokens
        # SSO tokens format : 'Bearer {$token}'
        elif token_length > 1:
            print("SSO token received")
            try:
                tenant_id = request.headers.get('TENANT-ID','pathfinder-default')
                validate_sso_token(token,tenant_id)
            except:
                return {'response': False, 'message': 'Token is no longer valid'}, 401
            return func(*args, **kwargs)
                # print(f"Exception Occurred :{str(e)}")
        else:
            return {'response': False, 'message': 'No Token found in header'}, 401

    return verification_wrapper
