# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from .queue import Queue
from .rabbitmq import RabbitMQ


class QueueInterface:

    def __init__(self, queue: dict):
        queue_obj = eval('self.{}_obj(queue)'.format(queue['queue_type']))
        self.queue_interface = self._get_connection_obj(queue_obj)

    def _get_connection_obj(self, conn: Queue):
        return conn.get_connection()

    def rabbitmq_obj(self, queue):
        return RabbitMQ(**queue)
