# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from typing import Optional, List


class Role(object):

    def __init__(
            self,
            role_name: str,
            role_id: str,
            job_family_id: Optional[str],
            sub_job_family_id: Optional[str],
            grade_id: Optional[str],
            sub_grade_id: Optional[str],
            career_stream_id: Optional[str],
            job_titles: Optional[List[str]],
            role_description: Optional[str],
            role_type: Optional[str],
            is_active: Optional[bool]
    ):
        self.role_name = role_name
        self.role_id = role_id
        self.job_family_id = job_family_id
        self.sub_job_family_id = sub_job_family_id
        self.grade_id = grade_id
        self.sub_grade_id = sub_grade_id
        self.career_stream_id = career_stream_id
        self.job_titles = job_titles
        self.role_description = role_description
        self.role_type = role_type
        self.is_active = is_active
