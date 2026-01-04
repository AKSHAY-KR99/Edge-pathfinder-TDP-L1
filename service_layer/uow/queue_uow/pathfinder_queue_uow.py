# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from app import app
from service_layer.uow.abstract_uow.queue_uow import QueueUoW
from infrastructure.adapters.queue.pathfinder_queue_adapter import PathfinderQueueAdapter


DEFAULT_QUEUE = app.config['QUEUE']
DEFAULT_TASKS = app.config['TASKS']


class PathfinderQueueUoW(QueueUoW):

    def __init__(
            self,
            queue_obj=DEFAULT_QUEUE,
            tasks=DEFAULT_TASKS
    ):
        self.queue_obj = queue_obj
        self.tasks = tasks
        self.tenant = None

    def __enter__(self):
        self.queue_conn = self.queue_obj
        self.tenant_id = self.tenant
        self.queue_repo = PathfinderQueueAdapter(self.queue_conn, self.tasks)
        return super().__enter__()

    def __exit__(self, *args):
        super().__exit__(*args)
