# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from typing import List, Optional


class Job(object):

    def __init__(
            self,
            job_id: str,
            demand_status: str,
            start_date: str,
            end_date: str,
            title: str,
            apply_by: Optional[str],
            posted_date: str,
            job_description: str,
            location_id: str,
            account_id: Optional[str],
            project_id: str,
            resource_manager_id: Optional[str],
            hiring_manager_id: Optional[str],
            open_positions: int,
            education_qualification: Optional[str],
            grade_id: str,
            sub_grade_id: Optional[str],
            experience_upper: Optional[int],
            experience_lower: Optional[int],
            domain_id: Optional[str],
            shift: Optional[str],
            practice_id: Optional[str],
            function_id: Optional[str],
            bu_id: Optional[str],
            role_id: Optional[str],
            department_id: Optional[str],
            external_job_code: Optional[str],
            hot_job: Optional[bool],
            position_start_date: Optional[str],
            primary_skills: List[str],
            secondary_skills: List[str],
            additional_skills: Optional[List[str]]
    ):
        self.job_id = job_id
        self.demand_status = demand_status
        self.start_date = start_date
        self.end_date = end_date
        self.title = title
        self.apply_by = apply_by
        self.posted_date = posted_date
        self.job_description = job_description
        self.location_id = location_id
        self.account_id = account_id
        self.project_id = project_id
        self.resource_manager_id = resource_manager_id
        self.hiring_manager_id = hiring_manager_id
        self.open_positions = open_positions
        self.education_qualification = education_qualification
        self.grade_id = grade_id
        self.sub_grade_id = sub_grade_id
        self.experience_upper = experience_upper
        self.experience_lower = experience_lower
        self.domain_id = domain_id
        self.shift = shift
        self.practice_id = practice_id
        self.function_id = function_id
        self.bu_id = bu_id
        self.role_id = role_id
        self.department_id = department_id
        self.external_job_code = external_job_code
        self.hot_job = hot_job
        self.position_start_date = position_start_date
        self.primary_skills = primary_skills
        self.secondary_skills = secondary_skills
        self.additional_skills = additional_skills
