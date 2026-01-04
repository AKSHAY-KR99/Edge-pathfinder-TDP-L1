# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from .database import Database
from .postgresql import PostgresDB
from .elastic import Elastic


class DBInterface:

    def __init__(self, db: dict):
        db_obj = eval('self.{}_obj(db)'.format(db['db_type']))
        self.db_interface = self._get_connection_obj(db_obj)

    def _get_connection_obj(self, conn: Database):
        return conn.get_connection()

    def postgresql_obj(self, db):
        return PostgresDB(**db)

    def elastic_obj(self, db):
        return Elastic(**db)

