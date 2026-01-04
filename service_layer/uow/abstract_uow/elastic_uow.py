# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

import abc
from domain.abstract_repositories.elastic_repository import ElasticRepository


class ElasticUoW(abc.ABC):

    elastic_repo: ElasticRepository

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def collect_new_events(self):
        for pf in self.elastic_repo.seen:
            while pf.events:
                yield pf.events.pop(0)
