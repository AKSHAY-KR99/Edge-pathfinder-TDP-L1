# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

import abc


class QueueRepository(abc.ABC):

    def __init__(self):
        self.seen = set()

    def publish_skill_update_task(self, payload: dict):
        self._publish_skill_update_task(payload)

    def publish_skill_delete_task(self, payload: dict):
        self._publish_skill_delete_task(payload)

    def publish_project_update_task(self, payload: dict):
        self._publish_project_update_task(payload)

    def publish_certificate_update_task(self, payload: dict):
        self._publish_certificate_update_task(payload)

    def publish_certificate_delete_task(self, payload: dict):
        self._publish_certificate_delete_task(payload)

    def publish_work_exp_update_task(self, payload: dict):
        self._publish_work_exp_update_task(payload)

    def publish_work_exp_delete_task(self, payload: dict):
        self._publish_work_exp_delete_task(payload)

    def publish_applicable_titles_update_task(self, payload: dict):
        self._publish_applicable_titles_update_task(payload)

    def publish_applicable_domain_update_task(self, payload: dict):
        self._publish_applicable_domain_update_task(payload)

    def publish_supply_analysis_task(self, payload: dict):
        self._publish_supply_analysis_task(payload)

    def publish_preference_update_task(self, payload: dict):
        self._publish_preference_update_task(payload)

    @abc.abstractmethod
    def _publish_preference_update_task(self, payload: dict):
        raise NotImplementedError

    @abc.abstractmethod
    def _publish_skill_update_task(self, payload: dict):
        raise NotImplementedError

    @abc.abstractmethod
    def _publish_skill_delete_task(self, payload: dict):
        raise NotImplementedError

    @abc.abstractmethod
    def _publish_project_update_task(self, payload: dict):
        raise NotImplementedError

    @abc.abstractmethod
    def _publish_certificate_update_task(self, payload: dict):
        raise NotImplementedError

    @abc.abstractmethod
    def _publish_certificate_delete_task(self, payload: dict):
        raise NotImplementedError

    @abc.abstractmethod
    def _publish_work_exp_update_task(self, payload: dict):
        raise NotImplementedError

    @abc.abstractmethod
    def _publish_work_exp_delete_task(self, payload: dict):
        raise NotImplementedError

    @abc.abstractmethod
    def _publish_applicable_titles_update_task(self, payload: dict):
        raise NotImplementedError

    @abc.abstractmethod
    def _publish_applicable_domain_update_task(self, payload: dict):
        raise NotImplementedError

    @abc.abstractmethod
    def _publish_supply_analysis_task(self, payload: dict):
        raise NotImplementedError
