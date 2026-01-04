# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

import uuid
from datetime import timedelta
from domain.commands import auth_commands
from flask_restful import reqparse
from service_layer.message_buses.auth_message_bus import AuthMessageBus
from tenancy.tenancy_checker import fetch_tenant_auth
from service_layer.uow.sql_uow.auth_sql_uow import AuthSQLUoW
from service_layer.controllers.auth_controller import verify_first_time_password


def authenticate_user(user_details: dict, uow: AuthSQLUoW):
    with uow:
        fetch_user = uow.session.execute(
            "SELECT * FROM user_details WHERE username = :username AND active = true AND tenant_id = :tenant",
            dict(username=user_details['username'].strip().lower(),
                 tenant=reqparse.request.headers.get('TENANT-ID', 'pathfinder-default'))
        ).first()
        if fetch_user is not None:
            if fetch_user.verification is None or fetch_user.verification is False:
                return {'response': False, 'message': 'User not verified'}
            check_password = verify_first_time_password(fetch_user.password, user_details['password'].strip())
            if check_password:
                tenant = fetch_tenant_auth(fetch_user.tenant_id)
                token = uuid.uuid4().hex
                if tenant['response']:
                    store_result = tenant['kv_store'].setex(
                        'pathfinder' + token,
                        timedelta(minutes=int(tenant['kv_expiry'])),
                        value=fetch_user.candidate_id
                    )
                    if store_result == 1:
                        return {
                            'response': True,
                            'access_token': token,
                            'candidate_id': fetch_user.candidate_id,
                            'tenant_id': fetch_user.tenant_id,
                            'client_id': fetch_user.client_id
                        }
                    else:
                        return {'response': False, 'message': 'Token Update Failure'}
                else:
                    return {'response': False, 'message': tenant['message']}
            else:
                return {'response': False, 'message': 'Invalid Password'}
        else:
            return {'response': False, 'message': 'User not found'}


def forgot_pasword(payload: dict, uow: AuthSQLUoW):
    with uow:
        fetch_user = uow.session.execute(
            "SELECT candidate_id,verification,tenant_id,client_id "
            "FROM user_details WHERE username = :username and active = true AND tenant_id = :tenant",
            dict(username=payload['email_id'].strip().lower(),
                 tenant=reqparse.request.headers.get('TENANT-ID', 'pathfinder-default'))
        ).first()
        if fetch_user is not None:
            if fetch_user.verification is None or fetch_user.verification is False:
                return {'response': False, 'message': 'User not verified'}
            else:
                token = uuid.uuid4().hex
                tenant = fetch_tenant_auth(fetch_user.tenant_id)
                if tenant['response']:
                    store_result = tenant['kv_store'].setex(
                        'pathfinder_forgot_password' + token,
                        timedelta(minutes=int(tenant['kv_expiry'])),
                        value=fetch_user.candidate_id
                    )
                    if store_result == 1:
                        return {
                            'response': True,
                            'access_token': token,
                            'candidate_id': fetch_user.candidate_id,
                            'tenant_id': fetch_user.tenant_id,
                            'client_id': fetch_user.client_id
                        }
        else:
            return {'response': False, 'message': 'User not found'}


def forgot_password_verify_token(payload):
    tenant_id = payload['tenant_id']
    tenant = fetch_tenant_auth(tenant_id)
    check_token = tenant['kv_store'].exists('pathfinder_forgot_password' + payload['token'])
    if check_token:
        return {'response': True, 'message': 'token verified'}
    else:
        return {'response': False, 'message': 'Token is no longer valid'}


def create_user(payload: dict, message_bus: AuthMessageBus):
    cmd = auth_commands.CreateUser(
        **payload
    )
    message_bus.handle(cmd)


def update_user(payload: dict, message_bus: AuthMessageBus):
    cmd = auth_commands.UpdateUser(
        **payload
    )
    message_bus.handle(cmd)




