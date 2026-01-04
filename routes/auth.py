# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from flask import request
from flask_api import status
from flask_restful import Resource
from marshmallow import ValidationError

from bootstrap import auth_bootstrap
from bootstrap.app_response import get_response
from service_layer.input_validations import auth_validations
from service_layer.services import auth_service
from domain.commands import auth_commands


message_bus = auth_bootstrap.bootstrap()


class HealthCheck(Resource):

    def get(self):
        return get_response(), 200


class Authenticate(Resource):

    def post(self):
        try:
            schema = auth_validations.AuthenticateSchema()
            payload = schema.load(request.get_json())
            credentials = payload
            result = auth_service.authenticate_user(credentials, message_bus.uow)
            if result['response'] is False:
                return result, 202
            return result, 200
        except ValidationError as err:
            return {'response': 'failure', 'message': err.messages}, status.HTTP_400_BAD_REQUEST


class ForgotPassword(Resource):

    def post(self):
        payload = request.get_json()
        result = auth_service.forgot_pasword(payload, message_bus.uow)
        if result['response'] is False:
            return result, 202
        return result, 200


class ForgotPasswordVerifyToken(Resource):

    def post(self):
        payload = request.get_json()
        result = auth_service.forgot_password_verify_token(payload)
        if result['response'] is False:
            return result, 202
        return result, 200


class ResetPassword(Resource):

    def post(self, *args, **kwargs):
        cmd = auth_commands.UpdatePassword(
            **request.get_json()
            )
        message_bus.handle(cmd)
        return {'response': 'success'}, 201
