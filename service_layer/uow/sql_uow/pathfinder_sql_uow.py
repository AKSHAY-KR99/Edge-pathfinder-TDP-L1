# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from app import app
from service_layer.uow.abstract_uow.pathfinder_uow import PathfinderUoW
from infrastructure.adapters.sql.pathfinder_adapter import PathfinderAdapter
import flask
from sqlalchemy.orm import scoped_session
DEFAULT_SESSION_FACTORY = app.config['DB_SESSION']
session_pf = None

class PathfinderSQLUoW(PathfinderUoW):

    def __init__(self, session_factory=DEFAULT_SESSION_FACTORY):
        self.session_factory = session_factory
        self.session = None

    def __enter__(self):
        global session_pf
        # we are using scoped_session as proxy of session
        self.session = scoped_session(self.session_factory, scopefunc=flask._app_ctx_stack.__ident_func__)
        session_pf = self.session
        self.pathfinder = PathfinderAdapter(self.session)
        return super().__enter__()

    def __exit__(self, *args):
        super().__exit__(*args)
        self.session.close() # scoped_session has function .close(); but .remove() is the ultimate

    def _commit(self):
        self.session.commit()

    def rollback(self):
        self.session.rollback()
