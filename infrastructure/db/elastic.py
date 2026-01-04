# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from .database import Database
from elasticsearch7 import Elasticsearch


class Elastic(Database):

    __instance = None

    def __init__(
            self,
            **kwargs
    ):
        super().__init__()
        self.es = Elasticsearch(hosts=kwargs['host'])
        Elastic.__instance = self.es

    def get_connection(self):
        if Elastic.__instance is None:
            Elastic()
        return Elastic.__instance
