# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from typing import List


class CandidateCourses(object):

    def __init__(
            self,
            candidate_id: str,
            course_id: str,
            completed: bool,
            skills: List[str]
    ):
        self.candidate_id = candidate_id
        self.course_id = course_id
        self.completed = completed
        self.skills = skills
