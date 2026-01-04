# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

import abc
from domain.abstract_repositories.queue_repository import QueueRepository


class QueueUoW(abc.ABC):

    queue_repo: QueueRepository

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def collect_new_events(self):
        for pf in self.queue_repo.seen:
            while pf.events:
                yield pf.events.pop(0)
