# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from typing import Optional


class SubGrade(object):

    def __init__(
            self,
            sub_grade_code: str,
            sub_grade_description: str,
            level: Optional[int],
            grade_id: str
    ):
        self.sub_grade_code = sub_grade_code
        self.sub_grade_description = sub_grade_description
        self.level = level
        self.grade_id = grade_id
