# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

import abc
from service_layer.controllers.courses.EdCastController import EdCast


class CoursesController(abc.ABC):

    @abc.abstractmethod
    def fetch_courses_based_on_skill(self, skill):
        raise NotImplementedError


class EdCastController(CoursesController):

    def __init__(self, x_api_key: str, shared_secret: str, email: str):
        self.ed_cast = EdCast(x_api_key, shared_secret, email)

    def fetch_courses_based_on_skill(self, skill):
        results = self.ed_cast.get_courses_by_skills(skill)
        return results
