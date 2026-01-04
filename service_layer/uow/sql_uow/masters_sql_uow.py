# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from app import app
from service_layer.uow.abstract_uow.masters_uow import MastersUoW
from infrastructure.adapters.sql.masters_adapter import MastersAdapter
import flask
from sqlalchemy.orm import scoped_session
DEFAULT_SESSION_FACTORY = app.config['DB_SESSION']
session_master = None

class MastersSQLUoW(MastersUoW):

    def __init__(self, session_factory=DEFAULT_SESSION_FACTORY):
        self.session_factory = session_factory
        self.session = None

    def __enter__(self):
        global session_master
        self.session = scoped_session(self.session_factory, scopefunc=flask._app_ctx_stack.__ident_func__)
        session_master = self.session
        self.masters = MastersAdapter(self.session)
        return super().__enter__()

    def __exit__(self, *args):
        super().__exit__(*args)
        self.session.close()

    def _commit(self):
        self.session.commit()

    def rollback(self):
        self.session.rollback()
