# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

import jwt
from app import app
from keycloak.keycloak_openid import KeycloakOpenID
import rollbar



def validate_sso_token(token,tenant_id):  # validation for keycloak tokens
    try:
        print("validating sso token")
        keycloak_config = eval(str(app.config['KEYCLOAK_TENANT_CONFIGS'])).get(tenant_id, {})
        KEYCLOAK_OPENID_CLIENT = KeycloakOpenID(server_url=app.config['KEYCLOAK_BASE_URL'],
                                                client_id=keycloak_config.get('client_id'),
                                                client_secret_key=keycloak_config.get('client_secret'),
                                                realm_name=keycloak_config.get('realm_name')
                                                )
        KEYCLOAK_PUBLIC_KEY = "-----BEGIN PUBLIC KEY-----\n" + KEYCLOAK_OPENID_CLIENT.public_key() + "\n-----END PUBLIC KEY-----"
        options = {"verify_signature": True, "verify_aud": True, "verify_exp": True}
        token_info = KEYCLOAK_OPENID_CLIENT.decode_token(token.split()[-1], key=KEYCLOAK_PUBLIC_KEY, options=options)
        print(token_info)
        print("SSO Token validated")
    except Exception as e:
        rollbar.report_exc_info()
        print(f"*******************Exception on SSO token validation :{str(e)}***************************")
        raise AuthError({
            "code": "invalid_token",
            "description": "Token has expired"
        }, 401)


class AuthError(Exception):
    def __init__(self, error, status_code):
        self.error = error
        self.status_code = status_code


# Checking token format
def validate_bearer_token_format(auth_token):
    parts = auth_token.split()

    if parts[0].lower() != "bearer":
        raise AuthError({"code": "invalid_header",
                         "description":
                             "Authorization header must start with"
                             " Bearer"}, 401)
    if len(parts) == 1:
        raise AuthError({"code": "invalid_header",
                         "description": "Token not found"}, 401)
    if len(parts) > 2:
        raise AuthError({"code": "invalid_header",
                         "description":
                             "Authorization header must be"
                             " Bearer token"}, 401)
    token = parts[1]
    print("Token format validated")
    return token


# def validate_sso_token(token):
#     token = validate_bearer_token_format(token)
#     print("Token format is validated !")
#     validated_token = validate_jwt(token)
#     print(f"validated token :{validated_token} ")
#     return validated_token


# Decoding jwt and validating claims
def validate_jwt(auth_token):
    try:
        jwt_signing_key = get_signing_key(auth_token)
        payload = jwt.decode(
            auth_token,
            jwt_signing_key,
            algorithms=app.config['AUTH0_ALGORITHM'],
            audience=app.config['AUTH0_AUDIENCE'],
            issuer="https://" + str(app.config['AUTH0_DOMAIN']) + "/"
        )
        print(f"jwt_payload:{payload}")
    except Exception as e:
        print(f"Exception Occurred :{str(e)}")
        raise AuthError({
            "code": "invalid_token",
            "description": "Bad credentials : " + e.__str__()
        }, 401)
        return

    return payload


# Fetching public & private keys for token decoding
def get_signing_key(token):
    try:
        jwks_client = jwt.PyJWKClient("https://" + str(app.config['AUTH0_DOMAIN']) + "/.well-known/jwks.json")
        return jwks_client.get_signing_key_from_jwt(token).key
    except Exception as error:
        print(f"Exception Occurred :{str(error)}")
        raise AuthError({
            "code": "signing_key_unavailable",
            "description": "Unable to verify credentials : " + error.__str__(),
        }, 401)
