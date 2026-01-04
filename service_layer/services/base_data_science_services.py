# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

import abc
from service_layer.controllers.ds_controller import DSController


class BaseDataScienceServices(abc.ABC):

    def __init__(self):
        self.ds = DSController()

    def role_to_title_recommendations(self, role: str):
        return self._role_to_title_recommendations(role)

    def get_suggestions(self, search_string: str, suggestion_type: str):
        return self._get_suggestion(search_string, suggestion_type)

    def get_skill_trends(self, skill: str):
        return self._get_skill_trends(skill)

    @abc.abstractmethod
    def _role_to_title_recommendations(self, role: str):
        raise NotImplementedError

    @abc.abstractmethod
    def _get_suggestion(self, search_string: str, suggestion_type: str):
        raise NotImplementedError

    @abc.abstractmethod
    def _get_skill_trends(self, skill: str):
        raise NotImplementedError
