# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

import rollbar
class QueueController:
    def __init__(self):
        from app import app
        self.broker = app.config["BROKER"]

    def PushSupplyPayload(self, task_name, payload, queue_name):
        try:
            self.broker.send_task(task_name, args=[payload], queue=queue_name)

        except BaseException as e:
            rollbar.report_exc_info()
