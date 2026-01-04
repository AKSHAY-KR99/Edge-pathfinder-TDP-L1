# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from service_layer.uow.abstract_uow.auth_uow import AuthUoW
from domain.commands import auth_commands
from domain.entities.user import User
from service_layer.controllers.auth_controller import encrypt_user_password
from app import app


def update_user_password(cmd: auth_commands.UpdatePassword, uow: AuthUoW):
    #key = app.config['ENCRYPT_KEY']
    password = encrypt_user_password(cmd.password)
    with uow:

        uow.auth.update_user_password(cmd.candidate_id,
            User(
                cmd.candidate_id,
                '',
                password,
                '',
                '',
                '',
                '',
                ''
            )
        )
        uow.commit()


def create_user_event(event: auth_commands.CreateUser, uow: AuthUoW, app_id: str = 'pf-prod'):
    #key = app.config['ENCRYPT_KEY']
    password = encrypt_user_password(event.candidate_id)
    with uow:
        uow.auth.create_user(
            User(
                event.candidate_id,
                event.email,
                password,
                True,
                True,
                event.tenant_id,
                event.client_id,
                app_id
            )
        )
        uow.commit()


def update_user_event(event: auth_commands.UpdateUser, uow: AuthUoW, app_id: str = 'pf-prod'):
    with uow:
        uow.auth.update_user(event.candidate_id, event.email)
        uow.commit()


EVENT_HANDLERS = {

}

COMMAND_HANDLERS = {
    auth_commands.UpdatePassword: update_user_password,
    auth_commands.CreateUser: create_user_event,
    auth_commands.UpdateUser: update_user_event
}
