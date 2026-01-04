# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from typing import Optional


class Grade(object):

    def __init__(
            self,
            grade_code: str,
            grade_description: str,
            level: Optional[int],
            exp_min: int,
            exp_max: int
    ):
        self.grade_code = grade_code
        self.grade_description = grade_description
        self.level = level
        self.exp_min = exp_min
        self.exp_max = exp_max
