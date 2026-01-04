# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from .database import Database
from sqlalchemy import create_engine
from sqlalchemy.pool import QueuePool


class PostgresDB(Database):

    __instance = None

    def __init__(
            self,
            **kwargs
    ):
        super().__init__()
        db_details = kwargs
        self.engine = create_engine(
            "postgresql://{}:{}@{}:{}/{}".format(
                db_details['username'],
                db_details['password'],
                db_details['host'],
                db_details['port'],
                db_details['db_name']
            ),
            isolation_level=db_details.get('isolation_level', 'SERIALIZABLE'),
            pool_size=int(db_details.get('pool_size', 20)),
            max_overflow=int(db_details.get('max_overflow', 0)),
            pool_recycle=int(db_details.get('pool_recycle', 3600)),
            #pool_pre_ping=bool(int(db_details.get('pool_pre_ping', True))),
            pool_pre_ping=bool(db_details.get('pool_pre_ping', True)),
            poolclass=QueuePool,
            connect_args={'sslmode': db_details.get('sslmode', 'disable')}
        )
        PostgresDB.__instance = self.engine

    def get_connection(self):
        if PostgresDB.__instance is None:
            PostgresDB()
        return PostgresDB.__instance
