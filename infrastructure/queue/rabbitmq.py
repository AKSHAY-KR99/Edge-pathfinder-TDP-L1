# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from .queue import Queue
from celery import Celery


class RabbitMQ(Queue):

    __instance = None

    def __init__(
            self,
            **kwargs
    ):
        super().__init__()
        self.queue_details = kwargs

    def get_connection(self):
        if RabbitMQ.__instance is None:
            celery_client = Celery(
                broker="amqp://{}:{}@{}:{}/{}".format(
                    self.queue_details['rabbitmq_username'],
                    self.queue_details['rabbitmq_password'],
                    self.queue_details['rabbitmq_host'],
                    self.queue_details['rabbitmq_port'],
                    self.queue_details['rabbitmq_vhost']
                )
            )
            celery_client.conf.update(
                CELERY_TASK_SERIALIZER=self.queue_details['celery_task_serializer'],
                CELERY_RESULT_SERIALIZER=self.queue_details['celery_result_serializer'],
                CELERY_ACCEPT_CONTENT=[self.queue_details['celery_accept_content']],
                CELERY_TIMEZONE=self.queue_details['celery_timezone'],
                CELERY_ENABLE_UTC=self.queue_details['celery_enable_utc']

            )
            RabbitMQ.__instance = celery_client

        return RabbitMQ.__instance
