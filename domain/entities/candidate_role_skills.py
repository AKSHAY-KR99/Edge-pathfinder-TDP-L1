# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from typing import List


class CandidateRoleSkills(object):

    def __init__(
            self,
            candidate_id: str,
            role_id: str,
            title: str,
            skills: List[str]
    ):
        self.candidate_id = candidate_id
        self.role_id = role_id
        self.title = title
        self.skills = skills
