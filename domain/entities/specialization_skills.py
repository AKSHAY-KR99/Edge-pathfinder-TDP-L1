# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

class SpecializationSkills(object):

    def __init__(
            self,
            skill_name: str,
            skill_type: str,
            skill_proficiency: str
    ):
        self.skill_name = skill_name
        self.skill_type = skill_type
        self.skill_proficiency = skill_proficiency
