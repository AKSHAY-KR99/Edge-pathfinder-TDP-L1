# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

import rollbar
from domain.abstract_repositories.queue_repository import QueueRepository


class PathfinderQueueAdapter(QueueRepository):

    def __init__(self, queue, tasks):
        super().__init__()
        self.queue = queue
        self.tasks = tasks

    def _publish_skill_update_task(self, payload: dict):
        try:
            self.queue.send_task(
                self.tasks['skill_update_task'], args=[payload], queue=self.tasks['supply_update_queue']
            )
        except Exception as e:
            rollbar.report_exc_info()

    def _publish_skill_delete_task(self, payload: dict):
        try:
            self.queue.send_task(
                self.tasks['skill_delete_task'], args=[payload], queue=self.tasks['supply_update_queue']
            )
        except Exception as e:
            rollbar.report_exc_info()

    def _publish_project_update_task(self, payload: dict):
        try:
            self.queue.send_task(
                self.tasks['project_section_task'], args=[payload], queue=self.tasks['supply_update_queue']
            )
        except Exception as e:
            rollbar.report_exc_info()

    def _publish_certificate_update_task(self, payload: dict):
        try:
            self.queue.send_task(
                self.tasks['certificate_task'], args=[payload], queue=self.tasks['supply_update_queue']
            )
        except Exception as e:
            rollbar.report_exc_info()

    def _publish_certificate_delete_task(self, payload: dict):
        try:
            self.queue.send_task(
                self.tasks['certificate_delete_task'], args=[payload], queue=self.tasks['supply_update_queue']
            )
        except Exception as e:
            rollbar.report_exc_info()

    def _publish_work_exp_update_task(self, payload: dict):
        try:
            self.queue.send_task(
                self.tasks['work_experience_update_task'], args=[payload], queue=self.tasks['supply_update_queue']
            )
        except Exception as e:
            rollbar.report_exc_info()

    def _publish_work_exp_delete_task(self, payload: dict):
        try:
            self.queue.send_task(
                self.tasks['work_experience_delete_task'], args=[payload], queue=self.tasks['supply_update_queue']
            )
        except Exception as e:
            rollbar.report_exc_info()

    def _publish_applicable_titles_update_task(self, payload: dict):
        try:
            self.queue.send_task(
                self.tasks['title_update_task'], args=[payload], queue=self.tasks['supply_update_queue']
            )
        except Exception as e:
            rollbar.report_exc_info()

    def _publish_applicable_domain_update_task(self, payload: dict):
        try:
            self.queue.send_task(
                self.tasks['domain_update_task'], args=[payload], queue=self.tasks['supply_update_queue']
            )
        except Exception as e:
            rollbar.report_exc_info()

    def _publish_supply_analysis_task(self, payload: dict):
        try:
            self.queue.send_task(
                self.tasks['supply_analysis_task'], args=[payload], queue=self.tasks['supply-analysis-queue']
            )
        except Exception as e:
            rollbar.report_exc_info()

    def _publish_preference_update_task(self, payload: dict):
        try:
            print(f"{self.tasks['preference_update_task']} on que -{self.tasks['supply_update_queue']}...\n...payload--{payload}")
            self.queue.send_task(
                self.tasks['preference_update_task'], args=[payload], queue=self.tasks['supply_update_queue']
            )
        except Exception as e:
            rollbar.report_exc_info()
