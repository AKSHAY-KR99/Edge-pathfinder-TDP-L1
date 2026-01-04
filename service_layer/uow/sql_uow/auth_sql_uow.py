# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from app import app
from service_layer.uow.abstract_uow.auth_uow import AuthUoW
from infrastructure.adapters.sql.auth_adapter import AuthAdapter
import flask
from sqlalchemy.orm import scoped_session


DEFAULT_SESSION_FACTORY = app.config['GLOBAL_DB_SESSION']
session_auth = None

class AuthSQLUoW(AuthUoW):

    def __init__(self, session_factory=DEFAULT_SESSION_FACTORY):
        self.session_factory = session_factory
        self.session = None

    def __enter__(self):
        global session_auth
        self.session = scoped_session(self.session_factory, scopefunc=flask._app_ctx_stack.__ident_func__)
        session_auth = self.session
        self.auth = AuthAdapter(self.session)
        return super().__enter__()

    def __exit__(self, *args):
        super().__exit__(*args)
        self.session.close()

    def _commit(self):
        self.session.commit()

    def rollback(self):
        self.session.rollback()
